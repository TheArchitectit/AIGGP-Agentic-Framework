"""Focused controls for exact, history-only secret dispositions."""

import json
import hashlib
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import test_secret_scan as _secret_scan
from test_secret_scan import FINDING, Gate


HIST_SHA = "0123456789abcdef0123456789abcdef01234567"


def history_entry(**overrides):
    row = {
        "scope": "history",
        "rule": "github-pat",
        "path": "src/app.py",
        "commit_sha": HIST_SHA,
        "lines": [42],
        "reason": "synthetic historical fixture",
    }
    row.update(overrides)
    return row


def historical_finding(**overrides):
    row = dict(FINDING, Commit=HIST_SHA)
    row.update(overrides)
    return row


def artifact_entry(root=None, **overrides):
    observed = (root / "src" / "app.py").read_bytes() if root is not None else b"print('hi')\n"
    row = {
        "scope": "working-tree",
        "rule": "github-pat",
        "path": "src/app.py",
        "lines": [42],
        "bytes_sha256": hashlib.sha256(observed).hexdigest(),
        "reason": "synthetic immutable working-tree fixture",
    }
    row.update(overrides)
    return row


def working_tree_finding(**overrides):
    row = dict(FINDING, Commit="")
    row.update(overrides)
    return row


def _posix(path):
    text = str(path).replace("\\", "/")
    if len(text) > 1 and text[1] == ":":
        return "/" + text[0].lower() + text[2:]
    return text


def _git_bash():
    """Find real Git-for-Windows Bash, never the WSL/System32 shim."""
    git_paths = [shutil.which("git")]
    where = shutil.which("where.exe")
    if where:
        git_paths += subprocess.run([where, "git.exe"], capture_output=True,
                                    text=True, check=False).stdout.splitlines()
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(variable):
            git_paths.append(str(Path(os.environ[variable]) / "Git" / "cmd" / "git.exe"))
    for git in filter(None, git_paths):
        git = Path(git)
        if not git.is_file():
            continue
        roots = [p.parent for p in git.resolve().parents if p.name.lower() in {"cmd", "bin"}]
        for root in roots:
            for bash in (root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"):
                if bash.is_file():
                    return str(bash)
        try:
            exec_dir = Path(subprocess.run([str(git), "--exec-path"], capture_output=True,
                                            text=True, check=True).stdout.strip())
        except (OSError, subprocess.SubprocessError):
            exec_dir = None
        if exec_dir:
            for bash in (exec_dir / ".." / ".." / ".." / "bin" / "bash.exe",
                         exec_dir / ".." / ".." / ".." / "usr" / "bin" / "bash.exe"):
                if bash.resolve().is_file():
                    return str(bash.resolve())
    pytest.skip("Git Bash was not found alongside the installed Git")


@pytest.fixture(autouse=True)
def windows_bash(monkeypatch):
    if sys.platform == "win32":
        monkeypatch.setattr(_secret_scan, "BASH", _git_bash())


def configure_windows(g, tmp_path):
    if sys.platform != "win32":
        return g
    # Git for Windows supplies Bash but this host has no native python3 name.
    # Install a process-scoped shim in the fixture PATH so the script exercises
    # the same command path as CI without touching PATH or files outside pytest's
    # temporary directory.  sys.executable is the interpreter running pytest.
    shim = tmp_path / "python-shim"
    shim.mkdir(exist_ok=True)
    py = Path(sys.executable).resolve()
    (shim / "python3").write_text(
        f"#!/bin/sh\nexec {shlex.quote(_posix(py))} \"$@\"\n", encoding="utf-8")
    (shim / "python3").chmod(0o755)
    g.env["PATH"] = ":".join((_posix(g.bindir), _posix(shim), "/usr/bin", "/bin"))
    return g


def run_history(tmp_path, entries, finding=None, scope="--all"):
    g = configure_windows(Gate(tmp_path, findings=[finding or historical_finding()]), tmp_path)
    g.allowlist(entries)
    return g, g.runs(scope)


def test_history_disposition_requires_exact_full_sha_path_rule_and_line(tmp_path):
    g, result = run_history(tmp_path, [history_entry()])
    assert result.returncode == 0, result.stderr
    assert "allowlisted" in result.stdout
    assert HIST_SHA not in result.stdout


def test_history_disposition_does_not_cover_a_different_line(tmp_path):
    _, result = run_history(tmp_path, [history_entry()], historical_finding(StartLine=43))
    assert result.returncode == 1
    assert "FINDING" in result.stdout


def test_history_disposition_does_not_cover_a_different_commit(tmp_path):
    other = "fedcba9876543210fedcba9876543210fedcba98"
    _, result = run_history(tmp_path, [history_entry()], historical_finding(Commit=other))
    assert result.returncode == 1


def test_history_disposition_does_not_cover_a_different_rule_or_path(tmp_path):
    _, wrong_rule = run_history(tmp_path, [history_entry()], historical_finding(RuleID="generic-api-key"))
    assert wrong_rule.returncode == 1
    _, wrong_path = run_history(tmp_path, [history_entry()], historical_finding(File="src/app-extra.py"))
    assert wrong_path.returncode == 1


def test_history_disposition_does_not_cover_the_working_tree(tmp_path):
    finding = historical_finding(Commit="", StartLine=42)
    _, result = run_history(tmp_path, [history_entry()], finding, scope="--tree")
    assert result.returncode == 1


def test_legacy_rule_and_path_disposition_keeps_its_existing_semantics(tmp_path):
    legacy = {"rule": "github-pat", "path": "src/app.py", "reason": "synthetic fixture"}
    _, result = run_history(tmp_path, [legacy], historical_finding(Commit="a" * 40, StartLine=999))
    assert result.returncode == 0, result.stderr


def test_history_path_matching_is_exact_not_a_prefix(tmp_path):
    finding = historical_finding(File="src/app.py.bak")
    _, result = run_history(tmp_path, [history_entry()], finding)
    assert result.returncode == 1


def test_partial_history_fields_fail_before_scanning(tmp_path):
    g = Gate(tmp_path, findings=[historical_finding()])
    configure_windows(g, tmp_path)
    g.allowlist([{"rule": "github-pat", "path": "src/app.py", "reason": "x", "lines": [42]}])
    result = g.runs("--all")
    assert result.returncode == 3
    assert not g.calls()


def test_history_entry_requires_lowercase_full_sha(tmp_path):
    for sha in (HIST_SHA[:-1], HIST_SHA.upper()):
        g = Gate(tmp_path, findings=[historical_finding()])
        configure_windows(g, tmp_path)
        g.allowlist([history_entry(commit_sha=sha)])
        result = g.runs("--all")
        assert result.returncode == 3
        assert not g.calls()


def test_history_entry_requires_nonempty_unique_positive_lines(tmp_path):
    for lines in ([], [0], [True], [42, 42]):
        g = Gate(tmp_path, findings=[historical_finding()])
        configure_windows(g, tmp_path)
        g.allowlist([history_entry(lines=lines)])
        result = g.runs("--all")
        assert result.returncode == 3
        assert not g.calls()


def test_history_entry_rejects_legacy_commit_and_unsupported_scope(tmp_path):
    for row in (history_entry(commit="0123456789ab"), history_entry(scope="tree"),
                {"rule": "github-pat", "path": "src/app.py", "reason": "x", "scope": None}):
        g = Gate(tmp_path, findings=[historical_finding()])
        configure_windows(g, tmp_path)
        g.allowlist([row])
        result = g.runs("--all")
        assert result.returncode == 3
        assert not g.calls()


def test_duplicate_history_identity_fails_closed(tmp_path):
    row = history_entry()
    g = Gate(tmp_path, findings=[historical_finding()])
    configure_windows(g, tmp_path)
    g.allowlist([row, dict(row)])
    result = g.runs("--all")
    assert result.returncode == 3
    assert not g.calls()


def test_overlapping_history_lines_are_duplicate_locations(tmp_path):
    g = Gate(tmp_path, findings=[historical_finding()])
    configure_windows(g, tmp_path)
    g.allowlist([history_entry(lines=[41, 42]), history_entry(lines=[42, 43])])
    result = g.runs("--all")
    assert result.returncode == 3
    assert not g.calls()


def test_history_path_must_be_canonical_repo_relative_posix(tmp_path):
    for path in ("./src/app.py", "src/../src/app.py", "src\\app.py", "/src/app.py"):
        g = Gate(tmp_path, findings=[historical_finding()])
        configure_windows(g, tmp_path)
        g.allowlist([history_entry(path=path)])
        result = g.runs("--all")
        assert result.returncode == 3
        assert not g.calls()


def test_mixed_legacy_and_history_entries_report_only_unmatched_rows_stale(tmp_path):
    rows = [
        history_entry(),
        history_entry(path="src/other.py"),
        {"rule": "github-pat", "path": "src/gone.py", "reason": "old fixture"},
    ]
    g, result = run_history(tmp_path, rows)
    text = result.stdout + result.stderr
    assert result.returncode == 0, text
    assert "history disposition stale" in text
    assert "allowlist stale" in text
    assert "allowlist: 3 entry/entries, 1 matched" in text


def test_report_keeps_twelve_char_commit_contract_and_not_secret_value(tmp_path):
    g = Gate(tmp_path, findings=[historical_finding()])
    configure_windows(g, tmp_path)
    g.allowlist([history_entry()])
    report = tmp_path / "report.json"
    result = g.runs("--all", report=report)
    assert result.returncode == 0, result.stderr
    body = json.loads(report.read_text(encoding="utf-8"))
    assert body["findings"][0]["commit"] == HIST_SHA[:12]
    assert "commit_sha" not in body["findings"][0]
    assert "Secret" not in report.read_text(encoding="utf-8")


def test_working_tree_artifact_disposition_requires_and_matches_raw_bytes(tmp_path):
    g = configure_windows(Gate(tmp_path, findings=[working_tree_finding()]), tmp_path)
    g.allowlist([artifact_entry(tmp_path)])
    result = g.runs("--tree")
    assert result.returncode == 0, result.stderr
    assert "allowlisted" in result.stdout


def test_working_tree_artifact_disposition_never_covers_history(tmp_path):
    g = configure_windows(Gate(tmp_path, findings=[historical_finding()]), tmp_path)
    g.allowlist([artifact_entry(tmp_path)])
    result = g.runs("--all")
    assert result.returncode == 1
    assert "FINDING" in result.stdout


def test_working_tree_artifact_disposition_rejects_changed_bytes_before_scanning(tmp_path):
    g = configure_windows(Gate(tmp_path), tmp_path)
    row = artifact_entry(tmp_path)
    (tmp_path / "src" / "app.py").write_bytes(b"changed\n")
    g.allowlist([row])
    result = g.runs("--tree")
    assert result.returncode == 3
    assert "bytes_sha256" in result.stderr
    assert not g.calls()


@pytest.mark.parametrize("path", ["src/missing.py", "src/../src/app.py", "./src/app.py", "/src/app.py"])
def test_working_tree_artifact_disposition_rejects_missing_or_noncanonical_paths(tmp_path, path):
    g = configure_windows(Gate(tmp_path), tmp_path)
    g.allowlist([artifact_entry(tmp_path, path=path)])
    result = g.runs("--tree")
    assert result.returncode == 3
    assert not g.calls()


def test_working_tree_artifact_disposition_rejects_symlink(tmp_path):
    g = configure_windows(Gate(tmp_path), tmp_path)
    link = tmp_path / "src" / "link.py"
    try:
        link.symlink_to(tmp_path / "src" / "app.py")
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this Windows host")
    g.allowlist([artifact_entry(tmp_path, path="src/link.py")])
    result = g.runs("--tree")
    assert result.returncode == 3
    assert "symlink" in result.stderr or "regular" in result.stderr
    assert not g.calls()


def test_working_tree_artifact_disposition_requires_a_full_lowercase_sha(tmp_path):
    for digest in ("a" * 63, "A" * 64):
        g = configure_windows(Gate(tmp_path), tmp_path)
        g.allowlist([artifact_entry(tmp_path, bytes_sha256=digest)])
        result = g.runs("--tree")
        assert result.returncode == 3
        assert not g.calls()


def test_working_tree_artifact_disposition_rejects_history_fields_and_partial_scope(tmp_path):
    g = configure_windows(Gate(tmp_path), tmp_path)
    rows = [
        artifact_entry(tmp_path, commit="0123456789ab"),
        {"rule": "github-pat", "path": "src/app.py", "reason": "x", "bytes_sha256": "a" * 64},
    ]
    for row in rows:
        g.allowlist([row])
        result = g.runs("--tree")
        assert result.returncode == 3
        assert not g.calls()


def test_duplicate_working_tree_artifact_identity_fails_closed(tmp_path):
    g = configure_windows(Gate(tmp_path), tmp_path)
    row = artifact_entry(tmp_path)
    g.allowlist([row, dict(row)])
    result = g.runs("--tree")
    assert result.returncode == 3
    assert not g.calls()

"""spec: topology-deny-01, topology-scan-01, topology-fail-closed-01,
topology-redact-01, topology-allow-01, topology-suite-01 -- the topology hygiene gate, run as a
real process against real git repositories. All names are placeholders."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "scripts" / "topology_hygiene.py"

RULES = {"version": 1, "rules": [
    {"id": "runner", "type": "literal", "values": ["runner-01"]},
    {"id": "private-net", "type": "cidr", "values": ["10.0.0.0/8", "fd00:1234::/32"]},
    {"id": "internal-dns", "type": "dns_suffix", "values": ["example.internal"]},
    {"id": "node", "type": "regex", "values": ["build-node-[0-9]+"], "examples": ["build-node-7"]},
]}


def _git(repo: Path, *args: str) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    return subprocess.run(["git", "-C", str(repo), *args], check=True, env=env,
                          capture_output=True, text=True).stdout.strip()


def _commit(repo: Path, name: str, text: str, message: str = "change") -> str:
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", message)
    return _git(repo, "rev-parse", "HEAD")


def _gate(repo: Path, *args: str, denylist: Path | None, **env: str):
    clean = {k: v for k, v in os.environ.items()
             if not k.startswith(("TOPOLOGY_", "GATE_REPORT"))}
    clean.update(env)
    cmd = [sys.executable, str(GATE), "--repo", str(repo), *args]
    if denylist:
        cmd += ["--denylist", str(denylist)]
    return subprocess.run(cmd, capture_output=True, text=True, env=clean, cwd=repo)


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q")
    _commit(r, "README.md", "a clean project\n")
    return r


@pytest.fixture()
def rules(tmp_path):
    p = tmp_path / "list.json"
    p.write_text(json.dumps(RULES), encoding="utf-8")
    return p


@pytest.mark.parametrize("line,rule", [
    ("runs-on: RUNNER-01", "runner"),
    ("runner-01_data", "runner"),
    ("ssh 10.20.30.40.", "private-net"),
    ("http://10.0.0.5:8080", "private-net"),
    ("peer fd00:1234::7 up", "private-net"),
    ("db01.example.internal", "internal-dns"),
    ("zone example.internal", "internal-dns"),
    ("on build-node-12 today", "node"),
])
def test_dirty_line_fails(repo, rules, line, rule):
    """topology-deny-01: every rule type fires."""
    _commit(repo, "notes.md", line + "\n")
    run = _gate(repo, "--tree", denylist=rules)
    assert run.returncode == 1, run.stdout + run.stderr
    assert f"rule={rule} notes.md:1" in run.stdout


def test_clean_fixture_passes(repo, rules):
    """topology-deny-01: near misses are not findings."""
    _commit(repo, "notes.md", "runner-011\nxrunner-01\n192.0.2.10\n10.0.0.0/8\n"
            "version 110.1.2.3.4\nexample.internal.example.com\nbuild-node-x\n12:30:45\n")
    run = _gate(repo, "--tree", denylist=rules)
    assert run.returncode == 0, run.stdout + run.stderr


def test_file_name_is_scanned_and_redacted(repo, rules):
    """topology-redact-01: a name in a path is found and not echoed."""
    _commit(repo, "logs/runner-01.txt", "ok\n")
    run = _gate(repo, "--tree", denylist=rules)
    assert run.returncode == 1
    assert "runner-01" not in (run.stdout + run.stderr).lower()
    assert "logs/[redacted].txt (name)" in run.stdout


def test_values_never_printed(repo, rules):
    """topology-redact-01."""
    _commit(repo, "a.md", "runner-01 10.9.8.7 db.example.internal\n", "on build-node-3")
    out = _gate(repo, "--all", denylist=rules)
    assert out.returncode == 1
    for value in ("runner-01", "10.9.8.7", "db.example.internal", "build-node-3"):
        assert value not in out.stdout + out.stderr


def test_range_catches_name_added_then_removed(repo, rules):
    """topology-scan-01: the push publishes every commit, not just the tip."""
    base = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "n.md", "runner-01\n")
    _commit(repo, "n.md", "scrubbed\n")
    assert _gate(repo, "--tree", denylist=rules).returncode == 0
    assert _gate(repo, "--range", f"{base}..HEAD", denylist=rules).returncode == 1
    assert _gate(repo, "--all", denylist=rules).returncode == 1


def test_range_ignores_untouched_old_lines(repo, rules):
    """topology-scan-01: a range judges what it adds."""
    _commit(repo, "n.md", "runner-01\nkeep\n")
    base = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "n.md", "runner-01\nkeep\nnew line\n++ b/not-a-header\n")
    assert _gate(repo, "--range", f"{base}..HEAD", denylist=rules).returncode == 0


def test_all_reads_other_branches_and_tag_messages(repo, rules):
    """topology-scan-01."""
    main = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    _git(repo, "checkout", "-qb", "side")
    _commit(repo, "s.md", "build-node-9\n")
    _git(repo, "checkout", "-q", main)
    _git(repo, "tag", "-a", "v1", "-m", "cut on runner-01")
    run = _gate(repo, "--all", denylist=rules)
    assert run.returncode == 1
    assert "rule=node s.md:1" in run.stdout
    assert "[annotated tag]" in run.stdout


def test_staged_and_commit_message(repo, rules, tmp_path):
    """topology-scan-01: the two commit-time hooks."""
    (repo / "x.md").write_text("runner-01\n", encoding="utf-8")
    _git(repo, "add", "x.md")
    assert _gate(repo, "--staged", denylist=rules).returncode == 1
    message = tmp_path / "MSG"
    message.write_text("deploy to db.example.internal\n# runner-01 comment\n", encoding="utf-8")
    run = _gate(repo, "--message-file", str(message), denylist=rules)
    assert run.returncode == 1 and "rule=runner" not in run.stdout
    message.write_text("tidy\n", encoding="utf-8")
    assert _gate(repo, "--message-file", str(message), denylist=rules).returncode == 0


def test_nothing_staged_is_not_a_pass(repo, rules):
    """topology-fail-closed-01."""
    assert _gate(repo, "--staged", denylist=rules).returncode == 3


def test_missing_list_fails_closed(repo):
    """topology-fail-closed-01."""
    assert _gate(repo, "--tree", denylist=None).returncode == 2


@pytest.mark.parametrize("doc", [
    {"version": 1, "rules": []},
    {"version": 2, "rules": RULES["rules"]},
    {"version": 1, "rules": [{"id": "a", "type": "regex", "values": ["("], "examples": ["x"]}]},
    {"version": 1, "rules": [{"id": "a", "type": "regex", "values": ["x*"], "examples": ["x"]}]},
    {"version": 1, "rules": [{"id": "a", "type": "regex", "values": ["abc"]}]},
    {"version": 1, "rules": [{"id": "a", "type": "regex", "values": ["abc\\\\d"], "examples": ["abc1"]}]},
    {"version": 1, "rules": [{"id": "a", "type": "cidr", "values": ["10.0.0.1/8"]}]},
    {"version": 1, "rules": [{"id": "a", "type": "literal", "value": ["abc"]}]},
])
def test_bad_list_fails_closed(repo, tmp_path, doc):
    """topology-fail-closed-01: including a regex that compiles and never fires."""
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert _gate(repo, "--tree", denylist=p).returncode == 2


def test_mirror_clone_history_is_scannable(repo, rules, tmp_path):
    """topology-scan-01: a pre-publish audit runs against a bare mirror."""
    _commit(repo, "n.md", "runner-01\n")
    mirror = tmp_path / "mirror.git"
    subprocess.run(["git", "clone", "-q", "--mirror", str(repo), str(mirror)], check=True)
    assert _gate(mirror, "--all", denylist=rules).returncode == 1
    assert _gate(mirror, "--tree", denylist=rules).returncode == 2


def test_shallow_history_scan_refused(repo, rules, tmp_path):
    """topology-fail-closed-01."""
    _commit(repo, "n.md", "more\n")
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{repo}", str(shallow)], check=True)
    assert _gate(shallow, "--all", denylist=rules).returncode == 2


def test_committed_list_is_skipped_unless_external_only(repo):
    """topology-deny-01: private repositories may commit the list; public may not."""
    _commit(repo, ".guardrails/topology-denylist.json", json.dumps(RULES))
    assert _gate(repo, "--tree", denylist=None).returncode == 0
    assert _gate(repo, "--all", denylist=None).returncode == 0
    assert _gate(repo, "--tree", denylist=None, TOPOLOGY_EXTERNAL_ONLY="1").returncode == 2


def test_allowlist_needs_reason_and_exact_path(repo, rules):
    """topology-allow-01."""
    _commit(repo, "net.md", "10.1.1.1\n")
    allow = repo / ".guardrails" / "topology-allowlist.json"
    allow.parent.mkdir()
    entry = {"rule": "private-net", "path": "net.md", "reason": "textbook address"}
    allow.write_text(json.dumps({"entries": [entry]}), encoding="utf-8")
    assert _gate(repo, "--tree", denylist=rules).returncode == 0
    allow.write_text(json.dumps({"entries": [dict(entry, path="other.md")]}), encoding="utf-8")
    assert _gate(repo, "--tree", denylist=rules).returncode == 1
    allow.write_text(json.dumps({"entries": [dict(entry, reason=" ")]}), encoding="utf-8")
    assert _gate(repo, "--tree", denylist=rules).returncode == 2


def test_documented_sample_list_is_valid(tmp_path, repo):
    """topology-deny-01: the guide's sample loads."""
    guide = (ROOT / "docs" / "TOPOLOGY-HYGIENE.md").read_text(encoding="utf-8")
    sample = re.search(r"```json\n(\{\n.*?\n\})\n```", guide, re.S).group(1)
    p = tmp_path / "sample.json"
    p.write_text(sample, encoding="utf-8")
    assert _gate(repo, "--check-config", denylist=p).returncode == 0


def test_self_test_passes():
    """topology-fail-closed-01: the CI negative control."""
    run = subprocess.run([sys.executable, str(GATE), "--self-test"], capture_output=True, text=True)
    assert run.returncode == 0 and "4/4" in run.stdout


def test_gate_is_listed_in_the_uniform_suite():
    """topology-suite-01: the manifest runs it in suite mode; the README lists it."""
    suite = json.loads((ROOT / ".guardrails" / "openspec-gate-suite.json").read_text(encoding="utf-8"))
    entry = next(g for g in suite["gates"] if g["id"] == "topology-hygiene")
    assert entry["script"] == GATE.name
    assert entry["args"] == ["--repo", ".", "--tree", "--suite"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    listing = readme.split("### Uniform gate suite", 1)[1].split("###", 1)[0]
    assert f"same {len(suite['gates'])} gates" in listing
    for gate in suite["gates"]:
        assert f"`{gate['id']}`" in listing


def test_suite_run_without_a_list_is_a_named_not_run(repo):
    """topology-suite-01."""
    run = _gate(repo, "--tree", "--suite", denylist=None)
    assert run.returncode == 3, run.stdout + run.stderr
    assert "gate-report: topology-hygiene NOT_RUN" in run.stdout
    assert "no topology deny-list configured" in run.stdout
    assert "owner:@" in run.stdout


def test_suite_run_with_a_list_fails_closed(repo, rules, tmp_path):
    """topology-suite-01: dirty fails, clean passes, a broken list is not a skip."""
    clean = _gate(repo, "--tree", "--suite", denylist=rules)
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert "gate-report: topology-hygiene OK" in clean.stdout
    _commit(repo, "notes.md", "runs-on: runner-01\n")
    dirty = _gate(repo, "--tree", "--suite", denylist=rules)
    assert dirty.returncode == 1, dirty.stdout + dirty.stderr
    assert "gate-report: topology-hygiene FAIL" in dirty.stdout
    assert _gate(repo, "--tree", "--suite", denylist=tmp_path / "absent.json").returncode == 2
    env = _gate(repo, "--tree", "--suite", denylist=None,
                TOPOLOGY_DENYLIST=str(tmp_path / "absent.json"))
    assert env.returncode == 2

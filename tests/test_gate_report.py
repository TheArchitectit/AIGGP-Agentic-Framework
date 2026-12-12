"""Behavioral controls for the uniform gate report (gate-report-01..03).

Every gate reports the same way and every report is a digest-bound proof:
the subject (what was checked) and the standard (what enforced) are sha256
commitments in the line, the result vocabulary is OK|FAIL|NOT_RUN, and a
zero-input run is NEVER green (NOT_RUN, exit 3 — the vacuous-green rule the
2026-12-10 census measured on every gate).
"""
# // spec: gate-report-01, gate-report-02, gate-report-03
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REPORT = REPO / "scripts" / "gate_report.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(REPORT), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120, cwd=str(REPO))


def test_ok_line_binds_subject_and_standard():
    r = run("--name", "probe", "--result", "OK", "--checked", "7",
            "--surfaces", "2 rules in effect",
            "--subject-file", "VERSION", "--standard", "VERSION")
    assert r.returncode == 0, r.stdout + r.stderr
    line = r.stdout.splitlines()[0]
    assert line.startswith("gate-report: probe OK — 7 checked; 2 rules in effect (subject sha256:")
    assert "standard sha256:" in line


def test_the_digests_are_real_commitments():
    import hashlib
    sha = hashlib.sha256((REPO / "VERSION").read_bytes()).hexdigest()
    r = run("--name", "probe", "--result", "OK", "--checked", "1",
            "--subject-file", "VERSION")
    assert f"subject sha256:{sha[:12]}" in r.stdout


def test_zero_inputs_is_never_green():
    # The caller claims OK with zero evaluated inputs — the report refuses.
    r = run("--name", "probe", "--result", "OK", "--checked", "0")
    assert r.returncode == 3, r.stdout + r.stderr
    assert "NOT_RUN" in r.stdout
    assert "never a green pass" in r.stderr


def test_empty_subject_counts_as_empty():
    # No subject files exist -> zero evaluated inputs -> NOT_RUN.
    r = run("--name", "probe", "--result", "OK",
            "--subject-file", "no-such-file.md")
    assert r.returncode == 3, r.stdout + r.stderr
    assert "0 checked" in r.stdout


def test_fail_and_not_run_exit_codes():
    f = run("--name", "probe", "--result", "FAIL", "--checked", "3")
    assert f.returncode == 1, f.stdout
    n = run("--name", "probe", "--result", "NOT_RUN", "--checked", "3")
    assert n.returncode == 3, n.stdout


def test_unknown_result_is_a_usage_error():
    r = run("--name", "probe", "--result", "GREEN", "--checked", "3")
    assert r.returncode == 2, r.stdout + r.stderr


def test_tree_subject_binds_the_tree_and_counts_it():
    r = run("--name", "probe", "--result", "OK", "--subject-tree")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "subject sha256:" in r.stdout
    # the count comes from the tree itself — a tree with files is not empty
    # (the match is boundary-aware: "13020 checked" CONTAINS "0 checked")
    assert not re.search(r"(?<!\d)0 checked", r.stdout), r.stdout


def test_a_single_artifact_subject_is_its_own_digest():
    """gate-report-02 scenario: a single artifact subject is its own digest.

    The subject commitment IS the sha256 of the named artifact — the report
    line binds what was checked by the artifact's own bytes, and the same
    artifact presented twice binds the same commitment (the digest is a
    property of the bytes, never of the invocation).
    """
    import hashlib
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        artifact = Path(td) / "policy.json"
        artifact.write_text('{"verdict": "hold"}\n', encoding="utf-8")
        expected = "sha256:" + hashlib.sha256(
            artifact.read_bytes()).hexdigest()
        r = run("--name", "probe", "--result", "OK", "--checked", "1",
                "--subject-file", str(artifact))
        assert r.returncode == 0, r.stdout + r.stderr
        assert expected[:19] in r.stdout, r.stdout
        r2 = run("--name", "probe", "--result", "OK", "--checked", "1",
                 "--subject-file", str(artifact))
        assert r2.returncode == 0, r2.stdout + r2.stderr
        assert expected[:19] in r2.stdout, r2.stdout


def test_a_changed_artifact_changes_the_commitment():
    """gate-report-02's contract from the other side: the commitment tracks
    the bytes — a changed artifact binds a different digest, so the report
    can never outlive what it checked."""
    import hashlib
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        artifact = Path(td) / "policy.json"
        artifact.write_text('{"verdict": "hold"}\n', encoding="utf-8")
        first = run("--name", "probe", "--result", "OK", "--checked", "1",
                    "--subject-file", str(artifact))
        before = hashlib.sha256(artifact.read_bytes()).hexdigest()
        artifact.write_text('{"verdict": "release"}\n', encoding="utf-8")
        second = run("--name", "probe", "--result", "OK", "--checked", "1",
                     "--subject-file", str(artifact))
        after = hashlib.sha256(artifact.read_bytes()).hexdigest()
        assert before != after
        assert "sha256:" + before[:12] in first.stdout, first.stdout
        assert "sha256:" + after[:12] in second.stdout, second.stdout

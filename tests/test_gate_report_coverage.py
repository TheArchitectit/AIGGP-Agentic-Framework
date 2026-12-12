"""The suite gates that had no uniform report (F6, 2026-12-12).

`allowlist_health.py` and `evidence_claim_check.py` are two of the 29 gates in
`.guardrails/openspec-gate-suite.json`, and neither emitted the
`gate-report: <name> <result> - <N> checked; ...` line every gate in the
suite is contracted to print (gate-report-01..03). A gate the fleet's uniform
reader cannot see is a gate nobody can reconcile across repos.

Both are run here through their REAL CLI in a fixture tree, on the pass path
and the fail path; the `--json` path additionally proves the machine document
owns stdout (the report moves to stderr rather than corrupting it).
"""
# spec: gate-report-01, gate-report-02, gate-report-03
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HEALTH = REPO / "scripts" / "allowlist_health.py"
CLAIMS = REPO / "scripts" / "evidence_claim_check.py"


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=str(cwd))


def test_allowlist_health_reports_on_the_pass_path(tmp_path: Path) -> None:
    (tmp_path / ".guardrails").mkdir()
    (tmp_path / ".guardrails" / "silent-success-allowlist.json").write_text(
        json.dumps({"entries": []}), encoding="utf-8")
    r = run([sys.executable, str(HEALTH), "--target", "HEAD"], tmp_path)
    out = r.stdout + r.stderr
    assert r.returncode == 0, out
    assert "gate-report: allowlist-health OK" in out, out


def test_allowlist_health_reports_on_the_fail_path(tmp_path: Path) -> None:
    (tmp_path / ".guardrails").mkdir()
    (tmp_path / ".guardrails" / "silent-success-allowlist.json").write_text(
        "{not json", encoding="utf-8")
    r = run([sys.executable, str(HEALTH), "--target", "HEAD"], tmp_path)
    out = r.stdout + r.stderr
    assert r.returncode == 1, out
    assert "gate-report: allowlist-health FAIL" in out, out


def test_allowlist_health_reports_an_advisory_without_failing(tmp_path: Path) -> None:
    (tmp_path / ".guardrails").mkdir()
    entries = [{"file": f"tests/t{i}_test.go", "marker": "x"} for i in range(40)]
    (tmp_path / ".guardrails" / "silent-success-allowlist.json").write_text(
        json.dumps({"entries": entries}), encoding="utf-8")
    r = run([sys.executable, str(HEALTH), "--target", "HEAD", "--budget", "0"], tmp_path)
    out = r.stdout + r.stderr
    # exit 10 is the contract the workflow maps to a pass; the report says OK
    # and carries the advisory in its surfaces (never a FAIL the job ignores).
    assert r.returncode == 10, out
    assert "gate-report: allowlist-health OK" in out, out
    assert "ADVISORY" in out, out


def test_evidence_claim_reports_on_the_pass_path(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    r = run([sys.executable, str(CLAIMS), "--root", str(tmp_path)], tmp_path)
    out = r.stdout + r.stderr
    assert r.returncode == 0, out
    assert "gate-report: evidence-claim OK" in out, out


def test_evidence_claim_reports_on_the_fail_path(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    # assembled from parts: a literal bare stub marker in THIS file would make
    # the evidence-claim gate flag its own fixture (it scans the tree).
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    raise Not" "ImplementedError\n", encoding="utf-8")
    r = run([sys.executable, str(CLAIMS), "--root", str(tmp_path)], tmp_path)
    out = r.stdout + r.stderr
    assert r.returncode == 1, out
    assert "gate-report: evidence-claim FAIL" in out, out


def test_evidence_claim_keeps_json_on_stdout(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    r = run([sys.executable, str(CLAIMS), "--root", str(tmp_path), "--json"],
            tmp_path)
    # the document parses; the report line is on stderr, where it belongs
    assert json.loads(r.stdout)["findings"] == 0, r.stdout[:200]
    assert "gate-report: evidence-claim OK" in r.stderr, r.stderr

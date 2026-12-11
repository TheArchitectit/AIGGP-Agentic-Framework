# // spec: gate-script-01, gate-test-count-01
"""The runner non-vacuity lane's behavioral controls (gate-script-01,
gate-test-count-01).

gate-test-count-01: CI checks the file count from its SINGLE recorded
runner execution — a successful nonempty report is verified from the same
run; a failed runner or a report without a positive file count fails the
test lane WITHOUT launching a second test run.

gate-script-01: the inline gate became a script (scripts/lane/
runner-nonvacuity.sh, extracted from ci.yml byte-for-byte), and the
enforcement never depends on the reporter — the lane's own verdict stands
when the reporter is unavailable (the note, never the substitution).

The lane is the real script, driven as a subprocess; the ci.yml wiring is
read from the workflow itself.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LANE = REPO / "scripts" / "lane" / "runner-nonvacuity.sh"
CI = REPO / ".github" / "workflows" / "ci.yml"

GOOD_REPORT = ("pytest results:\n"
               "TOTAL: 217 passed, 0 failed across 40 files in 12.0s\n")
ZERO_REPORT = ("pytest results:\n"
               "TOTAL: 0 passed, 0 failed across 0 files in 0.1s\n")


def _run_lane(report: Path | None, *, lane: Path = LANE) -> subprocess.CompletedProcess:
    env = {**os.environ, "RUNNER_REPORT": str(report) if report else ""}
    return subprocess.run(["bash", str(lane)], env=env, capture_output=True,
                          text=True, timeout=120, cwd=str(REPO))


def _report(tmp: Path, body: str) -> Path:
    p = tmp / "runner-report.txt"
    p.write_text(body, encoding="utf-8")
    return p


# --- gate-test-count-01 -------------------------------------------------------

def test_gate_test_count_01_successful_nonempty_runner_report(tmp_path):
    """Scenario: a successful nonempty runner report.

    The runner exited successfully and discovered files: the lane verifies
    the count from the SAME recorded report and passes, naming the count.
    """
    r = _run_lane(_report(tmp_path, GOOD_REPORT))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "runner discovered 40 test file(s)" in r.stdout, r.stdout


def test_gate_test_count_01_unusable_runner_evidence_fails_without_a_second_run(tmp_path):
    """Scenario: unusable runner evidence.

    A missing completion report and a report with no positive file count:
    the lane fails each — and the ci.yml wiring proves the failure comes
    from the SINGLE recorded execution: the workflow runs the runner once
    (one `run-tests.mjs` invocation) and the non-vacuity step consumes the
    saved report through its step output. No second test run exists to
    launch.
    """
    missing = _run_lane(tmp_path / "absent.txt")
    assert missing.returncode == 1, missing.stdout + missing.stderr
    assert "missing file-runner completion report" in missing.stdout, missing.stdout

    zero = _run_lane(_report(tmp_path, ZERO_REPORT))
    assert zero.returncode == 1, zero.stdout + zero.stderr
    assert "no positive file count" in zero.stdout, zero.stdout

    text = CI.read_text(encoding="utf-8")
    invocations = re.findall(r"node scripts/run-tests\.mjs", text)
    assert len(invocations) == 1, \
        f"the workflow must record ONE runner execution, found {len(invocations)}"
    # The non-vacuity step reads the saved report from the runner step's
    # output — the same run's evidence, never a re-run.
    m = re.search(r"id: runner_non_vacuity.*?RUNNER_REPORT: \$\{\{ "
                  r"steps\.per_file_runner\.outputs\.report_path \}\}",
                  text, re.S)
    assert m, "the non-vacuity step must consume the per_file_runner report"


# --- gate-script-01 -----------------------------------------------------------

def test_gate_script_01_the_inline_gate_became_a_script(tmp_path):
    """Scenario: the inline gate becomes a script.

    The gate lives in scripts/lane/runner-nonvacuity.sh (the CI step's
    logic, extracted), it is executable, it reports through the uniform
    gate report — and the report line names the lane as its standard.
    """
    assert LANE.is_file(), "the gate is a script"
    assert os.access(LANE, os.X_OK), "the script carries its exec bit"
    text = LANE.read_text(encoding="utf-8")
    assert "gate_report.py" in text, "the lane reports through the reporter"
    r = _run_lane(_report(tmp_path, GOOD_REPORT))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "gate-report: runner-nonvacuity OK" in r.stdout, r.stdout
    # The report binds the lane itself as its standard — by the lane's own
    # bytes (the digest), never by a name the line could fake.
    import hashlib
    expected = "sha256:" + hashlib.sha256(LANE.read_bytes()).hexdigest()
    assert expected[:19] in r.stdout, (r.stdout, expected)


def test_gate_script_01_the_enforcement_never_depends_on_the_reporter(tmp_path):
    """Scenario: the enforcement never depends on the reporter.

    The same lane, invoked through a path whose `../gate_report.py` does
    not exist: the reporter degrades to a note and the LANE's own verdict
    stands — a passing lane still exits 0 (and a failing one would still
    exit 1) without the reporter present. The report is the record, never
    the verdict.
    """
    shim = tmp_path / "scripts" / "lane"
    shim.mkdir(parents=True)
    link = shim / "runner-nonvacuity.sh"
    link.symlink_to(LANE)
    assert not (tmp_path / "scripts" / "gate_report.py").exists()

    ok = subprocess.run(["bash", str(link)],
                        env={**os.environ,
                             "RUNNER_REPORT": str(_report(tmp_path, GOOD_REPORT))},
                        capture_output=True, text=True, timeout=120,
                        cwd=str(REPO))
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "gate-report: unavailable" in ok.stderr, ok.stderr

    bad = subprocess.run(["bash", str(link)],
                         env={**os.environ, "RUNNER_REPORT": ""},
                         capture_output=True, text=True, timeout=120,
                         cwd=str(REPO))
    assert bad.returncode == 1, bad.stdout + bad.stderr
    assert "gate-report: unavailable" in bad.stderr, bad.stderr
    assert "missing file-runner completion report" in bad.stdout, bad.stdout
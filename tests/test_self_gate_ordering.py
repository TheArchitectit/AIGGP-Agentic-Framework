"""The self-gates job's ordering contract (fw-ci-08, 2026-12-12).

The defect this control exists for: GitHub Actions skips every later step in
a job once one step fails. The hub's self-gates job died at an early gate, so
the completion audit and its ratchet, the charset, the regeneration check and
the test floors were all reported `skipped` — and a skipped gate looks like a
step that had nothing to do, not like a control that never ran. The ratchet
that says the unbacked claims may shrink but never grow was never evaluated.

Two halves, both behavioral:

  * the WORKFLOW contract — every run-bearing step of the `self-gates` job
    carries `if: always()` and an `id`, and the verdict step names every one
    of those ids in SELF_GATE_OUTCOMES. The check is applied to the real
    ci.yml AND to doctored copies (a removed `if: always()`, a dropped id,
    a verdict that forgets a gate), so drift is red, not merely absent;
  * the VERDICT script — `scripts/lane/self-gate-verdict.sh` fails on
    `skipped` and on any non-success outcome, passes only when every named
    gate succeeded, and refuses an empty outcome set (never a vacuous green).
"""
# spec: fw-ci-08
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import workflow_read as wr  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
CI = REPO / ".github" / "workflows" / "ci.yml"
VERDICT = REPO / "scripts" / "lane" / "self-gate-verdict.sh"
JOB = "self-gates"
VERDICT_MARKER = "self-gate-verdict.sh"


def run_verdict(outcomes: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(VERDICT)], capture_output=True, text=True,
        env={"PATH": "/usr/bin:/bin", "SELF_GATE_OUTCOMES": outcomes},
        cwd=str(REPO))


def self_gate_problems(text: str) -> list[str]:
    """Every way the self-gates job breaks the fw-ci-08 contract.

    Returns human-readable problems; an empty list means the job is honest.
    Reads the workflow structurally (tests/workflow_read.py — this repo has
    no YAML dependency), never as a string search: a commented-out `if:`
    must not satisfy the rule.
    """
    problems: list[str] = []
    wf = wr.read_workflow(text)
    job = wf.jobs.get(JOB)
    if not isinstance(job, dict):
        return [f"no {JOB!r} job in the workflow"]
    steps = job.get("steps")
    if not isinstance(steps, list):
        return [f"{JOB}: no steps list"]

    gate_ids: list[str] = []
    verdict_env = ""
    verdict_count = 0
    verdict_id = None
    for step in steps:
        if not isinstance(step, dict) or "run" not in step:
            continue  # checkout/setup actions are not gates
        name = step.get("name", "(unnamed step)")
        sid = step.get("id")
        is_verdict = VERDICT_MARKER in str(step["run"])
        if not sid:
            problems.append(f"{name}: no `id:` — the verdict cannot read its outcome")
        elif is_verdict:
            verdict_id = sid
        else:
            gate_ids.append(sid)
        if step.get("if") != "always()":
            problems.append(
                f"{name}: no `if: always()` — when an earlier step fails, this "
                f"gate is SKIPPED, and a skipped gate never evaluated its subject")
        if is_verdict:
            verdict_count += 1
            env = step.get("env")
            verdict_env = str(env.get("SELF_GATE_OUTCOMES", "")) \
                if isinstance(env, dict) else ""

    if verdict_count != 1:
        problems.append(
            f"{JOB}: {verdict_count} verdict step(s) — exactly one "
            f"({VERDICT_MARKER}) must close the job")
    if not verdict_env:
        problems.append("the verdict step carries no SELF_GATE_OUTCOMES list")

    named = set()
    for pair in verdict_env.split():
        named.add(pair.split("=", 1)[0])
    for sid in gate_ids:
        if sid not in named:
            problems.append(
                f"step id {sid!r} is not in the verdict's SELF_GATE_OUTCOMES — "
                f"its outcome is never read, so a skip of it would pass")
        if f"steps.{sid}.outcome" not in verdict_env:
            problems.append(
                f"step id {sid!r} has no `${{{{ steps.{sid}.outcome }}}}` in "
                f"the verdict environment")
    if not gate_ids:
        problems.append(f"{JOB}: no run-bearing gate steps found — nothing to verify")
    return problems


def ci_text() -> str:
    return CI.read_text(encoding="utf-8")


def test_the_real_self_gates_job_is_honest():
    problems = self_gate_problems(ci_text())
    assert not problems, "\n".join(problems)


def test_the_coverage_gate_runs_in_ci():
    # fw-gate-suite-01: the suite's own coverage check must be one of the
    # gates the job runs, not a tool someone remembers to call by hand.
    steps = wr.read_workflow(ci_text()).jobs[JOB]["steps"]
    runs = [str(s.get("run", "")) for s in steps if isinstance(s, dict)]
    assert any("gate_coverage_check.py" in r for r in runs), runs


def test_a_dropped_always_is_red():
    # The drift this control exists for: a gate step loses `if: always()`.
    text = ci_text().replace(
        "      - name: Completion audit (the claim-vs-tree red)\n"
        "        id: completion_audit\n"
        "        if: always()\n",
        "      - name: Completion audit (the claim-vs-tree red)\n"
        "        id: completion_audit\n", 1)
    problems = self_gate_problems(text)
    assert any("Completion audit" in p and "always()" in p for p in problems), problems


def test_a_gate_missing_from_the_verdict_is_red():
    text = ci_text().replace("            charset=${{ steps.charset.outcome }}\n",
                             "", 1)
    problems = self_gate_problems(text)
    assert any("charset" in p for p in problems), problems


def test_a_step_without_an_id_is_red():
    text = ci_text().replace("        id: exec_bits\n", "", 1)
    problems = self_gate_problems(text)
    assert any("Exec-bit integrity" in p and "id:" in p for p in problems), problems


def test_verdict_passes_when_every_gate_succeeded():
    r = run_verdict("pattern_scan=success gate_coverage=success")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "self-gate-verdict: OK" in r.stdout


def test_verdict_fails_a_skipped_gate():
    r = run_verdict("pattern_scan=success completion_audit=skipped")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "completion_audit was SKIPPED" in r.stdout + r.stderr
    assert "completion_audit(skipped)" in r.stdout + r.stderr


def test_verdict_fails_a_failed_gate():
    r = run_verdict("charset=failure")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "charset was failure" in r.stdout + r.stderr


def test_verdict_refuses_an_empty_outcome_set():
    r = run_verdict("")
    assert r.returncode == 3, r.stdout + r.stderr
    assert "NOT_RUN" in r.stdout + r.stderr


# --- the drill (F5 acceptance for fw-ci-08): a deliberately broken EARLY gate
# must leave the later controls evaluated, and the aggregate verdict must
# fail naming them ---------------------------------------------------------

COMPLETION = ("completion_audit", "test_floors", "manifest_join",
              "charset", "regeneration")


def test_the_drill_an_early_red_does_not_short_circuit_the_verdict():
    """The incident, replayed as data: pattern_scan fails, the rest succeed.

    GitHub would have SKIPPED the rest. The verdict must instead show them as
    evaluated and still fail the run, naming the broken gate — a skipped gate
    and a passed gate must not read alike.
    """
    outcomes = " ".join(
        ["pattern_scan=failure"] +
        [f"{name}=success" for name in COMPLETION])
    r = run_verdict(outcomes)
    assert r.returncode == 1, r.stdout + r.stderr
    out = r.stdout + r.stderr
    assert "pattern_scan was failure" in out, out
    for name in COMPLETION:
        assert f"self-gate: {name} success" in out, (name, out)
    assert "all" not in out.split("self-gate-verdict:")[-1], out


def fixture_repo(tmp_path: Path) -> Path:
    """A tiny spec tree so the ratchet command runs in seconds, not minutes."""
    cap = tmp_path / "openspec" / "specs" / "cap"
    cap.mkdir(parents=True)
    (cap / "spec.md").write_text(
        "# cap\n\n## Requirements\n\n### Requirement: The drill requirement\n"
        "<!-- id: drill-01 -->\n#### Scenario: it holds\n- **WHEN** drilled\n"
        "- **THEN** it holds\n\n"
        "| Requirement | State | Implementation | Verification |\n"
        "| --- | --- | --- | --- |\n"
        "| `drill-01` (The drill requirement) | **EXERCISED** | `src/a.py` | "
        "`tests/t.py` |\n", encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("# spec: drill-01\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "t.py").write_text(
        "# spec: drill-01\ndef test_holds():\n    assert True\n", encoding="utf-8")
    return tmp_path


def test_the_drill_the_ratchet_floor_and_join_still_evaluate():
    """After a failing gate, the three controls that were skipped must run.

    Each is a process that does not depend on the earlier gate's output; the
    drill runs them the way the job now does (unconditionally) and requires a
    real verdict from each — the floors and the join are cheap enough to run
    against the real tree, the ratchet against a fixture.
    """
    import subprocess as sp  # local: this file imports no helper of its own

    # the deliberately broken early gate
    broken = sp.run(["bash", "-c", "echo broken; exit 1"], capture_output=True,
                    text=True)
    assert broken.returncode == 1

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = fixture_repo(Path(tmp))
        report = Path(tmp) / "audit.json"
        audit = sp.run([sys.executable, str(REPO / "scripts" / "implementation_audit.py"),
                        "--root", str(root), "--json", str(report)],
                       capture_output=True, text=True)
        assert report.is_file(), audit.stdout + audit.stderr
        assert "requirement(s)" in audit.stdout, audit.stdout

    floors = sp.run(["bash", str(REPO / "scripts" / "lane" / "test-floors.sh")],
                    capture_output=True, text=True, cwd=str(REPO))
    assert "test-floor:" in floors.stdout + floors.stderr, floors.stderr
    assert "gate-report: test-floors" in floors.stdout + floors.stderr, floors.stderr

    join = sp.run([sys.executable, str(REPO / "scripts" / "check_manifest_join.py"),
                   "--repo", "."], capture_output=True, text=True, cwd=str(REPO))
    assert "gate-report: manifest-join" in join.stdout + join.stderr, join.stderr

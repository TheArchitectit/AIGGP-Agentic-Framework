"""The gate-coverage controls (fw-gate-suite-01/02, 2026-12-12).

A repo that claims to run the AIGGP openspec gate suite must actually carry
every gate in `.guardrails/openspec-gate-suite.json` in its CI runner. The
2026-12-12 census found the hub ran all of them and the other six repos ran
4-8 each — a repo could close requirements with no proof gate, no spec-state
gate and no completion audit ever looking.

Each control builds a synthetic repo and runs the REAL CLI.
"""
# spec: fw-gate-suite-01, fw-gate-suite-02
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECK = REPO / "scripts" / "gate_coverage_check.py"


def run(tmp: Path) -> tuple[int, str]:
    r = subprocess.run([sys.executable, str(CHECK), "--repo", str(tmp)],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def build(tmp: Path, named: list[str], shipped: list[str]) -> None:
    (tmp / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (tmp / ".github" / "workflows" / "ci.yml").write_text(
        "jobs:\n  gates:\n    run: |\n"
        + "".join(f"      {n} {s}\n" for n, s in named), encoding="utf-8")
    (tmp / "scripts").mkdir(parents=True, exist_ok=True)
    for name in shipped:
        (tmp / "scripts" / name).write_text("# gate\n", encoding="utf-8")


def suite_names() -> list[str]:
    manifest = json.loads((REPO / ".guardrails" / "openspec-gate-suite.json")
                          .read_text(encoding="utf-8"))
    return [g["script"] for g in manifest["gates"]]


def test_a_repo_that_ships_every_gate_is_covered(tmp_path: Path) -> None:
    names = suite_names()
    build(tmp_path, [("python3", f"scripts/{n}") for n in names], names)
    rc, out = run(tmp_path)
    assert rc == 0, out
    assert "gate-coverage OK" in out


def test_a_provisioned_untracked_devgate_counts_as_shipped(tmp_path: Path) -> None:
    """The onboarding contract requires .devgate to be untracked, so the index
    can never see the framework scripts a consumer actually runs. A verified
    provisioned .devgate/scripts must satisfy the census (2026-12-17)."""
    names = suite_names()
    provisioned = names[0]
    shipped = [n for n in names if n != provisioned]
    build(tmp_path, [("python3", f"scripts/{n}") for n in names], shipped)
    devgate = tmp_path / ".devgate" / "scripts"
    devgate.mkdir(parents=True)
    (devgate / provisioned).write_text("# gate\n", encoding="utf-8")
    rc, out = run(tmp_path)
    assert rc == 0, out
    assert "gate-coverage OK" in out


def test_a_missing_gate_is_a_gap(tmp_path: Path) -> None:
    names = suite_names()
    # every gate but the proof gate is wired and shipped
    kept = [n for n in names if n != "openspec_proof_gate.py"]
    build(tmp_path, [("python3", f"scripts/{n}") for n in kept], kept)
    rc, out = run(tmp_path)
    assert rc == 1, out
    assert "gate-coverage FAIL" in out
    assert "proof-gate" in out and "openspec_proof_gate.py" in out


def test_a_named_but_unshipped_gate_is_also_a_gap(tmp_path: Path) -> None:
    names = suite_names()
    build(tmp_path, [("python3", f"scripts/{n}") for n in names],
          [n for n in names if n != "gen-checksums.py"])
    rc, out = run(tmp_path)
    assert rc == 1, out
    assert "does not ship it" in out


def test_no_ci_at_all_never_reads_green(tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    rc, out = run(tmp_path)
    assert rc != 0
    assert "nothing runs the suite at all" in out


# --- fw-gate-suite-02: the fleet result is visible, and never charged to the
# hub ---------------------------------------------------------------------

LANE = REPO / "scripts" / "lane" / "gate-coverage-fleet.sh"


def fleet_root(tmp_path: Path, uncovered: list[str] | None = None) -> Path:
    """A fleet tree whose members are named as the suite manifest names them."""
    manifest = json.loads((REPO / ".guardrails" / "openspec-gate-suite.json")
                          .read_text(encoding="utf-8"))
    names = suite_names()
    root = tmp_path / "fleet"
    for repo in manifest["fleet"]:
        (root / repo).mkdir(parents=True)
        wired = [n for n in names if not (uncovered and repo in uncovered)]
        build(root / repo, [("python3", f"scripts/{n}") for n in wired], wired)
    return root


def run_lane(root: Path, tmp_path: Path) -> tuple[int, str]:
    summary = tmp_path / "summary.md"
    env = {"PATH": "/usr/bin:/bin", "FLEET_ROOT": str(root),
           "GITHUB_STEP_SUMMARY": str(summary)}
    r = subprocess.run(["bash", str(LANE)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env, cwd=str(REPO))
    out = (r.stdout or "") + (r.stderr or "")
    if summary.is_file():
        out += summary.read_text(encoding="utf-8")
    return r.returncode, out


def test_the_fleet_lane_reports_a_covered_fleet(tmp_path: Path) -> None:
    rc, out = run_lane(fleet_root(tmp_path), tmp_path)
    assert rc == 0, out
    assert "gate-coverage-fleet OK" in out, out


def test_a_fleet_gap_is_reported_and_never_blocks_the_hub(tmp_path: Path) -> None:
    root = fleet_root(tmp_path, uncovered=["missioncontrol"])
    rc, out = run_lane(root, tmp_path)
    # the other repo's debt is visible AND this repo's push is not charged for it
    assert rc == 0, out
    assert "missioncontrol: gate" in out, out
    assert "advisory" in out.lower(), out
    assert "gate-coverage-fleet FAIL" in out, out


def test_the_fleet_lane_reports_not_run_when_no_fleet_tree_is_mounted(
        tmp_path: Path) -> None:
    rc, out = run_lane(tmp_path / "absent", tmp_path)
    assert rc == 0, out
    assert "NOT_RUN" in out, out
    assert "does not exist" in out, out


def test_the_fleet_lane_never_reports_green_for_zero_gates(tmp_path: Path) -> None:
    # An empty fleet tree: not a pass, not a debt list — a named NOT_RUN with
    # the blocker. The lane still exits 0 because it is advisory.
    empty = tmp_path / "empty"
    empty.mkdir()
    rc, out = run_lane(empty, tmp_path)
    assert rc == 0, out
    assert "missing under" in out or "NOT_RUN" in out, out
    assert "gate-coverage-fleet OK" not in out, out


# --- F7: the generated runner honors $root and keeps going after a failure ---

def stub(path: Path, runner: str, log: Path, fail_file: Path) -> None:
    """A gate stub that records its argv and fails only when told to."""
    line = f"{path.name} {'$*' if runner == 'bash' else 'ARGV'}\n"
    if runner == "python3":
        path.write_text(
            "import os, sys\n"
            f"open({str(log)!r}, 'a').write({path.name!r} + ' ' + ' '.join(sys.argv[1:]) + '\\n')\n"
            f"if os.path.exists({str(fail_file)!r}) and {path.name!r} in open({str(fail_file)!r}).read():\n"
            "    sys.exit(1)\n", encoding="utf-8")
    elif runner == "node":
        # the manifest's node gates are .mjs (ESM): `require` is not defined there
        path.write_text(
            "import fs from 'node:fs';\n"
            f"fs.appendFileSync({str(log)!r}, {path.name!r} + ' ' + process.argv.slice(2).join(' ') + '\\n');\n"
            f"if (fs.existsSync({str(fail_file)!r}) && fs.readFileSync({str(fail_file)!r}, 'utf8').includes({path.name!r})) process.exit(1);\n",
            encoding="utf-8")
    else:
        path.write_text(
            "#!/usr/bin/env bash\n"
            f"printf '%s %s\\n' \"${{0##*/}}\" \"$*\" >> {str(log)!r}\n"
            f"if [ -f {str(fail_file)!r} ] && grep -q \"${{0##*/}}\" {str(fail_file)!r}; then exit 1; fi\n",
            encoding="utf-8")
        path.chmod(0o755)
    assert line  # the shape each stub writes


def generated_fixture(tmp_path: Path) -> tuple[Path, Path]:
    """A repo with the manifest's scripts stubbed; returns (root, log)."""
    manifest = json.loads((REPO / ".guardrails" / "openspec-gate-suite.json")
                          .read_text(encoding="utf-8"))
    root = tmp_path / "repo"
    log = root / "calls.log"
    fail_file = root / "fail.txt"
    (root / "scripts").mkdir(parents=True)
    for gate in manifest["gates"]:
        stub(root / "scripts" / gate["script"], gate["runner"], log, fail_file)
    r = subprocess.run([sys.executable, str(CHECK), "--repo", str(root), "--write"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    assert r.returncode == 0, r.stdout + r.stderr
    return root, log


def test_the_generated_runner_has_no_stray_break(tmp_path: Path) -> None:
    root, _ = generated_fixture(tmp_path)
    text = (root / "scripts" / "run-openspec-gates.sh").read_text(encoding="utf-8")
    assert "break" not in text, text
    assert '"$root/scripts/' in text
    assert " --repo ." not in text, "the runner bakes '.' instead of honoring $root"
    assert " --root ." not in text, "the runner bakes '.' instead of honoring $root"


def test_the_generated_runner_evaluates_the_tree_it_is_pointed_at(tmp_path: Path) -> None:
    root, log = generated_fixture(tmp_path)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    r = subprocess.run(["bash", str(root / "scripts" / "run-openspec-gates.sh"),
                        str(root)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(elsewhere))
    assert r.returncode == 0, r.stdout + r.stderr
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == len(suite_names()), lines
    # every repo-scoped argument names the fixture, never the caller's cwd
    for line in lines:
        assert str(root) in line or " --repo " not in line, line


def test_the_generated_runner_names_a_failure_and_still_runs_later_gates(
        tmp_path: Path) -> None:
    root, log = generated_fixture(tmp_path)
    first = suite_names()[0]
    last = suite_names()[-1]
    (root / "fail.txt").write_text(first + "\n", encoding="utf-8")
    r = subprocess.run(["bash", str(root / "scripts" / "run-openspec-gates.sh"),
                        str(root)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(tmp_path))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "gate-suite:" in r.stderr and "FAILED" in r.stderr, r.stderr
    calls = log.read_text(encoding="utf-8")
    assert first in calls, calls
    # the failure is reported, not silently fatal: the last gate still ran
    assert last in calls, calls

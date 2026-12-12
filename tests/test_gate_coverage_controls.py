"""The gate-coverage controls (fw-gate-suite-01/02, 2026-12-12).

A repo that claims to run the AIGGP openspec gate suite must actually carry
every gate in `.guardrails/openspec-gate-suite.json` in its CI runner. The
2026-12-12 census found the hub ran all of them and the other six repos ran
4-8 each — a repo could close requirements with no proof gate, no spec-state
gate and no completion audit ever looking.

Each control builds a synthetic repo and runs the REAL CLI.
"""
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

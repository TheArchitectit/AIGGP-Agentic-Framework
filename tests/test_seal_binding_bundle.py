# // spec: spec-state-05
"""seal_binding_bundle.py — the re-seal ceremony's sealed half: the bundle,
the run citation, and the row's digest agree by construction (G7).

The sealer writes tests.json + closure.json + run.json (the citation: the
command + the base) and the manifest over them; the row pins the manifest
digest; the standalone validator accepts the bundle.
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
SEALER = REPO / "scripts" / "seal_binding_bundle.py"
VALIDATOR = REPO / "scripts" / "evidence-validate.py"

from hub.coherence import canon  # noqa: E402


def _seal(tmp: Path, **overrides) -> tuple[subprocess.CompletedProcess, str]:
    # the sealer re-seals an EXISTING bundle dir (the ceremony's sealed half)
    (tmp / "openspec" / "evidence" / "demo").mkdir(parents=True, exist_ok=True)
    args = [sys.executable, str(SEALER), "--root", str(tmp),
            "--bundle", "openspec/evidence/demo", "--req", "demo-01",
            "--finding-key", "g7-control",
            "--expected", "demo-01 has an independently accepted evidence "
                          "bundle: its scenarios are bound to named tests.",
            "--observed", "The control verified the bindings (the artifact "
                          "exists, the digest matches, the id is named).",
            "--test", "tests/test_demo.py",
            "--run-command", "python3 -m pytest -q tests/test_demo.py",
            "--run-base", "f" * 40, "--run-at", "2026-12-11T00:00:00Z"]
    r = subprocess.run(args, capture_output=True, text=True)
    digest = (r.stdout or "").strip().splitlines()[-1] if r.stdout else ""
    return r, digest


def test_the_seal_writes_the_citation_and_the_row_can_pin_it(tmp_path):
    r, digest = _seal(tmp_path)
    assert r.returncode == 0, r.stderr
    bundle = tmp_path / "openspec" / "evidence" / "demo"
    run = json.loads((bundle / "run.json").read_text(encoding="utf-8"))
    assert run["command"] == "python3 -m pytest -q tests/test_demo.py"
    assert run["head"] == "f" * 40
    assert run["ran_at"] == "2026-12-11T00:00:00Z"
    manifest = json.loads((bundle / "evidence-manifest.json").read_text(
        encoding="utf-8"))
    assert {o["path"] for o in manifest["objects"]} == \
        {"tests.json", "closure.json", "run.json"}
    # the digest the sealer prints IS the manifest digest the row pins
    assert canon.digest_obj("evidence-manifest/v1", manifest) == digest
    # and the independent validator accepts the bundle at that digest
    v = subprocess.run([sys.executable, str(VALIDATOR), str(bundle),
                        "--expected", digest], capture_output=True, text=True)
    assert v.returncode == 0, v.stdout + v.stderr


def test_the_run_args_are_required(tmp_path):
    """A seal without the citation is the pre-citation shape — the sealer
    refuses at the door (the gate would name it on the row)."""
    r, _ = _seal(tmp_path)
    assert r.returncode == 0, r.stderr
    bundle = tmp_path / "openspec" / "evidence" / "demo"
    no_cmd = subprocess.run(
        [sys.executable, str(SEALER), "--root", str(tmp_path),
         "--bundle", "openspec/evidence/demo", "--req", "demo-01",
         "--finding-key", "g7-control", "--expected", "x", "--observed", "y",
         "--test", "tests/test_demo.py", "--run-base", "f" * 40],
        capture_output=True, text=True)
    assert no_cmd.returncode == 2, no_cmd.stdout + no_cmd.stderr
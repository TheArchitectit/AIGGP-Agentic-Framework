#!/usr/bin/env python3
# spec: spec-fmt-04
"""Controls for the specs-gate negative control (spec-fmt-04).

`scripts/specs-validate-negative-control.sh` exists to prove the pinned
`openspec validate --strict` REFUSES malformed material. A control that has
been downgraded to a no-op would keep the specs lane green, so this suite
controls the control: a validator that ACCEPTS the malformed fixture must
fail the control, a validator that refuses it naming the fixture's designed
defect must satisfy it, and a mis-staged probe (an unknown item) must not
read as a pass either. The real pinned CLI is exercised by the CI specs
lane; these cases pin the control's own two directions without needing it.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONTROL = REPO / "scripts" / "specs-validate-negative-control.sh"
FIXTURE = REPO / "tests" / "fixtures" / "malformed-spec" / "spec.md"

ACCEPTING = "#!/bin/sh\nexit 0\n"
REJECTING = ('#!/bin/sh\necho "Spec must have a Purpose section" >&2\n'
             "exit 1\n")
UNKNOWN_ITEM = ('#!/bin/sh\necho "Unknown item: broken-probe" >&2\n'
                "exit 1\n")


def _stage(tmp: Path, cli_body: str) -> Path:
    """A DevGate checkout shape: the control, its fixture, a scripted CLI."""
    root = tmp / "devgate"
    (root / "scripts").mkdir(parents=True)
    shutil.copy2(CONTROL, root / "scripts" / CONTROL.name)
    fixture = root / "tests" / "fixtures" / "malformed-spec"
    fixture.mkdir(parents=True)
    shutil.copy2(FIXTURE, fixture / "spec.md")
    binary = root / "node_modules" / ".bin" / "openspec"
    binary.parent.mkdir(parents=True)
    binary.write_text(cli_body, encoding="utf-8")
    binary.chmod(0o755)
    return root / "scripts" / CONTROL.name


def _run(script: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", str(script)], capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=120)


def test_an_accepting_validator_fails_the_control(tmp_path):
    """spec-fmt-04 scenario: validator accepts malformed input."""
    r = _run(_stage(tmp_path, ACCEPTING))
    assert r.returncode != 0, (
        "the control accepted a validator that accepts malformed material: "
        + r.stdout + r.stderr)
    assert "NEGATIVE CONTROL FAILED" in r.stderr, r.stdout + r.stderr


def test_a_validator_naming_the_designed_defect_satisfies_the_control(tmp_path):
    r = _run(_stage(tmp_path, REJECTING))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "negative control passed" in r.stdout, r.stdout + r.stderr


def test_a_rejection_for_an_unrelated_reason_is_not_a_pass(tmp_path):
    r = _run(_stage(tmp_path, UNKNOWN_ITEM))
    assert r.returncode != 0, r.stdout + r.stderr
    assert "MISCONFIGURED" in r.stderr, r.stdout + r.stderr


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

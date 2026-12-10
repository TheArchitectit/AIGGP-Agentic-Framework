"""Behavioral controls for the openspec sha256 proof gate (rule-proof-01..04).

The 2026-12-10 vacuous-green review found five vectors where --check reported
green without a digest-bound proof of coded work. These controls pin the
tightened contract:

  F1  an empty scan (no spec files / no requirement IDs) fails --check and
      --gaps — never a green pass;
  F2  a recorded absence is a GAP, never a proof;
  F3  a circular proof (the requirement's own spec, or the gate's own records)
      is rejected;
  F5  an implementation entry must bind its bytes (path + sha256) — a sha-less
      entry is a claim, not a proof;

plus the positive controls (source markers and digest-bound gap entries prove)
and the ledger reconciliation failures (not-in-ledger, hash drift).
"""
import json
import subprocess
import sys
from pathlib import Path

GATE = Path(__file__).resolve().parents[1] / "scripts" / "openspec_proof_gate.py"

SPEC = """# demo

## Purpose

Demo spec for the proof-gate controls.

## Requirements

### Requirement: The demo behavior holds
<!-- id: demo-01 -->

The demo SHALL demonstrate the behavior.

#### Scenario: It works
- WHEN the demo runs
- THEN it works.
"""


def make_tree(root: Path, gap_features=None, marker: str | None = None) -> None:
    (root / "openspec" / "specs" / "demo").mkdir(parents=True)
    (root / "openspec" / "specs" / "demo" / "spec.md").write_text(SPEC, encoding="utf-8")
    (root / ".guardrails").mkdir(parents=True)
    if gap_features is not None:
        (root / ".guardrails" / "gap-features.json").write_text(
            json.dumps({"note": "control fixture", "features": gap_features}, indent=1),
            encoding="utf-8")
    if marker is not None:
        (root / "demo_impl.py").write_text(f"# spec: {marker}\nprint('demo')\n",
                                           encoding="utf-8")


def run_gate(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GATE), "--root", str(root), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120)


def build(root: Path) -> None:
    r = run_gate(root, "--build")
    assert r.returncode == 0, r.stdout + r.stderr


def test_empty_scan_fails_check_and_gaps(tmp_path):
    # F1: "nothing to prove" must not read as green for the gate paths.
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 3, r.stdout + r.stderr
    assert "never a green pass" in r.stdout + r.stderr
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 3, g.stdout + g.stderr


def test_recorded_absence_is_a_gap_not_a_proof(tmp_path):
    # F2: the audit fixture proved the contradiction "0/1 proven … OK".
    make_tree(tmp_path, gap_features=[{"id": "demo-01", "absence": "deferred"}])
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "unproven (1)" in r.stdout + r.stderr
    # --gaps still records the absence (it is the gap record, not a proof).
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 0, g.stdout + g.stderr
    assert "recorded-absent" in g.stdout
    rep = run_gate(tmp_path, "--gaps", "--report")
    assert "ABSENT (recorded)" in rep.stdout


def test_circular_spec_proof_is_rejected(tmp_path):
    # F3: the requirement's own spec cannot be its implementation.
    make_tree(tmp_path)
    spec = tmp_path / "openspec" / "specs" / "demo" / "spec.md"
    import hashlib
    sha = hashlib.sha256(spec.read_bytes()).hexdigest()
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture", "features": [
            {"id": "demo-01", "implementation": {
                "path": "openspec/specs/demo/spec.md", "sha256": sha}}]}, indent=1),
        encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "unproven (1)" in r.stdout + r.stderr
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 1, g.stdout + g.stderr
    assert "circular proof" in g.stdout


def test_sha_less_entry_is_rejected(tmp_path):
    # F5: path without a digest binds nothing.
    make_tree(tmp_path, gap_features=[{"id": "demo-01",
                                       "implementation": {"path": "proof.md"}}])
    (tmp_path / "proof.md").write_text("a claim with no digest binding\n", encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 1, g.stdout + g.stderr
    assert "no sha256 binding" in g.stdout


def test_source_marker_proves(tmp_path):
    make_tree(tmp_path, marker="demo-01")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "source-marked" in r.stdout


def test_gap_entry_with_digest_proves(tmp_path):
    import hashlib
    make_tree(tmp_path)
    doc = tmp_path / "evidence.md"
    doc.write_text("the requirement's evidence document\n", encoding="utf-8")
    sha = hashlib.sha256(doc.read_bytes()).hexdigest()
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture", "features": [
            {"id": "demo-01", "implementation": {"path": "evidence.md", "sha256": sha}}]},
        indent=1), encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "gap-manifest-bound" in r.stdout


def test_hash_drift_fails(tmp_path):
    import hashlib
    make_tree(tmp_path)
    doc = tmp_path / "evidence.md"
    doc.write_text("the sealed bytes\n", encoding="utf-8")
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture", "features": [
            {"id": "demo-01", "implementation": {
                "path": "evidence.md", "sha256": "sha256:" + "0" * 64}}]},
        indent=1), encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 1 and "sha256 drift" in g.stdout, g.stdout


def test_new_requirement_without_ledger_entry_fails(tmp_path):
    make_tree(tmp_path, marker="demo-01")
    (tmp_path / ".guardrails" / "openspec-proof-ledger.json").write_text(
        json.dumps({"schema": "devgate.openspec-proof/v1", "requirements": {},
                    "summary": {"total": 0, "proven": 0, "unproven": 0}}), encoding="utf-8")
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "not-in-ledger" in r.stdout


def test_gap_audit_flags_unrecorded_feature(tmp_path):
    make_tree(tmp_path, gap_features=[{"id": "demo-01"}])
    build(tmp_path)
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 1, g.stdout + g.stderr
    assert "no implementation and no recorded absence" in g.stdout
    rep = run_gate(tmp_path, "--gaps", "--report")
    assert "UNRECORDED" in rep.stdout

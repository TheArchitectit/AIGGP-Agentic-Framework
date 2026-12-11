# // spec: rule-proof-01, rule-proof-02, rule-proof-03, rule-proof-04,
# // spec: rule-proof-05, rule-proof-06
"""Behavioral controls for the openspec sha256 proof gate (rule-proof-01..06).

The 2026-12-10 reviews (the vacuous-green review + the 100%-agent-run
closure) found the vectors where --check reported green without a
digest-bound proof of coded work. These controls pin the contract:

  F1  an empty scan (no spec files / no requirement IDs) fails --check and
      --gaps — never a green pass;
  F2  a recorded absence is a GAP, never a proof;
  F3  a circular proof (the requirement's own spec, or the gate's own records)
      is rejected;
  F5  an implementation entry must bind its bytes (path + sha256);
  F7  the manifest's entries need an INDEPENDENT acceptance — a sealed claim
      the writer cannot self-certify, current against the entries digest
      (on a 100%-agent-run platform that claim is the truth check);
  F8  the cited artifact must NAME the requirement id (the document-side
      marker — a citation whose artifact never mentions the requirement
      proves nothing);

plus the positive controls (source markers and digest-bound, named,
independently-accepted gap entries prove) and the ledger reconciliation
failures (not-in-ledger, hash drift).
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GATE = REPO / "scripts" / "openspec_proof_gate.py"
sys.path.insert(0, str(REPO))
from hub.coherence import verification  # noqa: E402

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


def write_acceptance(root: Path, features: list) -> dict:
    """The manifest's independent acceptance — produced through the claim
    machinery exactly as the fleet's audit role produces it (the claim the
    writer cannot self-certify)."""
    from hub.coherence import canon
    digest = canon.digest_obj("subject-manifest/v1", features)
    claim = verification.new_claim(
        "gap-manifest-acceptance",
        "the gap manifest's implementation entries are each realized by "
        "their cited artifact",
        subject_digest=digest, actor="writer-agent")
    verification.bind(claim, "entries", digest)

    def audit_verifier(_c):
        return True, {
            "observation": "the audit role re-resolved every entry: the "
                           "artifact exists, its sha256 matches the entry, "
                           "and the artifact names the requirement id; the "
                           "proof gate --check ran green at the reviewed tree",
            "verifier_session": "audit-session-control",
        }

    verification.verify_independently(claim, audit_verifier,
                                      observed_digests={"entries": digest})
    path = root / ".guardrails" / "gap-acceptance.claim.json"
    path.write_text(json.dumps(claim, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    return {"path": ".guardrails/gap-acceptance.claim.json",
            "sha256": verification.digest_claim(claim)}


def make_tree(root: Path, gap_features=None, marker: str | None = None,
              acceptance=True) -> None:
    (root / "openspec" / "specs" / "demo").mkdir(parents=True)
    (root / "openspec" / "specs" / "demo" / "spec.md").write_text(SPEC, encoding="utf-8")
    (root / ".guardrails").mkdir(parents=True)
    if gap_features is not None:
        manifest = {"note": "control fixture", "features": gap_features}
        if acceptance:
            manifest["acceptance"] = write_acceptance(root, gap_features)
        (root / ".guardrails" / "gap-features.json").write_text(
            json.dumps(manifest, indent=1), encoding="utf-8")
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
    sha = hashlib.sha256(spec.read_bytes()).hexdigest()
    features = [{"id": "demo-01", "implementation": {
        "path": "openspec/specs/demo/spec.md", "sha256": sha}}]
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture",
        "acceptance": write_acceptance(tmp_path, features),
        "features": features}, indent=1), encoding="utf-8")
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
    (tmp_path / "proof.md").write_text("demo-01: a claim with no digest binding\n",
                                       encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 1, g.stdout + g.stderr
    assert "no sha256 binding" in g.stdout


def test_artifact_must_name_the_requirement(tmp_path):
    # F8: a citation whose artifact never mentions the requirement proves
    # nothing — the document-side marker.
    make_tree(tmp_path, gap_features=[{"id": "demo-01", "implementation": {
        "path": "proof.md", "sha256": ""}}])
    doc = tmp_path / "proof.md"
    doc.write_text("a document that never mentions the requirement id\n",
                   encoding="utf-8")
    sha = hashlib.sha256(doc.read_bytes()).hexdigest()
    features = [{"id": "demo-01", "implementation": {"path": "proof.md",
                                                    "sha256": sha}}]
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture",
        "acceptance": write_acceptance(tmp_path, features),
        "features": features}, indent=1), encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "unproven (1)" in r.stdout + r.stderr
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 1, g.stdout + g.stderr
    assert "does not name the requirement id" in g.stdout


def test_missing_acceptance_voids_every_proof(tmp_path):
    # F7: without the audit role's claim, no entry proves — even a perfect one.
    make_tree(tmp_path, acceptance=False)
    doc = tmp_path / "proof.md"
    doc.write_text("demo-01: the requirement's evidence document\n", encoding="utf-8")
    sha = hashlib.sha256(doc.read_bytes()).hexdigest()
    features = [{"id": "demo-01", "implementation": {"path": "proof.md",
                                                    "sha256": sha}}]
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture", "features": features}, indent=1), encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "no acceptance claim" in r.stdout + r.stderr
    assert "unproven (1)" in r.stdout + r.stderr
    g = run_gate(tmp_path, "--gaps")
    assert g.returncode == 1, g.stdout
    rep = run_gate(tmp_path, "--gaps", "--report")
    assert "UNACCEPTED" in rep.stdout, rep.stdout


def test_self_certified_acceptance_is_rejected(tmp_path):
    # F7: VERIFIED without the independent verification record is rejected —
    # an actor cannot certify itself.
    make_tree(tmp_path, gap_features=[{"id": "demo-01", "absence": "deferred"}])
    claim_path = tmp_path / ".guardrails" / "gap-acceptance.claim.json"
    claim = json.loads(claim_path.read_text(encoding="utf-8"))
    claim["independent_verification"] = None
    claim_path.write_text(json.dumps(claim, indent=2, sort_keys=True), encoding="utf-8")
    manifest_path = tmp_path / ".guardrails" / "gap-features.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["acceptance"]["sha256"] = verification.digest_claim(claim)
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "self-certified" in r.stdout + r.stderr


def test_stale_acceptance_is_rejected(tmp_path):
    # F7: the claim's entries digest is the staleness anchor — entries
    # changed after verification need a fresh claim.
    make_tree(tmp_path, gap_features=[{"id": "demo-01", "absence": "deferred"}])
    manifest_path = tmp_path / ".guardrails" / "gap-features.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["features"].append({"id": "demo-02", "absence": "added later"})
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "stale" in r.stdout + r.stderr


def test_source_marker_proves(tmp_path):
    make_tree(tmp_path, marker="demo-01")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "source-marked" in r.stdout


def test_gap_entry_with_digest_proves(tmp_path):
    make_tree(tmp_path)
    doc = tmp_path / "proof.md"
    doc.write_text("demo-01: the requirement's evidence document\n", encoding="utf-8")
    sha = hashlib.sha256(doc.read_bytes()).hexdigest()
    features = [{"id": "demo-01", "implementation": {"path": "proof.md",
                                                    "sha256": sha}}]
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture",
        "acceptance": write_acceptance(tmp_path, features),
        "features": features}, indent=1), encoding="utf-8")
    build(tmp_path)
    r = run_gate(tmp_path, "--check")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "gap-manifest-bound" in r.stdout


def test_hash_drift_fails(tmp_path):
    make_tree(tmp_path)
    doc = tmp_path / "proof.md"
    doc.write_text("demo-01: the sealed bytes\n", encoding="utf-8")
    features = [{"id": "demo-01", "implementation": {
        "path": "proof.md", "sha256": "0" * 64}}]
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture",
        "acceptance": write_acceptance(tmp_path, features),
        "features": features}, indent=1), encoding="utf-8")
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

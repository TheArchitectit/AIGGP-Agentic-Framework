# spec: dg02-recon-proof-01, dg02-recon-proof-03
"""The reconciliation proof qualification's OPEN-CORE half (2026-12-12).

The qualification controls split along the package boundary (REPO-002):

  * the controls that drive the reconciler live inside the boundary package's
    own suite, where the allowed direction is boundary -> core and the
    extraction rehearsal can run them with the package alone;
  * the controls that read the OPEN CORE's catalog (`spec_index.classify`,
    `spec_state_gate.validate_row`) and the change delta's own text live here.
    They never import the boundary package - they are the other half of the
    same requirement, and the closure cell names both files.

Scenario halves kept here:

  * `dg02-recon-proof-01` - the published delta NAMES `halted` as an identity
    input (the identity computation itself is exercised in the package's
    suite);
  * `dg02-recon-proof-03` - a claim without a proving ledger row stays
    UNPROVEN, and the state gate refuses a terminal row with no sealed bundle.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
for p in (str(REPO), str(REPO / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import spec_index  # noqa: E402
import spec_state_gate  # noqa: E402

DELTA_SPEC = (REPO / "openspec" / "changes"
              / "qualify-dg02-reconciliation-proof-gaps" / "specs"
              / "reconciliation-proof-qualification" / "spec.md")


# --- dg02-recon-proof-01: identity inputs are explicit and immutable --------

def test_dg02_recon_proof_01_halted_is_named_by_the_specification():
    """Scenario: halted is an identity input.

    The published requirement text names `halted` as an input that changes the
    reconciliation identity - a contract the identity computation in the
    package's suite must keep. (This half asserts the SPEC side; the identity
    values are asserted beside the code.)
    """
    text = DELTA_SPEC.read_text(encoding="utf-8")
    block = text[text.index("<!-- id: dg02-recon-proof-01 -->"):]
    block = block[:block.index("<!-- id: dg02-recon-proof-02 -->")]
    assert "halted" in block, "the identity contract must name `halted`"


# --- dg02-recon-proof-03: qualification evidence is independently sealed ----

def test_dg02_recon_proof_03_incomplete_proof_stays_unproven():
    """Scenario: incomplete proof.

    A requirement claiming EXERCISED whose proof is incomplete — no proving
    ledger row (and with it no sealed bundle, no expected digest) — stays
    UNPROVEN in the catalog, and the spec-state gate's row schema refuses a
    terminal transition that carries no sealed evidence: a claim without a
    bundle can never become a transition. A malformed migration marker is an
    error, never a silent drop.
    """
    cells = {"proof-row-01": "EXERCISED"}
    reqs = ["proof-row-01"]
    # No ledger row: the claim is unproved — UNPROVEN, whatever the cell says.
    status, detail = spec_index.classify("fake-cap", cells, None, reqs, {}, {})
    assert status == "UNPROVEN", (status, detail)
    assert "lack a proving ledger row" in detail, detail
    # A proving ledger row is what promotes it — the row, never the claim.
    rows = {("fake-cap", "proof-row-01"): "EXERCISED"}
    status, _ = spec_index.classify("fake-cap", cells, None, reqs, rows, {})
    assert status == "CLOSED", status
    # The gate's schema: a terminal row without its sealed bundle + digest is
    # a violation — no transition without the evidence.
    bare = {"schema": "v1", "spec": "fake-cap", "req": "proof-row-01",
            "from": "OPEN", "to": "EXERCISED",
            "opened_commit": "a" * 40, "landed_commit": "b" * 40,
            "tests": ["tests/test_dg02_recon_proof.py"], "at": "2026-12-11T00:00:00Z"}
    problems = spec_state_gate.validate_row(bare, 0)
    assert any("sealed bundle" in p for p in problems), problems
    sealed = dict(bare,
                  evidence="openspec/evidence/proof-row-01",
                  evidence_digest="sha256:" + "0" * 64)
    assert spec_state_gate.validate_row(sealed, 0) == [], \
        spec_state_gate.validate_row(sealed, 0)
    # The migration marker file: a malformed row is an error, never dropped.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / "unproven.jsonl"
        bad.write_text('{"schema":"unproven-v1","spec":"c","req":"r"}\n',
                       encoding="utf-8")
        try:
            spec_index.unproven_states(bad)
            raise AssertionError("a malformed marker must be an error")
        except ValueError as e:
            assert "unproven-v1" in str(e) or "missing" in str(e), e

# Publish the openspec proof gate's requirements (rule-proof-01..04)

## Why

The sha256 proof gate (`scripts/openspec_proof_gate.py`) carries a source
marker naming `rule-proof-01` … `rule-proof-04` — four requirement ids that
no published spec declares. The gate's contract lived only in its docstring:
the marker cited phantom ids, so the gate's behavior was unpinned by the spec
tree (finding F6 of the 2026-12-10 vacuous-green review). The same review
found five vectors where `--check` reported green without a digest-bound
proof of coded work (F1 empty scan, F2 recorded absence accepted as a proof,
F3 circular proof, F5 sha-less implementation entry, F4 no behavioral suite).
Publishing the requirements pins the tightened contract.

## What Changes

- Adds the `openspec-proof-gate` capability with the four requirements the
  gate's marker already names: the binding (rule-proof-01), the hard-gate
  check (rule-proof-02), the digest-bound proof surface (rule-proof-03), and
  the empty-scan / gap-audit honesty (rule-proof-04).
- The gate is tightened to match: an empty scan fails `--check`/`--gaps`
  (exit 3), a recorded absence is a gap record and never a proof, a circular
  implementation (the requirement's own spec or the gate's own records) is
  rejected, and an implementation entry must bind its bytes (path + sha256).
- The behavioral control suite (`tests/test_openspec_proof_gate.py`) pins the
  contract: the five vectors plus the positive controls and the ledger
  reconciliation failures.

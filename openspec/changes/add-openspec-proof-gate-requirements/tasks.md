# Tasks

## 1. Requirements and the tightened gate

- [x] Publish the four requirements the gate's marker already names
      (rule-proof-01..04) as the `openspec-proof-gate` capability.
- [x] Tighten the gate to the published contract: empty scan fails (exit 3),
      recorded absence is a gap and never a proof, circular implementations
      are rejected, implementation entries must bind their bytes.
- [x] Add the behavioral control suite (`tests/test_openspec_proof_gate.py`)
      pinning the five vacuous-green vectors plus the positive controls and
      the ledger reconciliation failures.
- [x] Archive the change and publish the spec; write the capability Purpose
      (the archive's TBD placeholder step) and re-validate strict.

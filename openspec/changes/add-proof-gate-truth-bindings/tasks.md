# Tasks

## 1. The truth bindings

- [x] Publish `rule-proof-05` (the artifact names the requirement) and
      `rule-proof-06` (the entries carry an independent acceptance) as
      ADDED requirements of the `openspec-proof-gate` capability.
- [x] Enforce both in the gate (the content-binding + `check_acceptance`
      paths) and add the audit role's instrument
      (`scripts/seal-gap-acceptance.py` — it refuses to seal what the gate
      refuses).
- [x] Pin the contract in `tests/test_openspec_proof_gate.py` (the
      content-binding control + the missing/self-certified/stale acceptance
      controls + the positive control).
- [x] Archive the change and merge the delta; update the capability's Status
      + closure table (6 of 6 EXERCISED), the plan rows, and the ledger rows
      with the sealed evidence bundles.

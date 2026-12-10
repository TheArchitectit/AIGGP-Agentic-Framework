# Tasks

## 1. The uniform gate report

- [x] Publish `gate-report-01..03` (the digest-bound report, the uniform
      shape, the emptiness refusal) as ADDED requirements of the
      `gate-execution-contract` capability.
- [x] Add `scripts/gate_report.py` (the reporter + the `finish` adoption
      shim) and pin the contract in `tests/test_gate_report.py`.
- [x] Adopt the report in every census gate (24 gates: the python shim, the
      shell verdict wrap, the JS exit wrap).
- [x] Archive the change and merge the delta; update the capability's
      Status + closure table, the plan rows, and the ledger rows with the
      sealed evidence bundles.

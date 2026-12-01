# Tasks

## 1. Contract and model qualification

- [x] 1.1 Resolve whether `halted` belongs in the `fleet-003-01` identity list; it participates in the existing identity implementation and remains named by the qualification requirement. The identity-only-halt regression and existing fixture digest remain unchanged. Receipt: `fleet-manager/tests/test_reconcile_v1.py`, 2026-12-01.
- [x] 1.2 Qualify public result-constructor ownership for drifts, changes and deferred collections with post-construction mutation controls and provenance/accounting assertions. The public `Reconciliation` constructor retains the existing tuple-only contract for observations, drifts, candidates and changes; it defensively copies an accepted deferred list to a tuple and rejects unsupported generator/set/map inputs with named `ReconcileError` values. Candidate/submit/defer consistency remains enforced. Receipt: `fleet-manager/tests/test_reconcile_ownership_v1.py`, 2026-12-01.
- [x] 1.3 A draining host requires a positive observation before destructive `complete_drain`: missing observation emits `drain_blocked` and no candidate, including when desired assignment capacity is empty; an explicit empty report resumes ordinary caps. Receipt: `fleet-manager/tests/test_reconcile_v1.py`, 2026-12-01.
- [x] 1.4 Preserve the distinction between four hand-written fixture result fields and the seven other envelope keys covered by full-document replay. The nine-document canonical replay is recorded in the task-1.1/1.3 receipt, 2026-12-01.
- [x] 1.5 Qualify candidate partition identity separately: `Reconciliation` now compares multiplicities across submitted and deferred changes, so duplicate candidates cannot hide an unlisted deferred change. The regression retains valid factory/fixture behavior and refuses `(A, A)` paired with deferred `(A, B)`. Receipt: `fleet-manager/tests/test_reconcile_ownership_v1.py`, 2026-12-01.

## 2. Historical evidence and acceptance

- [x] 2.1 Replay the historical, batch-review and corrected fleet packages independently. The [receipt](evidence.md#independent-historical-and-corrected-replay) records UTC times, commands, the digest of all nine complete documents, and the test counts.
- [x] 2.2 Seal and verify the four row review findings and their shared receipt. Batch 014 binds each row to its individual finding digest and the receipt digest.
- [ ] 2.3 Verify the predecessor chain, all checked-in/reachable evidence manifests, raw disposition/receipt/manifest hashes and negative mutation controls.
- [ ] 2.4 Keep all four rows `UNPROVEN` until the requirement-specific bundle and expected digest are independently accepted; then run the canonical state gate with no invented transition.

# Tasks

## 1. Contract and model qualification

- [x] 1.1 Resolve whether `halted` belongs in the `fleet-003-01` identity list; retain a control that changes only `halted` and a normative review receipt.
- [x] 1.2 Qualify public result-constructor ownership for drifts, changes and deferred collections with post-construction mutation controls and provenance/accounting assertions. The public `Reconciliation` constructor retains the existing tuple-only contract for observations, drifts, candidates and changes; it defensively copies an accepted deferred list to a tuple and rejects unsupported generator/set/map inputs with named `ReconcileError` values. Candidate/submit/defer consistency remains enforced. Receipt: `fleet-manager/tests/test_reconcile_ownership_v1.py`, 2026-12-01.
- [x] 1.3 Decide and qualify the silent-draining-host/no-observation policy for `fleet-003-03`; require a no-mutation negative control.
- [x] 1.4 Preserve the distinction between four hand-written fixture result fields and the seven other envelope keys covered by full-document replay.
- [x] 1.5 Qualify candidate partition identity separately: an independent control found duplicate candidates `(A, A)` paired with deferred `(A, B)` can pass the existing aggregate checks while `B` is absent and nothing is submitted. Preserve this as a distinct follow-up; task 1.2 changes ownership only and does not claim to fix arbitrary duplicate/partition corruption.

## 2. Historical evidence and acceptance

- [x] 2.1 Re-run the historical range and live-head suite from clean snapshots using the portable pinned command; retain exact UTC receipts and the full replay digest.
- [x] 2.2 Seal four row findings and one shared receipt finding; bind each row to its individual finding digest and the receipt digest.
- [ ] 2.3 Verify the predecessor chain, all checked-in/reachable evidence manifests, raw disposition/receipt/manifest hashes and negative mutation controls.
- [ ] 2.4 Keep all four rows `UNPROVEN` until the requirement-specific bundle and expected digest are independently accepted; then run the canonical state gate with no invented transition.

## Verification receipts

The [December 1 replay](evidence.md#independent-historical-and-corrected-replay) records the historical and corrected fleet results. The identity includes `halted`. A silent draining host stays blocked until it reports an observation. All nine fixture documents retain their canonical bytes, and the ownership suite rejects a deferred change absent from the candidate list. The same receipt identifies the four sealed historical findings and their common test receipt.

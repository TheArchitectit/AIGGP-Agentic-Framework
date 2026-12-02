# Sprint plan: v1.4.3 release and consumer qualification

**Baseline:** candidate `6f2ad137908754b0e16d0a4b2349105250ebd8f9`.
**Target:** owner-approved v1.4.3.
**Related work:** [Go marker source change](../2026-12-02-go-source-marker-traceability/proposal.md), [DG-22 release gate](../dg22-prepare-approved-main-release/proposal.md), [consumer evidence boundary](../define-consumer-evidence-boundary/proposal.md).

| Order / role | Work and current state | Evidence to close |
|---|---|---|
| 1. Source maintainer | Go marker change and local qualification **DONE**. | Candidate results, advisory coverage, and schema skip are summarized in the [source-candidate evidence](../../../docs/release-evidence/AIGGP-v1.4.3-source-candidate.md). |
| 2. Independent test auditor | Failure reconciliation and isolated reruns **DONE with evidence limits recorded**. | See the source-candidate evidence for recovered failures, unresolved original subtest identities, replay, broad suite results, and skips. |
| 3. AIGGP CI owner | Candidate native checks **DONE**. | Seven executed CI-HOST-A checks passed; advisory and publish=false skips are recorded in the source evidence. |
| 4. LAB-HOST-2 App operator | Candidate App readbacks **DONE**. | Seven of seven Mission Control App receipts match the native jobs and exact source SHA. |
| 5. Repository owner | Main branch enforcement **OPEN**. | Live protection/ruleset readback and recorded owner disposition. |
| 6. Release owner | v1.4.3 publication **OPEN**. | Annotated tag, exact source, Release Coverage, GitHub Release, and independently hash-verified asset. |
| 7. Image publisher | v1.4.3 image publication **OPEN**. | Build receipt identifies the immutable digest and platform profile. |
| 8. Promotion approver | Consumer digest promotion **OPEN**. | Separate approval and exact consumer pin readback. |
| 9. AIGGP security owner | AIGGP-only all-ref scan **DONE for candidate source**. | Job 143711633829: 86/86 covered, 42/42 matched, zero uncovered. This does not claim owner-wide fleet status. |
| 10. Gateway consumer owner | Exact source/image pin and 62-item mapping **OPEN**. | Gateway gates and owner-reviewed private ledger; public navigation uses only the [verified sprint index](https://github.com/TheArchitectit/rad-gateway/blob/6e53e5baca8cf0335de7dfb94e23de9dae41117d/docs/sprints/openspec/changes.md). Scanner discovery does not close requirements. |
| 11. Documentation owner | Prior release reports **DONE**. | v1.4.1 is byte-identical; v1.4.2's line 19 trailing space normalization and both hashes are recorded in DG-22. |
| 12. Release owner + independent auditor | Final reconciliation **OPEN**. | Exact-release checks, index and DG-22 update, and independent review before archive. Keep remaining limits explicit. |

## Decision boundaries

- A scanner marker demonstrates discovery, not implementation correctness, behavioral test coverage, or requirement closure.
- A successful native job and companion App receipt prove only the exact run/ref they identify.
- A release image publication records bytes; separate owner approval is required before a consumer digest pin changes.
- A one-repository full-history scan is not an owner-wide fleet sweep. AIGGP release publication is not Gateway deployment.
- Private Gateway row data remains in the owner's existing ledger. Public documentation carries aggregate counts and the approved index link only.

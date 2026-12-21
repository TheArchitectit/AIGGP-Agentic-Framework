# Qualify coh-policy, coh-assert and coh-identity evidence gaps

## Why

DG-02 rows DG02-U-002..022 (requirements `coh-pol-01..07`, `coh-assert-01..06`,
`coh-id-01..05`) were never covered by any previous lane. The sealed
disposition records for each row what is missing: most rows have a test
reference but "no row-bound passing test result is sealed"; four rows have no
requirement-specific behavioral test at all ("generic evaluator tests do not
close this gap"), and one row cites a fixture generator where a row-bound
behavioral test is required. Every row additionally carries the acceptance
conjunct, which only the lead's sealing ceremony can close.

Reading the cited tests against the requirement clauses shows one real
behavioral hole: `release_claim_consistency` never binds the release
manifest's inner payload digest to the subject's build payload, so the
`coh-assert-03` scenario "manifest for a different build" reads SATISFIED.

## What Changes

- Run every requirement's own test nodes in isolation at a recorded SHA and
  record exact node IDs and results per row (no aggregate runs claimed as
  row-bound evidence).
- Write requirement-specific behavioral controls where none existed
  (`coh-assert-03`, `coh-assert-04` post-seal phase, `coh-assert-06`,
  `coh-id-03`, `coh-id-05`, plus the `coh-pol-01` reporting-visibility and
  `coh-pol-05` fingerprint clauses) — real calls, red-first where a fix is
  forced.
- Enforce the release-claim inner-payload binding (red-first fix, failure
  registry entry with `fix_commit` left for the lead).
- Fix a test-isolation defect in `tests/test_hub_coherence_attestation.py`
  whose sign/verify nodes only passed when a sibling test leaked signer state.
- Keep every acceptance conjunct, and `coh-pol-07`'s live-host-enforcement
  conjunct, preserved: no ledger row, no spec `Status:` edit, no invented
  history.

## Impact

One evaluator seam (`hub/coherence/release_claim.py`, delegated from
`evaluators.py` under its line limit), six new test suites, one test-isolation
fix, and the DG-02 evidence record for 18 rows. The change proposes no
candidate lifecycle transition and makes no deployment claim.

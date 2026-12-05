# Qualify evaluation-context, evidence and game-regression evidence gaps

## Why

The sealed DG-02 aggregate disposition records 18 never-covered rows —
`coh-ctx-01..05` (DG02-U-047..051), `coh-ev-01..07` (DG02-U-052..058) and
`game-reg-01..06` (DG02-U-062..067) — as UNPROVEN with named missing
conjuncts. Most name qualification gaps rather than absent history: no
isolated row-bound behavioral receipt exists, several scenarios stop short of
the consumer/promotion path, and the game-regression duplicate-append scenario
contradicts observed scanner behavior (the default path reports one line
twice).

## What Changes

- New family-named control modules (`tests/test_coh_ctx_ev_qualification.py`,
  `tests/test_game_reg_qualification.py`) that drive the REAL service entry
  point, the real promotion-consumer seams and the real scanner/logger for
  every behavioral gap the disposition names: month-old replay admission,
  fresh policy-granted recapture, partial-cache-key reevaluation completion,
  promotion-path write failure, reproduction from sealed inputs on a
  replacement runner, retention-expiry reevaluation with re-supplied bytes,
  current signer authority at the promotion decision, disclosure exclusion in
  sealed evidence, detached-approval rejection of an edited package, honest
  duplicate append, and seeded-replay adjudication of a later divergence.
- Red-first fix where a control forces one (the duplicate-pattern scanner
  report), logged through `scripts/log_failure.py` with `fix_commit` left
  `pending` for the lead.
- Isolated row-bound runs of each requirement's own test nodes, with exact
  node IDs, results and the reviewed SHA recorded in this package.

## Impact

No production contract is widened. `scripts/game_regression.py` reporting
changes only where the `game-reg-04` scenario demands one pattern for one
duplicated registry entry. No ledger row, no spec `Status:` edit, no
`tests/expected-counts.json` edit (needed rows are reported to the lead), no
other change package is touched. Genuinely historical conjuncts are preserved
verbatim and stay UNPROVEN.

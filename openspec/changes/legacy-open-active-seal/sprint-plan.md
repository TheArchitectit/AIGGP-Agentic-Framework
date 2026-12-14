# Sprint plan — historical `open` rows read as active

The writer owns the framework-side change and its behavioral controls. An
independent auditor replays both real checkers on a disposable consumer tree
and inspects the seal's provenance against the consumer's own git objects. The
lead owns the consumer pin bump (`.guardrails/devgate-pin.json`, both workflow
refs, the gate-suite-scope row), the final gates, commit and push. The
accountable owner is the framework gate maintainer; the consumer's release
owner accepts the seal file in their own review.

## Assignment

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the framework revision and the consumer's reviewed `base_commit`; confirm the three historical rows are the only legacy `open` rows. |
| S2. Writer | Seal contract + both consumers + disposable controls. Entry point: `tests/test_legacy_status_seal.py`. |
| S3. Independent auditor | Replay the sealed/unsealed matrix from a separate session, recompute the raw-line digests and the historical blob, and confirm the pattern scan includes the sealed row. |
| S4. Lead and consumer owner | Bump the pin, re-run every gate at the pushed head, and accept the consumer seal with the exact reviewed source. |

## Acceptance

The consumer contract is `devgate.legacy-status-seal/v1` at
`<project_root>/.guardrails/legacy-status-seal.json`. A row entry binds a
project overlay row whose `status` is `open` and `fix_commit` is `pending` to
the sha256 of its raw registry line AND to a registry blob at a full 40-hex
commit that is a strict prior ancestor of HEAD. The sealed row is READ AS
`active` by every consumer, so its `regression_pattern` compiles and its
`affected_files` enforce. A row that is not bound — including a new `open` row
or a bundled row — keeps the strict vocabulary error. The manifest may only
shrink: an entry whose row stopped being legacy-shaped is a finding.

Write-side work is green in this session. Independent audit and the consumer
pin bump are `NOT_RUN` here (different session; the lead's push), and the
change is classified WIRED, never EXERCISED, until the ledger row and the
sealed evidence bundle exist.

## Evidence handoff

Give the auditor: the test command, the consumer tree shape, the exact
`base_commit`/blob/line digests, and the two outputs (hygiene scope line and
the regression gate report). Replay with no network and no consumer write.

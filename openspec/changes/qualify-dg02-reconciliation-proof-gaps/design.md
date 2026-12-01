# Design — reconciliation proof qualification

## Evidence boundary

The historical range `40cf0f377ec618b211ee6d25e7c68beb97c013e5..30bd2174e2266c56f92583b845cb2908f0e900e1` is discovery evidence, not a replacement for the empty original citations. Source markers are limited to `reconcile.py` and `test_reconcile_v1.py`; fixture JSON is test data.

Each row requires an independently sealed finding, a shared receipt finding,
the exact reviewed head, source/test paths, named controls, expected digest,
and a state-gate result. A passing current or historical test does not promote
a row by itself.

## Qualification controls

1. Run the historical and live-head reconciliation suites from clean snapshots
   with the pinned Python version and record UTC start/finish times.
2. Replay all nine fixtures and retain the full-document digest. Treat the four
   hand-written result fields as fixture expectations; the seven other envelope
   keys are covered by full replay, not separately claimed as pinned fields.
3. Change only `halted` and assert the identity changes, then reconcile the
   normative wording before closure.
4. Construct the public result value with caller-owned mutable collections,
   mutate them after construction, and assert the value either owns immutable
   copies or rejects the input. Confirm the ordinary factory path separately.
5. Supply a draining host with no observation and assert the chosen policy,
   including no destructive mutation when evidence is absent.

## State rule

No control creates a lifecycle transition. The state gate must replay the
candidate range and report zero transitions while these rows remain
`UNPROVEN`. Only a later evidence-complete candidate may propose promotion.

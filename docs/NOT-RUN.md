# NOT_RUN is a verdict, not a skip

A repo may report `NOT_RUN`, but the row must carry the reason. The fleet
monitor (`scripts/not_run_monitor.py`) reads the gate report and fails when a
`NOT_RUN`/`SKIP` row is anonymous.

## Required row shape

```
<gate>\tNOT_RUN\t<exit>\t<blocker> [owner:@name] [expires:YYYY-MM-DD]
```

`gate-report: <gate> NOT_RUN — <blocker>` lines are accepted too.

## Rules

- `not-run-01` — a NOT_RUN with no blocker is a silent drop: FAIL.
- `not-run-02` — with `--require-owner`, the blocker must name an owner.
- `not-run-03` — with `--require-expiry`, the blocker must carry an expiry.
- Zero NOT_RUN rows means the monitor evaluated nothing: exit 3, never green.

## All repos

The gate suite manifest (`openspec-gate-suite.json`) lists `not-run-monitor`
alongside the code gates. A repo that runs its suite without it is a coverage
gap, not a clean run. The reusable workflow is
`templates/github-workflows/not-run-monitor.yml`.

## BiteClub example

`scripts/gate-fleet.sh --report gate-fleet.tsv` writes the blocker line from the
first error the gate emitted, then runs the monitor over that report as the
last blocking row.

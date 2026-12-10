# Drift workflow setup instructions

**Requirement:** drift-workflow-setup-instructions / drift-setup-note-01 —
the drift workflow documents the ignored `.devgate/` checkout path and
requires a reviewed full commit for `DEVGATE_SHA`.

## The ignored `.devgate/` checkout path

The upstream-gate replay checks out the pinned AIGGP framework at
`.devgate/` in the consumer workspace — the same path every consumer uses:

- The consumer repository carries `.devgate/` as an **ignored checkout**
  (the consumer's `.gitignore` names it; AGT's verify-approved-aiggp action
  asserts `.devgate` is ignored and untracked — "must remain an untracked
  consumer checkout").
- RADCA carries it as a tracked submodule; the other consumers (gateway,
  openmcp, missioncontrol, OAP, openagentplatform) fetch it at the pin into
  the ignored path (upstream-devgate.sh: `mv -- "$framework"
  "$consumer/.devgate"`).
- The scanner's skip set names `.devgate` (SCAN_SKIP) — the framework
  checkout is never itself scanned; the consumer's tree is.

The setup note, in full: a consumer that replays the upstream gates fetches
the pinned framework into `.devgate/` — an ignored (or submodule) checkout,
never committed by the consumer — and the gates run from
`.devgate/scripts/` against the consumer's root.

## `DEVGATE_SHA` requires a reviewed full commit

- The pin is a **reviewed full lowercase commit SHA** — 40 hex characters,
  never a branch, never a tag, never an abbreviated ref.
  `scripts/provision_devgate.sh` (gateway): `DEVGATE_SHA must be a reviewed
  full lowercase commit SHA` (the regex `^[0-9a-f]{40}$`), and the checkout
  is verified at the pin (`git rev-parse HEAD == pin`) after fetch.
- `scripts/gates/upstream-devgate.sh` (openmcp): `pin=<40-hex>` — the
  framework is fetched `--depth=1` at the pin and verified
  (`git rev-parse HEAD == pin`) before any gate runs.
- The pin is **reviewed**: it lands by a committed pin bump (the workflow
  env, the script constant, or the submodule gitlink) — the review is the
  commit that moves it, and the CI identity check fails closed on a mismatch
  (AGT's verify-approved-aiggp: "AIGGP checkout mismatch: expected … got …").

## The current pins (2026-12-10)

| Consumer | Pin mechanism | Pin |
|---|---|---|
| rad-gateway | `DEVGATE_SHA` (devgate-gates.yml) | `67ba73cd56c3…` |
| R.A.D.1.C.A.1 | `.devgate` submodule gitlink | `67ba73cd56c3…` |
| agent-guardrails-template | verify-approved-aiggp action ref | `67ba73cd56c3…` |
| openagentplatform | `.devgate` submodule gitlink | `67ba73cd56c3…` |
| missioncontrol | `DEVGATE_REF` (devgate-gates.yml) | `67ba73cd56c3…` |
| radicalopenmcpplatform | `pin=` (upstream-devgate.sh) | `64e5640ce747…` |

The rule: the ignored checkout path + the reviewed full commit — both
recorded here so a new consumer wires the drift workflow without
re-deriving them.

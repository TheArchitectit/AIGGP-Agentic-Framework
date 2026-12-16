# Wire the declared gates into CI

## Why

Four scripts in this repo declare themselves gates and are never invoked by any
workflow. A gate that no job runs cannot fail a build, so the protection it claims
does not exist on `main`.

| Gate | Self-declaration | CI refs |
|---|---|---|
| `spec-state-validate-negative-control.sh` | "Spec-state gate negative control (Gate 1.7)" | 0 |
| `bundle-size-check.mjs` | "post-build chunk budget gate" | 0 |
| `schema-health-check.mjs` | "deploy gate (database-agnostic)" | 0 |
| `release_preflight.sh` | release preflight | 0 |

Two of these are additionally unconfigured in this repo, so even the gate's own
contract has nothing to check:

- `bundle-size-check.mjs` — `SKIP: no .guardrails/bundle-size.json`
- `schema-health-check.mjs` — `No database configured — SKIPPED`

Both exit 2 on skip rather than 0, which is honest. The defect is that nothing runs
them and nothing opts this project in, so the exit code never reaches a job.

`spec-state-validate-negative-control.sh` was run during this audit and passes
correctly: "every case rejected for the designed reason".

## What Changes

- Invoke each declared gate from a workflow step, so its exit code can fail a job.
- Opt this repo into the two unconfigured gates, or record in writing that the repo
  does not own a bundle budget or a schema contract and retire the script.
- Keep the exit-2-on-skip contract. Do not convert a skip into a pass.
- Add a negative control proving each newly wired gate fails when its subject is
  broken, not merely that the step runs.

## Capabilities

### Modified Capabilities

- `ci-quality-gates` defines which checks block a build on this repository.

## Impact

Workflow files, two guardrail config files, and gate wiring. No runtime behaviour.

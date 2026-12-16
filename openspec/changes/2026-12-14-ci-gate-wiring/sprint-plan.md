# Sprint plan — wire the declared gates into CI

One bounded slice: make the four self-declared gates that no workflow invokes
able to fail a job, and settle the two this repo leaves unconfigured.

## Roles

- Writer: workflow steps and the two `.guardrails/` config files only.
- Independent auditor: breaks each gate's subject in a scratch tree and confirms
  the job fails; confirms a skip still exits non-zero and is not read as a pass.
- Lead: reconciles the audit and confirms same-commit CI before the change is
  archived.

## S1 — wire the gates

- Invoke `spec-state-validate-negative-control.sh` and `release_preflight.sh`
  from a workflow step (tasks 1.1, 1.2).
- Invoke `bundle-size-check.mjs` and `schema-health-check.mjs`, or retire each
  in writing (task 1.3).

## S2 — configure or retire

- Decide the bundle budget (`.guardrails/bundle-size.json`) and the schema
  contract (`.guardrails/schema-contract.json`), or record the retirement
  decision (tasks 2.1–2.3).

## S3 — prove enforcement

- For every wired gate, break the subject and confirm the job fails; confirm a
  skip stays non-zero (tasks 3.1, 3.2).
- `openspec validate 2026-12-14-ci-gate-wiring --strict` passes with zero deltas
  (task 3.3).

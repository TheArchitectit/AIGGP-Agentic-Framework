# Tasks

## 1. Wire the declared gates

- [ ] 1.1 Add a workflow step invoking `spec-state-validate-negative-control.sh`; confirm a broken subject fails the job.
- [ ] 1.2 Add a step invoking `release_preflight.sh` on the release path.
- [ ] 1.3 Invoke `bundle-size-check.mjs` and `schema-health-check.mjs`, or retire each script in writing.

## 2. Configure or retire

- [ ] 2.1 Decide the bundle budget: add `.guardrails/bundle-size.json` with a real `dist_dir` and `max_kb`, or retire the gate.
- [ ] 2.2 Decide the schema contract: add `.guardrails/schema-contract.json`, or retire the gate.
- [ ] 2.3 Record each decision so the next audit does not re-flag it.

## 3. Prove enforcement

- [ ] 3.1 For every newly wired gate, break the subject in a scratch tree and confirm the job fails.
- [ ] 3.2 Confirm a skip still exits non-zero and is not read as a pass.
- [ ] 3.3 `openspec validate 2026-12-14-ci-gate-wiring --strict` passes with zero deltas.

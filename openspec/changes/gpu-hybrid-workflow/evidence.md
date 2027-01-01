# Evidence — GPU hybrid workflow contract

## Focused command

- Command: `python3 -m pytest -q tests/test_gpu_hybrid_workflow.py`
- `python3 -m pytest -q tests/test_gpu_hybrid_workflow.py` — 3 passed at
  candidate `c578f7dc8d0ba126cf3a5fba40271f833f2a5f33`. These tests do not bind
  or close the collaborative-slices proof backlog described below.
- These tests check package id consistency, the provisional WIRED/NOT_RUN
  assessment, and contract boundaries in the delta. They are not GPU execution
  tests and do not prove that gates and a live device loop were concurrent.
- `openspec validate gpu-hybrid-workflow --type change --strict` reports the
  change valid at the follow-up candidate.

## Binding evidence

The gap-acceptance claim records `verifier_role: rustilio-auditor`,
`sealed_by: separate independent audit session`, and
`independence_scope: process-label`. In that separate audit session, the
reviewer re-resolved 33 DOC-DELIVERABLE bindings, verifying paths, SHA-256
digests and requirement ids, then sealed the manifest. The five GPU-workflow
entries bind `docs/gpu-hybrid-workflow.md`; the second-host entry is a document
binding only. The claim certifies bindings, not behavior execution.

## NOT_RUN boundary

`gpu-hybrid-second-host-05` remains NOT_RUN. No consumer has re-run a
final gates-clean revision on two GPU hosts at the exact landed SHA under this
proposed workflow. Owner: `@solo-author`; review by 2027-01-08. No device run,
CI concurrency run, model qualification or second-host confirmation is claimed
for this framework change.

## Gate finding at candidate 88de32cd

Measured command: `python3 scripts/openspec_proof_gate.py --check` exited 1
with 10 failures: nine inherited `collaborative-slices/*` requirements and one
`gpu-hybrid-workflow/gpu-hybrid-second-host-05` whose procedure binding was
absent at that candidate. The inherited rows remain owned by the AIGGP
collaborative-slices workstream; the GPU row is owned by `@solo-author`, review
by 2027-01-08. This is a measured FAIL, not NOT_RUN. After adding the fifth
DOC-DELIVERABLE binding, the claim was re-sealed and re-derives at 33/33. At the
follow-up candidate, the remaining general proof-gate failures are the nine
inherited collaborative-slices requirements. They remain red and owned; this
change does not waive or resolve them. Read-only mapping of the nine inherited
failures found eight implementation gaps (`collab-board-01`, `collab-discard-01`,
`collab-done-01`, `collab-gates-01`, `collab-push-01`, `collab-register-01`,
`collab-recut-01`, `collab-sessions-02`) and one test-coverage gap
(`collab-queue-01`). `collab-sessions-02` also needs the missing two-worker
scenario test. Owner:
AIGGP collaborative-slices workstream. These requirements are owned by the
`merge-discipline-for-agent-work` and `scoped-writer-queue` change packages;
this GPU workflow change does not add proof markers or claim to resolve them.
The gap scan reports 33 implemented, 0 recorded-absent, 0 failing. Neither
result proves second-host GPU behavior.

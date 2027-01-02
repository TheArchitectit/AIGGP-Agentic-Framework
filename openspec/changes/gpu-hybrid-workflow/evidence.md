# Evidence — GPU hybrid workflow contract

## Focused command

- Command: `python3 -m pytest -q tests/test_gpu_hybrid_workflow.py`
- The structural contract suite passed 3 tests at candidate `88de32cd` and
  again at the follow-up candidate named by this file's commit.
- These tests check package id consistency, the provisional WIRED/NOT_RUN
  assessment, and contract boundaries in the delta. They are not GPU execution
  tests and do not prove that gates and a live device loop were concurrent.
- `openspec validate gpu-hybrid-workflow --type change --strict` reports the
  change valid at the follow-up candidate.

## Binding evidence

At merged candidate `ea1a296b`, the gap-acceptance claim records
`verifier_role: rustilio-auditor`, `sealed_by: separate independent audit
session (rustilio-auditor)`, and `independence_scope: process-label`. The
independent audit re-resolved 35 DOC-DELIVERABLE bindings (paths, SHA-256
digests and requirement ids) and sealed the merged manifest. The five
GPU-workflow entries bind `docs/gpu-hybrid-workflow.md`; the second-host entry
is a document binding only. The claim certifies bindings, not behavior execution.

## NOT_RUN boundary

`gpu-hybrid-second-host-05` remains NOT_RUN. No consumer has re-run a
final gates-clean revision on two GPU hosts at the exact landed SHA under this
proposed workflow. Owner: `@solo-author`; review by 2027-01-08. No device run,
CI concurrency run, model qualification or second-host confirmation is claimed
for this framework change.

## Gate findings and merged binding status

At historical candidate `88de32cd`, `python3 scripts/openspec_proof_gate.py
--check` exited 1 with ten failures: nine `collaborative-slices/*` requirements
and the then-unbound `gpu-hybrid-second-host-05`. At merged candidate
`ea1a296b`, the same gate reports eight inherited `collaborative-slices/*`
failures: board, discard, done, gates, push, recut, register and sessions-02.
They remain red and owned by the collaborative-slices workstream; this change
does not waive or resolve them.

The merged manifest has 35 DOC-DELIVERABLE bindings. An independent audit
re-resolved every path, SHA-256 digest and requirement-id citation with zero
binding problems; the gap scan reports 35 implemented, 0 recorded-absent,
0 failing. The binding claim does not prove behavior. In particular,
`gpu-hybrid-second-host-05` remains NOT_RUN with owner `@solo-author` and review
by 2027-01-08; no two-host GPU run is claimed.

# Sprint plan — every gate is a script

**Scope:** promote the 28 inline gate instances to `scripts/lane/*.sh` under
the gate-script-01 contract — the bodies byte-for-byte, the verdicts wrapped
so an inner `exit` still reaches the uniform report, the workflow-level
interpolations moved to `env:`. The setup steps stay inline (provisioning,
not gates).

## Sequence

### S1 — intake/baseline

- The census classification (2026-12-10): 41 inline steps, 24 named gate
  steps, 23 slugs (the divergent shared steps keep per-workflow variants).
- The promotion map and the fixture-coupling finding (the reporter's exit
  code must never replace the gate's verdict) are recorded in the proposal.

### S2 — implementation or evidence collection

- The extraction (`scripts/lane/`), the workflow rewrites, the syntax + YAML
  validation, and the local runs of the runnable scripts (test-floors,
  openspec-validate, python/node root-anchor, gaming-rejected, bench-golden,
  bench-noop green; corruption-review-inputs, scanner-fixture-suite,
  runner-nonvacuity exercised — the fixture suite green after the
  graceful-degradation fix).
- The CI-only gates (namespace/runner context) are verified in the lane.

### S3 — independent audit

- The auditor re-runs the fixture suite + the extracted scripts' syntax +
  the workflow YAML validation, and compares the extracted bodies against
  the pre-promotion run blocks (byte-for-byte modulo the dedent + the
  interpolation replacement).

### S4 — acceptance

- The lead records the accepted scope: every gate is a scripts/ entry
  reporting through gate_report, the workflows call the scripts, and the
  enforcement never depends on the reporter.

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`gate-script-01`](../archive/2026-12-10-every-gate-is-a-script/specs/gate-execution-contract/spec.md) every gate is a script | the inline gate becomes a script · the enforcement never depends on the reporter |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Mark an unexecuted check with
its reason (the CI-only gates carry theirs).

# Sprint plan — monitor template parity

## Sequence

### S1 — intake/baseline

Writer reproduces both missing-mirror failures and the unpinned action finding; identify the source revision and action tag commits.

### S2 — implementation

Writer adds the mirror, isolates report input, pins executable dependencies, and runs the exact inventory and behavioral controls in [tasks](tasks.md).

### S3 — independent qualification

A different audit session inspects the pins and bootstrap, independently reruns the controls, and checks hostile filenames, policy failures and empty evidence. Stop on a bypass or unverified input. Live forge execution is outside the hermetic scope.

### S4 — integration/closeout

Lead reconciles the audit, regenerates repository-owned indexes and proof bindings with concurrent changes, validates the integrated diff, and decides archive readiness.

## Bounded roles and acceptance

The writer cannot accept its own changes. The auditor reports observed outcomes and blockers; the lead owns acceptance and release decisions. Require all eleven mirrors, no mutable action refs and matching shell verdicts.

## Sources

[Proposal](proposal.md) · [Design](design.md) · [Requirements](specs/monitor-template-parity/spec.md) · [Sprint dispatch](../../SPRINTS.md)

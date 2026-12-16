## ADDED Requirements

### Requirement: Declared gates are invoked by CI

A script that declares itself a gate SHALL be invoked by at least one workflow step,
so its exit code can fail a job.

#### Scenario: An uninvoked gate is a wiring defect

- **WHEN** a script declares itself a gate and no workflow references it
- **THEN** it is recorded as a wiring defect rather than counted as protection

#### Scenario: Skip is not a pass

- **WHEN** a wired gate has nothing to check and exits non-zero
- **THEN** the step reports the skip explicitly and does not present it as success

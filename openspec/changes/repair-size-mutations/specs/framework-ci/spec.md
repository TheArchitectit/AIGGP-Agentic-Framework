## ADDED Requirements

### Requirement: Size-scope mutations exercise the active candidate list
<!-- id: fw-ci-size-mutations-01 -->
The size-scope battery SHALL remove only `scripts` for S3 and only `web` for S4 from the default walk candidates. Each edit SHALL apply exactly once and be caught by the size tests. An unapplied edit SHALL fail the battery without counting as a kill.

#### Scenario: Directory mutations reach the size tests
- **WHEN** the battery applies S3 and S4 separately
- **THEN** the shell-directory test catches S3 and the web-and-infra test catches S4
- **AND** the unused-extension control N1 survives

#### Scenario: A declaration moves without its mutation
- **WHEN** either directory anchor no longer matches its target
- **THEN** the battery reports a stale anchor and exits unsuccessfully

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fw-ci-size-mutations-01` | **WIRED** | `tests/mutation_battery_size_scope.py` | `tests/test_mutation_harness.py`, `tests/test_regression_sizes.py` |

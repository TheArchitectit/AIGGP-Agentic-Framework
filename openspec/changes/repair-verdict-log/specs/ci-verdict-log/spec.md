## ADDED Requirements

### Requirement: Scope verdict reporting to the assigned runner
<!-- id: fw-ci-report-01 -->
CI SHALL create a unique verdict log at step runtime and evaluate the accumulated reports after all producers, including on failure.

#### Scenario: Persistent worker
- **WHEN** two jobs reuse a runner directory
- **THEN** each job receives a different private log before the first gate

#### Scenario: Late failure
- **WHEN** a late gate emits an unowned skip or the report is missing or empty
- **THEN** the verdict step fails rather than silently accepting the job

#### Scenario: Malformed or multiword report
- **WHEN** a job emits a malformed record, even after an otherwise valid one, or a multiword gate name reports an unowned skip
- **THEN** the job fails rather than misclassifying the log as containing no skips
- **AND** the existing standalone fleet TSV interface remains available

#### Scenario: Reviewed negative examples
- **WHEN** the evidence gate checks the archived detector example and scope test payloads
- **THEN** only the five reviewed source lines qualify for their repository-bound exemptions; changed bytes and new markers remain findings

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fw-ci-report-01` | **WIRED** | `.github/workflows/ci.yml`, `scripts/not_run_monitor.py` | `tests/test_ci_verdict_log.py`, `tests/test_self_gate_ordering.py`, `tests/test_open_item_gates.py` |

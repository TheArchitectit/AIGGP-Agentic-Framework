## ADDED Requirements

### Requirement: Monitor template parity across forges
<!-- id: gate-monitor-parity-01 -->
GitHub and GitLab templates SHALL run the same NOT_RUN monitor CLI against a fleet report, pin executable dependencies, preserve CLI failures and treat report and policy values as data.

#### Scenario: Consumers obtain the monitor and report
- **WHEN** a caller supplies the gate-fleet artifact
- **THEN** GitHub uses immutable action and framework revisions and GitLab uses a digest-pinned image with shared bootstrap verification of `scripts/not_run_monitor.py`
- **AND** both jobs default to `gate-fleet.tsv` with optional owner and expiry checks disabled

#### Scenario: Report selection is bounded
- **WHEN** a report name contains spaces or shell syntax
- **THEN** it is passed as one literal path and no part is executed
- **AND** a path resolving outside the designated report directory fails

#### Scenario: Monitor verdicts are preserved
- **WHEN** a report is missing, contains an anonymous skip, omits a required owner or expiry, or contains no skip rows
- **THEN** the corresponding job exits nonzero, including exit 3 for zero evaluated skips
- **AND** a report satisfying the enabled checks returns success

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `gate-monitor-parity-01` | **WIRED** | `templates/github-workflows/not-run-monitor.yml`, `templates/gitlab-ci/not-run-monitor.gitlab-ci.yml` | `tests/test_gitlab_template_bootstrap.py`, `tests/test_template_supply_chain.py` |

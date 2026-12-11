# Runner health monitoring

Status: CLOSED (4 of 4 requirements terminal 2026-12-05; ledger rows opened `383eb4dc`, landed per row in openspec/state-ledger.jsonl).

## Purpose

Detect runner health failures — dead quadlets, stalled queues — through the hub's monitoring of runner heartbeats and job state.

## Requirements

The hub polls the GitHub API for four independent check classes per watched repo — runner online status, queue-drain age, check-run conclusions on watched branches, and scheduled drift-scan recency — and raises an alert when any check fails.




### Requirement: Runner online detection
<!-- id: mon-online-01 -->
The hub SHALL evaluate each registered runner's online state from the
GitHub API runner status AND heartbeat freshness; a runner whose API status
is not `online`, or whose heartbeat is older than two heartbeat intervals,
SHALL raise an alert.

#### Scenario: dead quadlet
- **WHEN** a runner container stops and two heartbeat intervals pass
- **THEN** the hub raises an alert naming the runner and its repo

### Requirement: Queue-drain detection
<!-- id: mon-queue-01 -->
The hub SHALL alert when any workflow run queued for a registered runner
label remains queued beyond a threshold (default 30 minutes, per-repo
override), so a runner that stops draining — the `example-runner` failure
class of 2026-09-12 — is caught in minutes, not days.

#### Scenario: stalled queue
- **WHEN** a run targeting a registered label is queued for 30 minutes
- **THEN** the hub raises an alert naming the repo, run, label, and age

### Requirement: Gate-result tracking
<!-- id: mon-gates-01 -->
The hub SHALL track the latest check-run conclusion per watched branch
(default branch at minimum) for every registered repo and SHALL alert on
`failure` or `timed_out`, naming the repo, gate, and commit SHA.

#### Scenario: red gate on main
- **WHEN** a gate check run concludes `failure` on a watched branch
- **THEN** an alert names the repo, the gate, and the failing commit

### Requirement: Drift-scan recency
<!-- id: mon-drift-01 -->
For every registered repo with a scheduled drift scan, the hub SHALL alert
when no scan has completed within one scheduled period plus a grace window,
or when the latest completed scan failed.

#### Scenario: overdue drift scan
- **WHEN** a repo's drift scan is overdue by more than one period plus grace
- **THEN** the hub raises an alert naming the repo and the last run time

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `mon-online-01` (Runner online detection) | **EXERCISED** | `hub/monitor.py`, `tests/fixtures/runner_spoke.py` | `tests/test_fw_guards.py`, `tests/test_gitlab_forge_deployment.py`, `tests/test_gitlab_forge_support.py`, `tests/test_hub_alerts.py` |
| `mon-queue-01` (Queue-drain detection) | **EXERCISED** | `hub/monitor.py`, `hub/monitor_policies.py` | `tests/test_fw_guards.py`, `tests/test_gitlab_forge_deployment.py`, `tests/test_hub_alerts.py`, `tests/test_hub_auth_integration.py` |
| `mon-gates-01` (Gate-result tracking) | **EXERCISED** | `hub/monitor.py` | `tests/test_fw_guards.py`, `tests/test_gitlab_forge_deployment.py`, `tests/test_hub_alerts.py`, `tests/test_hub_auth_integration.py` |
| `mon-drift-01` (Drift-scan recency) | **EXERCISED** | `hub/monitor.py`, `hub/monitor_policies.py` | `tests/test_fw_guards.py`, `tests/test_gitlab_forge_deployment.py`, `tests/test_hub_alerts.py`, `tests/test_hub_auth_integration.py` |

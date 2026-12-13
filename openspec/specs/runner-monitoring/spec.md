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

### Requirement: Host capacity is seen and budgeted
<!-- id: mon-capacity-01 -->
The hub SHALL accept a bounded host-capacity sample on the runner heartbeat
(cores, 1-minute and 15-minute load, CPU pressure, memory, and runner counts),
SHALL refuse a malformed sample without discarding the last valid one, and
SHALL return a per-host runner budget on the heartbeat response. The budget
SHALL NOT be lower than the runners currently doing work, and a host that has
reported no sample SHALL NOT be budgeted.

#### Scenario: saturated host

- **WHEN** a heartbeat reports load or CPU pressure at saturation
- **THEN** the hub records the host as saturated and returns a budget that
  keeps only the runners doing work

#### Scenario: malformed sample

- **WHEN** a heartbeat carries a host-capacity sample outside its bounds
- **THEN** the hub refuses it and keeps the last valid sample

#### Scenario: host that cannot describe itself

- **WHEN** a heartbeat omits the sample
- **THEN** the hub returns no budget and does not treat the host as idle

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `mon-online-01` (Runner online detection) | **EXERCISED** | `hub/monitor.py`, `tests/fixtures/runner_spoke.py` | `tests/test_monitor_online_qualification.py` |
| `mon-queue-01` (Queue-drain detection) | **EXERCISED** | `hub/monitor.py`, `hub/monitor_policies.py` | `tests/test_monitor_queue_qualification.py` |
| `mon-gates-01` (Gate-result tracking) | **EXERCISED** | `hub/monitor.py` | `tests/test_monitor_gates_qualification.py` |
| `mon-drift-01` (Drift-scan recency) | **EXERCISED** | `hub/monitor.py`, `hub/monitor_policies.py` | `tests/test_monitor_drift_qualification.py` |
| `mon-capacity-01` (Host capacity is seen and budgeted) | **EXERCISED** | `hub/capacity.py`, `hub/server.py`, `hub/registry.py`, `hub/monitor.py`, `scripts/runner-heartbeat.sh` | `tests/test_hub_capacity.py`, `tests/test_hub_monitor_capacity.py`, `tests/test_hub_capacity_heartbeat.py` |

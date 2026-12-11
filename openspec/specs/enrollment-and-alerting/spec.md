# Enrollment, heartbeat, and alerting

Status: CLOSED (3 of 3 requirements terminal 2026-12-05; ledger rows opened `383eb4dc`, landed per row in openspec/state-ledger.jsonl).

## Purpose

Specify how runners enroll with and report to the monitoring hub over the local network, including talk-home enrollment, revocation, and alert routing.

## Requirements

Spokes enroll with one-time tokens, authenticate heartbeats with per-runner revocable tokens, and the hub raises deduplicated GitHub issue alerts keyed by (repo, check-class, runner) with an append-only JSONL audit trail.




### Requirement: Talk-home enrollment over the local network
<!-- id: mon-enroll-01 -->
A new runner SHALL enroll by a single operator command on its host
(`scripts/runner-enroll.sh <hub-url> <enrollment-token>`), where the hub
URL is a local-network address. The hub SHALL verify a one-time enrollment
token, record the runner identity, and issue a per-runner heartbeat token; the
script SHALL install a systemd user timer for heartbeats. The hub SHALL reject
enrollment or heartbeat posts bearing unknown or revoked tokens.

#### Scenario: first enrollment
- **WHEN** the operator runs runner-enroll.sh with a valid token against
  the hub's local-network URL
- **THEN** the runner appears in runners.json and heartbeats begin within
  one interval
- **AND** the recorded runner identity is its name, repo, labels, and host alias
- **AND** the hub URL is a local-network address (loopback or LAN), and the
  timer posts heartbeats to the same local address

#### Scenario: revoked runner
- **WHEN** a runner's heartbeat token is revoked
- **THEN** its subsequent heartbeat posts are rejected and it is marked
  unenrolled

### Requirement: Deduplicated failure alerts, outbound-only
<!-- id: mon-alert-01 -->
The hub SHALL raise alerts as GitHub issues (default channel) on the
affected repo — outbound-only API writes initiated by the hub, requiring
no inbound path — deduplicated by (repo, check-class, runner): one open
issue per key, with recurrence posted as a comment, and every alert
appended to an append-only JSONL alert log on the hub volume.

#### Scenario: repeated stall
- **WHEN** the same runner stalls again while its alert issue is open
- **THEN** the hub comments on the open issue instead of filing a new one

### Requirement: monitor-hub machine duties stay off-repo
<!-- id: mon-monitor-hub-01 -->
Everything requiring the monitor-hub machine itself SHALL be documented as a
runbook (docs/runner-monitor-monitor-hub.md) and SHALL NOT be represented by
any committed credential, token, or host detail.

#### Scenario: fresh monitor-hub rebuild
- **WHEN** the hub is redeployed from a bare monitor-hub machine
- **THEN** the runbook alone is sufficient and no step requires reading a
  secret from this repository or opening an inbound firewall rule
- **AND** the duties the runbook covers are creating the hub volume, minting
  the GitHub API token and enrollment tokens into chmod-600 env drop-ins,
  binding the hub listen address to loopback or LAN only (with no inbound
  firewall opening into the owner's environment), enabling linger, starting
  the quadlet

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `mon-enroll-01` (Talk-home enrollment over the local network) | **EXERCISED** | `hub/registry.py`, `hub/tokens.py` | `fleet-manager/tests/test_channel_qualification_v1.py`, `fleet-manager/tests/test_channel_v1.py`, `fleet-manager/tests/test_extraction_phase_controls_v1.py`, `fleet-manager/tests/test_operations_qualification_v1.py` |
| `mon-alert-01` (Deduplicated failure alerts, outbound-only) | **EXERCISED** | `hub/alerts.py`, `scripts/hub_alert.py` | `tests/test_auth_selection_readback.py`, `tests/test_hub_alert.py`, `tests/test_hub_alerts.py`, `tests/test_hub_auth_integration.py` |
| `mon-monitor-hub-01` (monitor-hub machine duties stay off-repo) | **EXERCISED** | `hub/main.py` | `actions/stitcher-codereview/test/fixture-a-traceability.test.ts`, `fleet-manager/tests/test_adapters_qualification_v1.py`, `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_channel_boundary_qualification_v1.py` |

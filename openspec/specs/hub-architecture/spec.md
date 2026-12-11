# Hub-and-spoke monitor architecture

Status: OPEN (DG-02 2026-12-05: the unproven `EXERCISED` claims are demoted to `WIRED` pending sealed proof; the absent conjuncts are named in openspec/state-unproven.jsonl and the sealed dispositions)

## Purpose

Describe the hub-and-spoke monitoring architecture: a single well-known hub endpoint, dual evidence channels from runners, and the trust boundaries between them.

## Requirements

The runner monitor is ONE hub service bound to loopback by default; the fleet registry is instance state on the hub volume and never committed; each spoke runs a local watchdog that detects hub death without depending on the hub or on GitHub-hosted runners.

### Requirement: Single hub on monitor-hub
<!-- id: mon-hub-01 -->
The monitor SHALL run as ONE hub service on the monitor-hub machine, deployed as a
container under the repo's self-hosted runner standard (Podman quadlet,
persistent volume, env-drop-in secrets); every DevGate runner SHALL report
to that hub and no runner SHALL require a peer connection to any other
runner.

#### Scenario: hub is the only well-known endpoint
- **WHEN** a new runner is deployed from templates/runner/
- **THEN** the only monitoring endpoint it is configured with is the monitor-hub
  hub URL

### Requirement: Dual evidence channels
<!-- id: mon-channels-01 -->
The hub SHALL combine hub-side GitHub API polling with spoke-posted
heartbeats, and SHALL treat them as independent: polling alone SHALL be
sufficient to detect an offline runner or a stalled queue, and heartbeats
alone SHALL be sufficient to mark a spoke stale.

#### Scenario: unenrolled runner still watched
- **WHEN** a registered repo's runner has never sent a heartbeat
- **THEN** the hub still evaluates its API-side checks (online, queue,
  gates, drift) and alerts on them

### Requirement: Registry is instance state, never committed
<!-- id: mon-registry-01 -->
The runner registry (runners.json) SHALL live on the hub's persistent
volume on monitor-hub; this repository SHALL contain only the registry schema and
an example with placeholder values, and no committed file SHALL contain
host IPs, hostnames with credentials, tokens, or live runner instance data.

#### Scenario: public-repo hygiene
- **WHEN** the repo is scanned for secrets/host detail
- **THEN** no runner-monitor file contains tokens, IPs, or real hostnames

### Requirement: Hub death is detected by a spoke
<!-- id: mon-deadman-01 -->
The hub SHALL NOT be relied upon to report its own death. Each enrolled spoke
SHALL install a local watchdog that polls the hub's `/health` and fails its own
systemd unit when the hub is unreachable or its poll loop has gone stale. The
watchdog SHALL distinguish polling-disabled (`polling_enabled: false`, where
`last_poll_at` is null by design) from a wedged poll loop, and SHALL exit
non-zero rather than pass when it cannot perform the check at all.

#### Scenario: hub container dies
- **WHEN** the hub stops responding to `/health` and a spoke's watchdog runs
- **THEN** that spoke's watchdog unit enters the failed state without
  requiring a GitHub-hosted runner or an issue-writing token on the spoke
- **AND** the check SHALL not run on GitHub-hosted runners

#### Scenario: hub alive but polling disabled
- **WHEN** the hub serves `/health` with `polling_enabled: false`
- **THEN** the watchdog warns that nothing is monitored and exits 0, rather
  than reporting the hub as dead

### Requirement: Local-only network posture
<!-- id: mon-local-01 -->
The system SHALL require no inbound network opening into the owner's
environment: spoke-to-hub enrollment and heartbeat traffic SHALL travel
only over the local network (same host or LAN), the hub SHALL bind to
loopback or LAN addresses only and SHALL expose no internet-facing
listener, and every external interaction — GitHub API polling, alert-issue
filing, and hub status publication — SHALL be an outbound connection
initiated by the hub.

#### Scenario: no inbound firewall rules
- **WHEN** the hub and spokes are deployed per the monitor-hub runbook
- **THEN** no inbound firewall rule into the owner's environment is
  required and no component listens on a public interface

### Requirement: Hub listener address validation
<!-- id: mon-local-02 -->

The hub SHALL validate each effective listener address before opening a socket. It SHALL accept loopback addresses and addresses within explicitly configured local network ranges. It SHALL reject wildcard, public, invalid, unresolved, and out-of-range addresses, including IPv4 and IPv6 forms. Names SHALL resolve entirely to permitted addresses before use. Failure SHALL stop startup with a non-zero result and a diagnostic.

#### Scenario: wildcard listener rejected
- **WHEN** the configured listener is a wildcard address
- **THEN** the hub fails before opening a listener and reports the rejected address

#### Scenario: configured local address accepted
- **WHEN** the listener is within an explicitly configured local network range
- **THEN** the hub may bind that address

#### Scenario: name resolves outside allowed ranges
- **WHEN** a listener name resolves to any address outside the permitted ranges or cannot be resolved
- **THEN** the hub fails before opening a listener

### Requirement: Monitor backups describe a complete state generation
<!-- id: mon-recovery-01 -->
The monitor SHALL manifest the configured runner registry, service map, and
append-only alert records as one consistent generation. It SHALL record each
member's normalized path, byte count, applicable schema version, and SHA-256, plus
an archive digest. A detached manifest digest SHALL cover canonical manifest
content with the digest field omitted.

#### Scenario: A complete state generation is backed up
- **WHEN** the monitor is quiesced and every required state file matches its declared schema
- **THEN** the backup includes the complete generation and a digest-verifiable manifest

#### Scenario: Backup inputs are missing or unsafe
- **WHEN** a required state file is missing, a path escapes the configured data directory, a path is duplicated, or a digest cannot be verified
- **THEN** backup creation fails without reporting a valid backup

### Requirement: Monitor backups exclude deployment secrets
<!-- id: mon-recovery-02 -->
Backup files SHALL remain private instance artifacts and SHALL NOT contain
environment secrets or plaintext bearer tokens. Public examples and receipts SHALL
NOT expose live deployment identifiers or private instance values.

#### Scenario: A backup is prepared for private storage
- **WHEN** monitor state is packaged for backup
- **THEN** credentials and environment secrets are excluded and the artifact is not added to the repository

### Requirement: Recovery validates state before replacement
<!-- id: mon-recovery-03 -->
The monitor SHALL verify the complete manifest, file digests, and applicable
schemas in staging before replacing live state. A failed restore SHALL leave the
prior live state unchanged.

#### Scenario: A verified backup restores
- **WHEN** every staged file passes manifest, digest, and schema validation
- **THEN** the complete staged generation replaces the live state as one restore operation

#### Scenario: Invalid backup cannot partially replace state
- **WHEN** any archive file is missing, malformed, unsupported, unsafe, or has a mismatched digest
- **THEN** restore fails, the original live state remains byte-for-byte unchanged, and no convergence receipt is issued

### Requirement: Unreconciled runners remain unknown after restore
<!-- id: mon-recovery-04 -->
Restored runner records SHALL remain unknown until authenticated heartbeat
reconciliation succeeds. Records with missing or rejected credentials SHALL
require explicit re-enrollment and SHALL NOT be reported healthy by default.

#### Scenario: A restored runner cannot authenticate
- **WHEN** a restored runner has no usable credential or its heartbeat is rejected
- **THEN** the monitor marks that runner unknown and requires explicit re-enrollment before it can count as reconciled

### Requirement: Recovery preserves one writer and proves convergence
<!-- id: mon-recovery-05 -->
The monitor SHALL hold an exclusive state-directory lock before loading or writing
state. Restore SHALL fence the prior writer and advance a durable writer generation.
Receipts SHALL record the manifest and file digests, schema version, writer
generation, and non-identifying record counts. Convergence SHALL be reported
separately from integrity-verified state restore.
This requirement preserves one writer and SHALL NOT imply high availability or
automatic failover.

#### Scenario: A second writer cannot claim the state directory
- **WHEN** another monitor process holds the exclusive state-directory lock
- **THEN** the new process exits before loading or mutating the registry, services, or alert history

#### Scenario: Recovery cannot fence the prior writer
- **WHEN** restore cannot acquire exclusive ownership or cannot advance the durable writer generation
- **THEN** restore aborts without replacing live state or issuing a restored or convergence receipt

#### Scenario: Restored state has not converged
- **WHEN** any non-deferred enrolled runner remains stale, unknown, or pending re-enrollment, or alert deduplication is unresolved
- **THEN** no convergence receipt is issued and the missing state is not reported healthy

#### Scenario: State integrity succeeds before runner convergence
- **WHEN** restored files pass integrity checks but a non-deferred enrolled runner has not reconciled
- **THEN** the monitor may issue a state-restored receipt but SHALL NOT issue a convergence receipt

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `mon-hub-01` (Single hub on monitor-hub) | **EXERCISED** | `hub/config.py`, `hub/main.py`, `hub/request_limits.py` | `actions/stitcher-codereview/test/fixture-a-traceability.test.ts`, `actions/stitcher-codereview/test/fixture-c-reverse-drift.test.ts`, `actions/stitcher-codereview/test/fixture-d-sarif.test.ts`, `actions/stitcher-codereview/test/fixture-e-parity.test.ts` |
| `mon-channels-01` (Dual evidence channels) | **EXERCISED** | `hub/github_client.py`, `hub/monitor.py` | `tests/test_fw_guards.py`, `tests/test_gitlab_forge_deployment.py`, `tests/test_hub_alerts.py`, `tests/test_hub_auth_integration.py` |
| `mon-registry-01` (Registry is instance state, never committed) | **EXERCISED** | `hub/registry.py` | `fleet-manager/tests/test_extraction_phase_controls_v1.py`, `tests/test_coh_ctx_ev_qualification.py`, `tests/test_coh_rt_qualification.py`, `tests/test_coherence_image_identity.py` |
| `mon-deadman-01` (Hub death is detected by a spoke) | **EXERCISED** | `hub/server.py`, `scripts/hub-watchdog.sh`, `scripts/lib/runner-units.sh` | `actions/stitcher-codereview/test/fixture-h-verdict.test.ts`, `tests/test_check_boundary.py`, `tests/test_consumer_policy_qualification.py`, `tests/test_dg02_batch_attributes.py` |
| `mon-local-01` (Local-only network posture) | **EXERCISED** | `hub/bind_policy.py`, `hub/config.py`, `hub/server.py` | `actions/stitcher-codereview/test/fixture-a-traceability.test.ts`, `actions/stitcher-codereview/test/fixture-c-reverse-drift.test.ts`, `actions/stitcher-codereview/test/fixture-d-sarif.test.ts`, `actions/stitcher-codereview/test/fixture-e-parity.test.ts` |
| `mon-local-02` (Hub listener address validation) | **EXERCISED** | `hub/monitor_recovery.py` | `fleet-manager/tests/test_contracts_v1.py`, `hub/coherence/attest_detached.py`, `tests/test_check_charset.py`, `tests/test_check_corruption.py` |
| `mon-recovery-01` (Monitor backups describe a complete state generation) | **EXERCISED** | `hub/monitor_recovery.py` | `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_channel_v1.py`, `fleet-manager/tests/test_contracts_v1.py`, `fleet-manager/tests/test_model_v1.py` |
| `mon-recovery-02` (Monitor backups exclude deployment secrets) | **EXERCISED** | `hub/monitor_recovery.py` | `tests/test_hub_monitor_recovery.py` |
| `mon-recovery-03` (Recovery validates state before replacement) | **EXERCISED** | `hub/monitor_recovery.py` | `tests/test_coherence_local_wrapper.py`, `tests/test_evidence_integrity.py`, `tests/test_failure_registry_check.py`, `tests/test_fixcommit_verification_qualification.py` |
| `mon-recovery-04` (Unreconciled runners remain unknown after restore) | **EXERCISED** | `hub/monitor_recovery.py` | `tests/test_gitlab_forge_support.py`, `tests/test_hub_coherence_3d_slice.py`, `tests/test_hub_monitor_recovery.py`, `tests/test_mutation_harness.py` |
| `mon-recovery-05` (Recovery preserves one writer and proves convergence) | **EXERCISED** | `hub/monitor_recovery.py` | `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_channel_v1.py`, `fleet-manager/tests/test_lifecycle_v1.py`, `fleet-manager/tests/test_model_v1.py` |

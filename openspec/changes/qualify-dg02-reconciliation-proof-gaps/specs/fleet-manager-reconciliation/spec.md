# fleet-manager-reconciliation Specification

## MODIFIED Requirements

### Requirement: Reconciliation is a deterministic diff, never a state
<!-- id: fleet-003-01 -->
A reconciliation SHALL compare one desired-state revision with one observation
per host and SHALL return a diff.

The reconciliation SHALL have an identity that is a digest of exactly its base
revision, the observations, the convergence limits and the halted state,
recomputed when the value is constructed. Two reconcilers reading the same
revision and the same reports under the same limits and halt state SHALL
produce the same identity and the same document, byte for byte.

#### Scenario: a reconciliation is not an apply

- **WHEN** a reconciliation is returned
- **THEN** it SHALL NOT produce a new desired-state revision
- **AND** its diff is the drifts it found, the changes it would submit, and the
  work it deferred with the reason
- **AND** the changes are the same `Change` values that planning and applying
  accept

#### Scenario: two runs over the same fixtures

- **WHEN** the same fixtures are reconciled twice, in processes with different
  hash seeds
- **THEN** both produce the same reconciliation identity and the same document

#### Scenario: an edited reconciliation

- **WHEN** a reconciliation is constructed whose identity does not match its
  revision, reports, limits or halt state
- **THEN** it is refused as an edited value

#### Scenario: an order that is not a total order

- **WHEN** a reconciliation is constructed with drifts out of `(kind, host,
  pool)` order, or with submitted changes that are not the candidates that
  were not deferred
- **THEN** it is refused

### Requirement: The reconciler never disturbs work it cannot prove finished
<!-- id: fleet-003-03 -->
The reconciler SHALL NOT emit a destructive change against a host whose report
shows a runner, SHALL NOT assign work to a host that has not reported, SHALL
report a runner that no assignment accounts for without touching it, and SHALL
NOT adopt a report from a host that is not in the desired state.

A draining host SHALL have a positive observation before the reconciler emits
the destructive `complete_drain` change. A missing observation is not evidence
that the host is empty and SHALL produce `drain_blocked` with no
`complete_drain` candidate, including when no desired assignment remains. An
explicit observation with zero runners is positive evidence and SHALL proceed
through the ordinary convergence limits and disruption budget.

More than one report for the same host SHALL be refused, because deciding
between them is not this layer's guess.

#### Scenario: a drain with a runner still reported

- **WHEN** a draining host has no assignment but its report lists a runner
- **THEN** the drift is `drain_blocked`, and no `complete_drain` is submitted

#### Scenario: an unmanaged runner

- **WHEN** a host reports a runner the desired state does not account for, with
  or without a job
- **THEN** it is reported as `unmanaged_runner` and no change touches it

#### Scenario: a silent host

- **WHEN** an active host has no observation
- **THEN** it is reported as `host_not_reporting` and receives no assignment

#### Scenario: a silent draining host

- **WHEN** a draining host has no observation, including when it has no desired
  assignment
- **THEN** the drift is `drain_blocked` and no `complete_drain` candidate is
  emitted

#### Scenario: an explicitly empty draining host

- **WHEN** a draining host reports an observation with zero runners and no
  assignment remains
- **THEN** the drift is `drain_completable` and `complete_drain` is considered
  under the ordinary convergence limits

#### Scenario: an unknown host

- **WHEN** a report arrives from a host that is not in the desired state
- **THEN** it is reported as `unknown_host` and is not adopted

#### Scenario: two reports for one host

- **WHEN** two observations carry the same host id
- **THEN** reconciliation is refused naming the conflict

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fleet-003-01` (Reconciliation is a deterministic diff, never a state) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |
| `fleet-003-03` (The reconciler never disturbs work it cannot prove finished) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |

# fleet-manager-reconciliation Specification

Status: CLOSED (4 of 4 requirements terminal 2026-12-04; ledger rows opened `40cf0f37`, landed `c98554e`).

## Purpose

Decide which plan the observed world calls for, bounded by declared convergence limits and proved against fixtures, so one incident cannot become a fleet-wide one.

## Requirements

### Requirement: Reconciliation is a deterministic diff, never a state
<!-- id: fleet-003-01 -->
A reconciliation SHALL compare one desired-state revision with one observation
per host and SHALL return a diff.

Its identity SHALL be a digest of exactly the base revision, the observations,
the convergence limits and the halted state, recomputed at construction. Two
reconcilers over the same revision and reports under the same limits and halt
state SHALL produce the same identity and document, byte for byte.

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

### Requirement: Convergence is bounded and every deferral is named
<!-- id: fleet-003-02 -->
A reconciler SHALL submit at most the declared drains, replacements
and host mutations per batch, respect each pool's disruption budget, and
return an unfitting candidate as a named deferral — never drop it. Zero limits
or a halt SHALL submit nothing, returning drifts and deferrals. The partition
SHALL be exact: each candidate once; submitted and deferred disjoint, in
candidate order; no strangers. A violation SHALL be refused, naming the list.

#### Scenario: more work than the cap

- **WHEN** a pool is three slots below its warm floor and the host-mutation cap
  is two
- **THEN** two assignments are submitted and the third is deferred with a
  reason naming the cap that was reached

#### Scenario: a halted reconciler

- **WHEN** the same shortfall is reconciled with `halted` set
- **THEN** no change is submitted, every candidate is deferred with the halt as
  its reason, and the drifts are unchanged
- **AND** the work it would have done is preserved for controlled recovery

#### Scenario: a pool's disruption budget

- **WHEN** two draining hosts may complete and their shared pool allows one
  parallel disruption
- **THEN** one drain is submitted and the other is deferred naming the pool's
  budget

#### Scenario: every candidate accounted for

- **WHEN** a batch is bounded
- **THEN** each candidate appears exactly once in the batch and exactly once in
  the outcome, as submitted or as deferred
- **AND** no change appears both as submitted and as deferred, and no outcome
  carries a change the batch did not propose

#### Scenario: the same change proposed twice

- **WHEN** a batch proposes the same change more than once
- **THEN** it is refused naming the duplicate, because one batch proposes each
  change once

#### Scenario: outcomes out of candidate order

- **WHEN** a reconciliation is constructed whose submitted changes or
  deferrals are not listed in candidate order
- **THEN** it is refused naming the list that is out of order

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fleet-003-02` (Convergence is bounded and every deferral is named) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |

### Requirement: The reconciler never disturbs work it cannot prove finished
<!-- id: fleet-003-03 -->
The reconciler SHALL NOT emit a destructive change against a host reporting
a runner, assign work to a host that has not reported, touch an unknown
runner, or adopt a report from a host outside the desired state. A
`complete_drain` SHALL require a positive observation: a missing one SHALL
produce `drain_blocked`, no candidate; an explicit empty observation SHALL
proceed under ordinary limits. Two reports for one host SHALL be refused.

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

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fleet-003-01` (Reconciliation is a deterministic diff, never a state) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |
| `fleet-003-03` (The reconciler never disturbs work it cannot prove finished) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |

### Requirement: Deterministic fixtures are the evidence
<!-- id: fleet-003-04 -->
The reconciliation SHALL be exercised by fixtures that are data: a desired-state
document, the reports, the limits and the halt state, with expected drifts,
changes and deferrals written by hand. Each fixture SHALL be compared exactly,
including order, and the same fixture SHALL produce the same document on every
run.

The report form used by fixtures SHALL be closed.

#### Scenario: a fixture whose expectation drifts

- **WHEN** the reconciler's output for a fixture differs from the hand written
  expectation in content or order
- **THEN** the suite fails for that fixture by name

#### Scenario: a malformed report

- **WHEN** a fixture or caller supplies a report with a missing or unknown field
- **THEN** it is refused naming the field, and no reconciliation is produced
- **AND** a missing field SHALL be named, an unknown field SHALL be refused, and
  a value that is not a report SHALL be refused rather than crashed on

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fleet-003-01` (Reconciliation is a deterministic diff, never a state) | **EXERCISED** | `fleet-manager/fleet_manager/__init__.py`, `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |
| `fleet-003-02` (Convergence is bounded and every deferral is named) | **EXERCISED** | `fleet-manager/fleet_manager/__init__.py`, `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |
| `fleet-003-03` (The reconciler never disturbs work it cannot prove finished) | **EXERCISED** | `fleet-manager/fleet_manager/__init__.py`, `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |
| `fleet-003-04` (Deterministic fixtures are the evidence) | **EXERCISED** | `fleet-manager/fleet_manager/__init__.py`, `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |

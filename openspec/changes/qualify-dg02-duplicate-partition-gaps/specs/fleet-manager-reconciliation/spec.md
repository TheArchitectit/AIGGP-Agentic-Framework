# fleet-manager-reconciliation Specification

## MODIFIED Requirements

### Requirement: Convergence is bounded and every deferral is named
<!-- id: fleet-003-02 -->
A reconciler SHALL submit at most the declared number of drains, replacements
and host mutations in one batch, and SHALL respect each affected pool's
disruption budget for destructive changes. A candidate that does not fit SHALL
be returned as a deferral carrying the change and the reason; it SHALL NOT be
dropped.

A limit of zero SHALL submit nothing. A halted reconciler SHALL submit nothing
while still returning the drifts and the deferrals.

The batch's partition of its candidates SHALL be exact. Each candidate is one
change and is proposed once in the batch; the submitted changes and the
deferrals are the two disjoint halves of the batch — every candidate appears
exactly once in the outcome, as submitted or as deferred, never both and never
neither, and neither half carries a change the batch did not propose. The
submitted changes and the deferrals appear in the batch's candidate order. A
value that repeats a candidate, splits one change across both halves, carries
a change that is not a candidate, or lists its deferrals out of candidate order
SHALL be refused naming the list at fault.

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

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fleet-003-02` (Convergence is bounded and every deferral is named) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py`, `fleet-manager/fleet_manager/reconcile_values.py` | `fleet-manager/tests/test_reconcile_v1.py`, `fleet-manager/tests/test_reconcile_partition_v1.py` |

# fleet-manager-reconciliation Specification

## MODIFIED Requirements

### Requirement: Convergence is bounded and every deferral is named
<!-- id: fleet-003-02 -->
A reconciler SHALL submit at most the declared drains, replacements
and host mutations per batch, respect each pool's disruption budget, and
return an unfitting candidate as a named deferral — never drop it.
Zero limits or a halt SHALL submit nothing while returning drifts and
deferrals. The partition SHALL be exact: each candidate proposed once;
submitted and deferred are disjoint halves in candidate order; neither
carries a stranger. A violating value SHALL be refused, naming the list.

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

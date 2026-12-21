# Reconciliation proof qualification Specification

## Purpose

Keep reconciliation qualifications honest: identity inputs are named and
immutable, a missing observation never authorizes a destructive completion,
and every reviewed row carries a sealed, independently accepted bundle before
a lifecycle transition is proposed.

## ADDED Requirements

### Requirement: Identity inputs are explicit and immutable
<!-- id: dg02-recon-proof-01 -->
The reconciliation identity contract SHALL name every input that changes the
identity, including the halted state when it participates in identity
construction. Public result values SHALL not expose caller-owned mutable
collections that can change their accounting after construction.

#### Scenario: halted is an identity input

- **WHEN** two otherwise identical reconciliations differ only in `halted`
- **THEN** their identities SHALL differ and the specification SHALL name that input

#### Scenario: existing identity compatibility is preserved

- **WHEN** an existing reconciliation fixture is evaluated with its recorded
  revision, observations, limits and halt state
- **THEN** its identity and full document SHALL remain byte-for-byte unchanged

#### Scenario: result collections are mutated

- **WHEN** a caller mutates a collection supplied to a public result constructor
- **THEN** the constructed result SHALL retain its original accounting or refuse the input

### Requirement: Missing observation evidence is fail-safe
<!-- id: dg02-recon-proof-02 -->
A reconciliation SHALL apply the published policy when a draining host has no
observation. It SHALL not emit a destructive completion solely because the
host is marked draining unless the policy explicitly accepts that evidence
boundary and a no-mutation negative control proves the refusal path.

#### Scenario: silent draining host

- **WHEN** a draining host has no observation
- **THEN** the result SHALL report `drain_blocked` and emit no
  `complete_drain` candidate, even when it has no desired assignments
- **AND** when the host later supplies an explicit empty observation, the
  ordinary convergence caps SHALL govern whether completion is submitted

### Requirement: Qualification evidence is independently sealed
<!-- id: dg02-recon-proof-03 -->
Each reviewed requirement SHALL have a row-specific sealed finding, a shared
receipt with exact commands and times, the reviewed head, source/test range,
expected digest and validator result before a lifecycle transition is
proposed. Unsupported claims SHALL remain `UNPROVEN`.

#### Scenario: incomplete proof

- **WHEN** a historical bundle or expected digest is absent
- **THEN** the row SHALL remain `UNPROVEN` and the state gate SHALL create no transition


| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `dg02-recon-proof-01` (Identity inputs are explicit and immutable) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py` | `fleet-manager/tests/test_dg02_recon_proof.py`, `tests/test_dg02_recon_proof.py` |
| `dg02-recon-proof-02` (Missing observation evidence is fail-safe) | **EXERCISED** | `fleet-manager/fleet_manager/reconcile.py` | `fleet-manager/tests/test_dg02_recon_proof.py` |
| `dg02-recon-proof-03` (Qualification evidence is independently sealed) | **EXERCISED** | `scripts/spec_index.py`, `scripts/spec_state_gate.py` | `tests/test_dg02_recon_proof.py` |

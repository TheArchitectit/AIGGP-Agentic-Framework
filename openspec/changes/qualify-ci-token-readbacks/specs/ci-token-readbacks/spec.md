## Purpose

Keep automated GitHub credential choices observable and bounded: T1 is the
deliberate installation-scoped App selection, while T2 is the repository-only workflow
token fallback. The workflows do not infer or claim a fixed quota.

## ADDED Requirements

### Requirement: Credential selection reports tier and reason
<!-- id: tier-01 -->

Each owner workflow SHALL report its selected mode, T1/T2 tier, scope, and
whether selection was deliberate or fallback before API work. A T2 selection
SHALL retain repository-only semantics and SHALL NOT claim fleet reach.

#### Scenario: App selection

- **WHEN** the configured App mints a token
- **THEN** the workflow reports `token_mode=app selection=deliberate tier=T1`
  without printing the token

#### Scenario: Workflow fallback

- **WHEN** the App is unset and the workflow token is selected
- **THEN** the workflow reports `selection=fallback tier=T2` and
  repository-only scope without widening identity

### Requirement: Selection failures do not widen identity
<!-- id: tier-02 -->

The owner workflows SHALL reject a configured App that produces no token, reject
an empty repository workflow token, and SHALL NOT substitute a repository token
in an always-run route after a configured App failure. A fleet workflow SHALL
refuse a full-reach success under T2. Unsupported fixed quota claims SHALL not
be presented as runtime evidence.

#### Scenario: Configured App mint failure

- **WHEN** the App variable is configured but its mint output is empty
- **THEN** the resolver and always-run routes fail closed without selecting T2

#### Scenario: Missing repository token

- **WHEN** the App is unset and the workflow token is empty
- **THEN** the resolver refuses an unauthenticated fallback

#### Scenario: T2 fleet refusal

- **WHEN** a fleet report is clean but the selected identity is T2
- **THEN** the workflow refuses to claim full fleet reach and routes the failure

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `tier-01` (Credential selection reports tier and reason) | **EXERCISED** | `.github/workflows/ci.yml`, `.github/workflows/release.yml` | `tests/test_auth_selection_readback.py` |
| `tier-02` (Selection failures do not widen identity) | **EXERCISED** | `.github/workflows/ci.yml`, `.github/workflows/release.yml` | `tests/test_auth_selection_readback.py` |

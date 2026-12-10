# Framework CI

Status: CLOSED (EXERCISED 3)

## Purpose

The framework runs its own medicine: CI executes the full test suite and the
shipped gates against DevGate's own tree on every pull request and push to
main, with deterministic test collection and immutably pinned actions. A repo
whose product is enforcement gates cannot merge changes its own gates would
reject.

## Requirements

### Requirement: The framework runs its own tests in CI
<!-- id: fw-ci-01 -->
The repository SHALL run its full test suite (Python and Node) on every pull request and every push to the default branch, and the job SHALL fail when any test fails or when collection silently drops test files. Test discovery SHALL be deterministic across contributor environments. Every collected Python test suite SHALL have a positive floor in `tests/expected-counts.json`, and CI SHALL fail when the declared suite inventory and floor manifest diverge.

#### Scenario: a test file stops being collected
- **WHEN** a layout or import change causes one or more test files to error at collection
- **THEN** the CI job fails or visibly reports the reduced count — never a green run over a smaller suite

#### Scenario: pull request gating
- **WHEN** a pull request is opened against the default branch
- **THEN** CI executes the suite and the gates before merge is possible

#### Scenario: a new collected suite has no floor
- **WHEN** a delivered change adds a test suite that is collected by CI
- **THEN** the final `tests/expected-counts.json` includes a positive floor for that suite, and the test-suite-floor manifest join passes

### Requirement: The framework applies its own gates to itself
<!-- id: fw-ci-02 -->
CI SHALL execute the shipped gates (pattern scan, semantic scan, regression
check over the PR's committed range with a zero-input failure contract,
registry hygiene) against the framework's own tree at the pushed HEAD, and the
framework's tree SHALL be warning-clean under its own default rule set.

#### Scenario: self-scan warning
- **WHEN** the framework's own tree triggers one of its shipped rules
- **THEN** CI surfaces it as a failure or a tracked waiver, never silently

#### Scenario: vacuous gate run
- **WHEN** a gate scope evaluates zero files in CI
- **THEN** the job fails per the gate's zero-input contract

### Requirement: Workflow actions are digest or SHA pinned
<!-- id: fw-ci-03 -->
Every external action referenced by the repository's own workflows SHALL be
pinned by immutable reference (commit SHA), including setup actions; mutable
tags SHALL NOT appear in the framework's own CI files.

#### Scenario: unpinned action introduced
- **WHEN** a workflow edit adds an action referenced only by a mutable tag
- **THEN** review or a lint step flags it before merge

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fw-ci-01` (The framework runs its own tests in CI) | **EXERCISED** | — | `fleet-manager/tests/test_channel_boundary_qualification_v1.py`, `fleet-manager/tests/test_channel_v1.py`, `fleet-manager/tests/test_contracts_v1.py`, `fleet-manager/tests/test_extraction_phase_controls_v1.py` |
| `fw-ci-02` (The framework applies its own gates to itself) | **EXERCISED** | — | `tests/test_template_supply_chain.py` |
| `fw-ci-03` (Workflow actions are digest or SHA pinned) | **EXERCISED** | — | `tests/test_template_supply_chain.py` |

# Framework CI

Status: CLOSED (EXERCISED 6)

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

### Requirement: A skipped self-gate step fails the job
<!-- id: fw-ci-08 -->
Every gate step in the CI self-gate job SHALL run unconditionally
(`if: always()`) and carry an `id` the verdict step reads. The verdict step
SHALL fail on any outcome that is not `success`, naming every such step, and
SHALL refuse an empty outcome set. A `skipped` gate SHALL NOT count as passed,
so the completion-audit ratchet is evaluated on every run. An audit that
produced no report or evaluated zero requirements SHALL fail by name.

#### Scenario: an early gate fails and later gates are skipped
- **WHEN** a self-gate step fails before the completion audit runs
- **THEN** every later gate step still executes, and the verdict step fails if any of them reported `skipped`

#### Scenario: the ratchet never ran
- **WHEN** the completion audit step is skipped, produced no JSON report, or evaluated zero requirements
- **THEN** the job fails naming the audit as not evaluated, never reporting the unbacked-claim count as zero

#### Scenario: a gate step is added without the contract
- **WHEN** a run-bearing step in the self-gate job lacks `if: always()`, lacks an `id`, or is missing from the verdict step's outcome list
- **THEN** the ordering control fails, naming the step

#### Scenario: every gate evaluated and passed
- **WHEN** every named gate step's outcome is `success`
- **THEN** the verdict step reports OK with the number of gates it read

### Requirement: The gate suite's coverage is enforced in the hub's CI
<!-- id: fw-gate-suite-01 -->
The repository SHALL run `scripts/gate_coverage_check.py --repo .` in its own
CI, and the step SHALL fail the push when any gate named in
`.guardrails/openspec-gate-suite.json` is not named in the CI workflow text or
not shipped. A gate that cannot run SHALL be reported NOT_RUN with its
blocker, never dropped. Zero gates or zero repos checked is never covered.
The runner `--write` generates SHALL honor the root it is given and SHALL
continue past a failing gate.

#### Scenario: a workflow edit drops a gate
- **WHEN** a change removes a suite gate's invocation from the CI workflow
- **THEN** the coverage step fails, naming the gate and its script

#### Scenario: a named gate is not shipped
- **WHEN** the workflow names a suite script the repository does not track
- **THEN** the coverage step fails, because a workflow that names a missing script is a claim about nothing

#### Scenario: the generated runner is used from another directory
- **WHEN** the runner written by `--write` is invoked from a different working directory with a repo root
- **THEN** every repo-scoped gate argument names that root, a failing gate is named, and the remaining gates still run

### Requirement: The fleet's gate-suite gaps are reported, never charged
<!-- id: fw-gate-suite-02 -->
The hub SHALL run the gate-suite coverage check in fleet mode from a workflow
and make every sibling repository's gap visible in the log, the annotations
and the job summary. The fleet result SHALL NOT fail the hub's push: another
repository's CI is not this repository's debt. The lane SHALL report NOT_RUN
with a named blocker when no listed fleet repository is present, and SHALL
fail when the coverage tool evaluated nothing.

#### Scenario: a sibling repo is missing gates
- **WHEN** the fleet run finds that another repository does not name or ship a suite gate
- **THEN** the gap is printed and summarized and the hub's job still succeeds

#### Scenario: no fleet tree is mounted
- **WHEN** none of the suite manifest's sibling repositories exists under the fleet root
- **THEN** the lane reports NOT_RUN naming the root it looked for, and reports no repository as covered

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fw-ci-01` (The framework runs its own tests in CI) | **EXERCISED** | — | `tests/test_template_supply_chain.py`, `tests/test_hub_coherence_golden.py` |
| `fw-ci-02` (The framework applies its own gates to itself) | **EXERCISED** | — | `tests/test_template_supply_chain.py` |
| `fw-ci-03` (Workflow actions are digest or SHA pinned) | **EXERCISED** | — | `tests/test_template_supply_chain.py` |
| `fw-ci-08` (A skipped self-gate step fails the job) | **EXERCISED** | `scripts/lane/self-gate-verdict.sh`, `.github/workflows/ci.yml` | `tests/test_self_gate_ordering.py` |
| `fw-gate-suite-01` (The gate suite's coverage is enforced in the hub's CI) | **EXERCISED** | `scripts/gate_coverage_check.py` | `tests/test_gate_coverage_controls.py` |
| `fw-gate-suite-02` (The fleet's gate-suite gaps are reported, never charged) | **EXERCISED** | `scripts/lane/gate-coverage-fleet.sh` | `tests/test_gate_coverage_controls.py` |

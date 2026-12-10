# Gate configuration contract

Status: CLOSED (2 of 2 requirements terminal 2026-12-05; ledger rows opened `383eb4dc`, landed per row in openspec/state-ledger.jsonl).

## Purpose

Fix where gate configuration lives: a project customizes behavior through its own root-level overlay files rather than by editing the DevGate submodule.

## Requirements

Gates are configured by data, not edits to the framework: rule and registry files have validated shapes, a project overlay may strengthen but never weaken the bundled baseline (merge by id), and an explicit path collapses resolution to that single source.

### Requirement: Configuration lives in the project overlay
<!-- id: rule-config-01 -->
Every gate's project-specific configuration (detector families, allowlists,
schema contracts, scan scoping) SHALL be resolvable from the project-root
`.guardrails/` overlay and `.guardrailsignore`, merged over the bundled
baseline, without editing files inside the DevGate submodule.

#### Scenario: project allowlist entry
- **WHEN** a project's overlay allowlist covers a silent-success hit in the
  project's tree
- **THEN** the scan reports it allowlisted without any submodule edit

#### Scenario: schema contract file
- **WHEN** `<project>/.guardrails/schema-contract.json` declares an adapter
  and expected columns
- **THEN** schema-health-check validates against it and the shipped script is
  unmodified

### Requirement: Fresh installs are green
<!-- id: rule-fresh-01 -->
With no overlay present, every opt-in gate SHALL ship in its documented
disabled-by-default state and exit 0 with its skip notice.

#### Scenario: silent-success on a fresh install
- **WHEN** silent-success-scan runs on a fresh consumer with no overlay
- **THEN** it prints the no-families-enabled skip notice and exits 0

### Requirement: A scanner's swept surface is declared in the scope contract
<!-- id: gate-anchor-scope-01 -->
For scanners with repo-class inventory anchors, projects SHALL be able to
override the anchors in `.guardrails/scope.json`. The scanner SHALL report the
anchor set it used. A missing file or key selects the built-in defaults. An
unparseable, empty or out-of-repository declaration (coh-sec-01) SHALL produce
a configuration error.

#### Scenario: a non-game-shaped repo declares its anchors

- **GIVEN** a repo whose code lives under `scripts/`
- **AND** `.guardrails/scope.json` declares `"inventory_dirs": ["scripts"]`
- **WHEN** `spec_gap_scan.py` runs over it
- **THEN** the inventory names capabilities from those files instead of
  exiting 2 for want of `src/autoload`
- **AND** the output records that the anchors came from `.guardrails/scope.json`

#### Scenario: an honest empty says whose scope it was

- **WHEN** declared anchor dirs contain no capability anchors
- **THEN** the "unknown scope" refusal (exit 2) names the declared dirs and
  says they came from the project's scope file, not from the built-ins

#### Scenario: a declared scope that escapes the repo

- **WHEN** `inventory_dirs` contains an absolute path or one containing `..`
- **THEN** the scanner exits 2 naming the refused entry
- **AND** it does not scan the escaped tree and it does not quietly use the
  built-in defaults

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `rule-config-01` (Configuration lives in the project overlay) | **EXERCISED** | `scripts/gate_overlay.py`, `scripts/schema-health-check.mjs`, `scripts/silent-success-scan.sh` | `fleet-manager/tests/test_operations_v1.py`, `hub/coherence/attest_detached.py`, `tests/test_adoption_policy_qualification.py`, `tests/test_baseline_ownership_check.py` |
| `rule-fresh-01` (Fresh installs are green) | **EXERCISED** | `scripts/gate_overlay.py`, `scripts/silent-success-scan.sh` | `tests/test_check_charset.py`, `tests/test_evidence_integrity.py`, `tests/test_github_workflow_bootstrap.py`, `tests/test_hub_coherence_compat.py` |
| `gate-anchor-scope-01` (A scanner's swept surface is declared in the scope contract) | **EXERCISED** | `scripts/spec_gap_scan.py` | `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_channel_boundary_qualification_v1.py`, `fleet-manager/tests/test_contracts_v1.py`, `fleet-manager/tests/test_extraction_phase_controls_v1.py` |

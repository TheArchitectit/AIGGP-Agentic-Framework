# Gate configuration contract

Status: OPEN (DG-02 2026-12-05: the unproven `EXERCISED` claims are demoted to `WIRED` pending sealed proof; the absent conjuncts are named in openspec/state-unproven.jsonl and the sealed dispositions)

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

## Requirement Closure

| Requirement | Status | Implementation | Verification |
|---|---|---|---|
| `rule-config-01` (Configuration lives in the project overlay) | **WIRED** | `scripts/gate_overlay.py`, `scripts/schema-health-check.mjs`, `scripts/silent-success-scan.sh` | `tests/test_gate_overlay.py`, `tests/test_silent_success_overlay.py`, `tests/test_silent_success_gate.py` |
| `rule-fresh-01` (Fresh installs are green) | **WIRED** | `scripts/gate_overlay.py`, `scripts/silent-success-scan.sh` | `tests/test_gate_overlay.py`, `tests/test_silent_success_overlay.py`, `tests/test_silent_success_gate.py` |

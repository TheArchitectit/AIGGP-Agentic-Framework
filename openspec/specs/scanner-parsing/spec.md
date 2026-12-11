# Scanner parsing correctness

Status: CLOSED (3 of 3 requirements terminal 2026-12-05; ledger rows opened `383eb4dc`, landed per row in openspec/state-ledger.jsonl).

## Purpose

Pin the correctness of the source scanners' parsers, beginning with Godot scene files: valid inputs are parsed fully, and malformed inputs fail closed rather than silently skipping content.

## Requirements

Scanners parse their inputs correctly: diff hunks carry accurate line numbers, glob semantics match their documented fnmatch behavior, file-size classification distinguishes test files, and Godot text scenes are parsed by their real grammar.




### Requirement: Godot scene parsing
<!-- id: gate-tscn-01 -->
The scene inventory gate SHALL parse `.tscn` as Godot's text scene format
(not XML), SHALL associate signal connections with buttons by normalized
node name, and SHALL exit 0 for scenes whose buttons all have handlers.

#### Scenario: minimal valid scene
- **WHEN** a valid scene declares a Button with a `pressed` connection
- **THEN** the gate reports OK and exits 0

#### Scenario: nested button path
- **WHEN** a connection's `from` attribute is a node path (e.g.
  `Panel/PlayButton`)
- **THEN** it is matched to the Button node named `PlayButton` and not
  reported orphaned

#### Scenario: genuine orphan
- **WHEN** a Button has no `pressed` connection
- **THEN** the gate reports the orphan by name and exits 1

### Requirement: Rust test-scope exemption
<!-- id: gate-rstest-01 -->
Error/critical pattern rules SHALL NOT fire on lines inside `#[cfg(test)]`
modules, whether the module opens on the attribute line or the following
line, and reported line numbers SHALL remain accurate.

#### Scenario: single-line module opener
- **WHEN** a file contains `#[cfg(test)] mod tests {` and a later line inside
  the module matches a critical rule
- **THEN** no violation is reported for that line

#### Scenario: production line still gated
- **WHEN** the same pattern appears outside any `#[cfg(test)]` module
- **THEN** the violation is reported with its real line number

### Requirement: Test file sizing
<!-- id: gate-size-01 -->
The file-size gate SHALL discover test files in `tests/` and `test/`
directories and SHALL apply TEST_HARD to files matching test naming
(`test_*.py`, `*_test.py`, `_test.go`, `*.test.*`, `*.spec.*`, `*_test.rs`).

#### Scenario: pytest file over source limit
- **WHEN** `tests/test_big.py` has 550 lines
- **THEN** it is evaluated against TEST_HARD (600), not SRC_HARD (500)

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `gate-tscn-01` (Godot scene parsing) | **EXERCISED** | `scripts/scene_inventory.py` | `tests/test_check_boundary.py`, `tests/test_game_reg_qualification.py`, `tests/test_game_regression.py`, `tests/test_game_session_start.py` |
| `gate-rstest-01` (Rust test-scope exemption) | **EXERCISED** | `scripts/guardrails-scan.mjs` | `actions/stitcher-codereview/test/fixture-d-sarif.test.ts`, `actions/stitcher-codereview/test/fixture-g-external-tools.test.ts`, `actions/stitcher-codereview/test/stages-wiring.test.ts`, `fleet-manager/tests/test_contracts_v1.py` |
| `gate-size-01` (Test file sizing) | **EXERCISED** | `scripts/regression_sizes.py` | `tests/test_coh_ev_qualification.py`, `tests/test_hub_toolchain_requests_wire.py`, `tests/test_python_root_anchor.py`, `tests/test_regression_check.py` |

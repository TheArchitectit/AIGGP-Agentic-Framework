## ADDED Requirements

### Requirement: Owned no-manifest phase report
<!-- id: game-phase-report-01 -->
The game-phase CLI SHALL report an omitted manifest as NOT_RUN with zero checked inputs and exit 3. Its run log SHALL identify the absent manifest argument and the accountable framework maintainer role, without waiving owner enforcement.

#### Scenario: Framework invocation without a manifest
- **WHEN** the CLI runs without `--manifest` with `GATE_REPORT_LOG` set
- **THEN** the gate exits 3 with zero checked and logs a no-manifest blocker with `owner:framework-maintainer`
- **AND** the strict owner monitor evaluates and accepts that row

#### Scenario: Owner removed
- **WHEN** only the owner token is removed from that log row
- **THEN** the monitor with `--strict-report --require-owner` fails for missing ownership

#### Scenario: Explicit path is missing
- **WHEN** the caller supplies a non-existent manifest path
- **THEN** the CLI records FAIL and exits 1 rather than claiming the owned skip

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `game-phase-report-01` | **WIRED** | `scripts/game_phase_gate.py` | `tests/test_game_phase_gate.py` |

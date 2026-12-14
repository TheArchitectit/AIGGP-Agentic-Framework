## ADDED Requirements

### Requirement: Refresh source bindings after capacity and scanner fixes
<!-- id: proof-refresh-01 -->
<!-- draft: unreviewed -->
Repository verification SHALL retain the complete reviewed input set and reject drift.

#### Scenario: Current tree
- **WHEN** the owner checks the repaired tree
- **THEN** the proof gate binds the current sources and the existing capacity and scanner controls exercise their real paths

#### Scenario: Broken input
- **WHEN** the owner exercises a disposable negative control
- **THEN** a changed digest or absent capacity entry still fails

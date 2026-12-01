## MODIFIED Requirements

### Requirement: Zig UI screens are inventoried under src/ui
<!-- id: zig-ui-inv-01 -->

The scene inventory SHALL discover `.zig` screens under `src/ui/`, extract
`.label = "..."` buttons with their adjacent `.handler = "..."` bindings, and
treat a non-internal function that no button references as an orphaned handler
that fails the gate. Any discovered repository-relative screen path exposed in
the inventory report SHALL use `/` as its separator while preserving literal
backslash characters that belong to a filename.

#### Scenario: a report path is stable across host separators

- **WHEN** a discovered Zig screen is reported
- **THEN** its path is relative to the project root and uses `/` between path
  components
- **AND** a literal `\\` character in a Linux filename is preserved verbatim
- **AND** native filesystem reads continue to use `pathlib.Path` objects

#### Scenario: handler with no connecting button

- **WHEN** a `src/ui/` screen declares a function that no `.label` button binds
- **THEN** the gate fails and names the screen and the orphaned handler

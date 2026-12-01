# per-screen-tracking Specification

## MODIFIED Requirements

### Requirement: Scene inventory and orphan detection
<!-- id: screen-inv-01 -->
The scene inventory gate SHALL discover `.tscn` scenes under the project's
`src/` and `scenes/` trees and root, parse them as Godot text scenes (per
gate-tscn-01), report every Button node and `pressed` connection, and exit 1
when any Button's `pressed` signal has no connected handler, naming the
orphan. Discovered repository-relative scene paths SHALL use `/` separators
on Windows and Unix; file access SHALL continue to use the native path.

#### Scenario: fully wired scene passes

- **WHEN** every Button in a discovered scene has a `pressed` connection
- **THEN** the gate reports the scene OK and exits 0

#### Scenario: orphaned button fails the gate

- **WHEN** a Button has no `pressed` handler connection
- **THEN** the gate names the orphan and exits 1

#### Scenario: handler wired from the scene's script

- **WHEN** a Button's `pressed` handler is connected in the scene's own script,
  directly through a `$` node path or through an `@onready` node reference
- **THEN** the gate counts the button as connected and does not report it as an
  orphan

#### Scenario: portable scene report

- **WHEN** a scene is discovered under `scenes/` on Windows
- **THEN** the report SHALL name it as `scenes/Main.tscn` while file access continues to use the native path

### Requirement: Empty scene scope is not a pass
<!-- id: screen-inv-02 -->
When no `.tscn` files are discovered the gate SHALL print an explicit NOTHING
SCANNED notice rather than a clean pass; `--fail-if-empty` SHALL turn the
empty scope into exit 2 for CI, and the default empty-scope exit SHALL remain
0 so non-Godot consumers are not blocked. Only repository-relative report
paths are normalized; this exit-code and notice contract is unchanged.

#### Scenario: non-Godot repository

- **WHEN** the gate runs in a repository with no scenes
- **THEN** it prints NOTHING SCANNED and exits 0, or exits 2 with
  `--fail-if-empty`

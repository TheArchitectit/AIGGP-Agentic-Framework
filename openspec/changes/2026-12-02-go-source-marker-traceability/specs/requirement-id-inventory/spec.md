## ADDED Requirements

### Requirement: Go source and test markers are discoverable
<!-- id: spec-fmt-07 -->

The shared requirement source inventory SHALL recognize existing `// spec:`
markers in Go implementation and test files. Traceability and capability-gap
scanning SHALL use the same Go marker discovery result. Other source formats,
marker syntax, and path exclusions SHALL retain their existing behavior.

#### Scenario: Go implementation and test markers count
- **WHEN** a Go implementation file and a Go test file contain markers for
  distinct canonical requirement IDs
- **THEN** the shared inventory discovers both IDs and both scanner consumers
  report them covered

#### Scenario: Existing path exclusions remain in force
- **WHEN** a Go marker appears only under an excluded scanner path
- **THEN** it does not satisfy the requirement

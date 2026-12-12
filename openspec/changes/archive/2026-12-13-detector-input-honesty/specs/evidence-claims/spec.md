# evidence-claims Specification

## ADDED Requirements

### Requirement: The marker scan reads first-party source only
<!-- id: evc-08 -->
The mock/stub/deferral scan SHALL walk the tree through the shared scope
contract: directories `.guardrails/scope.json` declares out of scope SHALL be
pruned, never read, so a build artifact's embedded marker text is never a
finding about this repository's source. The walk SHALL remain non-vacuous —
zero scanned files is the nothing-scanned exit — and a marker in first-party
source is still a finding.

#### Scenario: generated code carries marker text
- **WHEN** `target/debug/build/generated.rs` contains `// TODO: regenerate me`
  and `target` is declared out of scope
- **THEN** the gate reports zero findings and the file count covers the
  first-party tree only

#### Scenario: a real marker in scope
- **WHEN** the same marker text appears in a file the scope keeps
- **THEN** the gate fails naming that file and line

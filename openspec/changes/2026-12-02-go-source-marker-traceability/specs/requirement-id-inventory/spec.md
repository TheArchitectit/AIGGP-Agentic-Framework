## ADDED Requirements

### Requirement: Go source and test markers are discoverable
<!-- id: spec-fmt-07 -->

The shared requirement source inventory and the coherence traceability
evaluator SHALL recognize existing `// spec:` markers in Go implementation
and test files. The traceability scanner, capability-gap scanner, and
coherence evaluator SHALL report the same Go marker discovery result. Other
source formats, marker syntax, and path exclusions SHALL retain their existing
behavior.

#### Scenario: Go implementation and test markers count
- **WHEN** a Go implementation file and a Go test file contain markers for
  distinct canonical requirement IDs
- **THEN** the shared inventory and coherence evaluator discover both IDs,
  and the traceability scanner, capability-gap scanner, and coherence
  evaluator report them covered

#### Scenario: Existing path exclusions remain in force
- **WHEN** a Go marker appears only under an excluded scanner path
- **THEN** none of the three consumers count it toward requirement coverage

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `spec-fmt-07` (Go source and test markers are discoverable) | **EXERCISED** | `scripts/lib/spec_discovery.py` | `tests/test_spec_traceability.py` |

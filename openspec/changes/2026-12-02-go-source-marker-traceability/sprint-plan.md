# Sprint plan: Go source marker traceability

**Capability:** `requirement-id-inventory`
**Baseline:** `207b5cea2ba4a5631e159447a11b62912fe61eca`
**Initial status:** uncovered for Go source and test markers

## Scenarios

- A valid `// spec:` marker in a Go implementation file satisfies its requirement.
- A valid `// spec:` marker in a Go test file satisfies its requirement.
- Traceability and capability-gap scanning report the same result for a Go marker.
- Existing excluded source roots and marker syntax remain unchanged.

## Acceptance

Run the focused consumer suites, AIGGP tests and checksums at the exact candidate SHA. Confirm source and test Go markers are discovered and both consumers agree. Retain independent review and official CI-HOST-A CI evidence before promotion.

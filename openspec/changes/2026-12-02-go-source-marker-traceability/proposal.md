# Proposal

## Why

The shared requirement inventory accepts `// spec:` marker syntax but does not scan `.go` files. Gateway and other Go consumers therefore remain uncovered even when their executable Go tests and implementations carry valid markers. Both traceability and capability-gap scanning share this inventory, so the omission affects both reports.

## What Changes

- Include `.go` in the shared source extension allowlist without broadening any other formats or changing path exclusions.
- Add behavior tests proving Go implementation and test files satisfy requirement IDs through both scanner consumers.
- Keep current IDs, thresholds, modes, and exclusion behavior unchanged.

## Capabilities

### Modified Capabilities

- `requirement-id-inventory`: Go implementation and test files are eligible locations for the existing `// spec:` source marker.

## Impact

Only the shared marker inventory, its consumer tests, and the requirement inventory documentation change. No runtime behavior changes.

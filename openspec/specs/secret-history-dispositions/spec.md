# secret-history-dispositions Specification

## Purpose
Keep reviewed historical scanner fixtures visible and bounded to the exact
immutable source occurrence that was inspected.

## Requirements

### Requirement: history-only dispositions are exact

<!-- id: scan-history-01 -->

The secret scan SHALL support an explicit history-only disposition that binds
the scanner rule, exact repository-relative path, full source commit SHA, and
one or more exact positive source lines.

#### Scenario: reviewed historical fixture matches

- **WHEN** a history finding has the declared rule, path, full commit SHA and
  one of the declared lines
- **THEN** the finding is dispositioned and no matched value is emitted

#### Scenario: current or future occurrence does not match

- **WHEN** a working-tree finding, another commit, another line, another path,
  or another rule has the same token shape
- **THEN** the history-only disposition does not cover it and the scan fails

### Requirement: disposition validation fails closed

<!-- id: scan-history-02 -->

The secret scan SHALL reject malformed, partial, duplicate or unsupported
history disposition records before invoking the scanner, while preserving the
existing exact rule-plus-path semantics of legacy records.

#### Scenario: malformed history configuration

- **WHEN** a history record has a short or uppercase SHA, missing or invalid
  lines, duplicate identity, mixed legacy fields, or an unsupported scope
- **THEN** validation fails before scanning and does not report a clean result

#### Scenario: stale records remain visible

- **WHEN** a legacy or history record matches no finding in the requested
  scope
- **THEN** the scan reports that record as stale rather than silently ignoring
  it

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `scan-history-01` (history-only dispositions are exact) | **EXERCISED** | `scripts/secret-scan.sh` | `actions/stitcher-codereview/test/fixture-g-external-tools.test.ts`, `actions/stitcher-codereview/test/stages-wiring.test.ts`, `fleet-manager/tests/test_reconcile_partition_v1.py`, `tests/test_check_corruption.py` |
| `scan-history-02` (disposition validation fails closed) | **EXERCISED** | `scripts/secret-scan.sh`, `scripts/secret-scan.sh` | `actions/stitcher-codereview/test/fixture-g-external-tools.test.ts`, `actions/stitcher-codereview/test/stages-wiring.test.ts`, `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_plan_apply_v1.py` |

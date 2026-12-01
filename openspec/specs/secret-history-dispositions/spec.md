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

### Requirement: working-tree artifact dispositions are byte-bound
<!-- id: scan-history-03 -->

The secret scan SHALL accept an optional `scope: working-tree` disposition
with the exact rule, canonical repository-relative POSIX path, unique positive
lines, reason, and lowercase 64-hex `bytes_sha256` of the raw file bytes. It
SHALL match only a working-tree finding whose regular, readable, in-checkout
file is byte-identical to that digest.

#### Scenario: reviewed archived artifact matches the current tree

- **WHEN** a working-tree finding has the declared rule, path and line and the
  observed raw file bytes have the declared SHA-256
- **THEN** the finding is dispositioned without emitting its matched value

#### Scenario: historical or changed artifact does not match

- **WHEN** the same rule/path/line occurs in history, or the file is missing,
  unreadable, symlinked, outside the checkout, or changed from the declared
  bytes
- **THEN** the artifact disposition does not cover the finding and the gate
  remains blocking

### Requirement: artifact validation fails closed without widening old forms
<!-- id: scan-history-04 -->

The secret scan SHALL validate working-tree artifact records before invoking
Gitleaks, refusing malformed, partial, duplicate, noncanonical, unverifiable,
or mixed history-field records. It SHALL preserve existing legacy
rule-plus-path and exact history matching and stale accounting.

#### Scenario: invalid artifact configuration

- **WHEN** an artifact record has an invalid digest or lines, duplicate
  identity, missing/unreadable/symlinked/outside path, or changed observed
  bytes
- **THEN** validation exits nonzero before scanning and does not report a clean
  result

#### Scenario: existing dispositions remain independent

- **WHEN** a legacy row or exact history row is evaluated beside an artifact
  row
- **THEN** legacy and history retain their prior predicates and the artifact
  row cannot suppress a different commit, path, rule, line, or scanner scope

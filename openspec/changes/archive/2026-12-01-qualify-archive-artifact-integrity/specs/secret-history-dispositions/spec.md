# Secret history dispositions (archive artifact delta)

## ADDED Requirements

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

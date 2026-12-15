## MODIFIED Requirements

### Requirement: history-only dispositions are exact

<!-- id: scan-history-01 -->

The secret scan SHALL support an explicit history-only disposition that binds
the scanner rule, exact repository-relative path, full source commit SHA, and
one or more exact positive source lines. On archive, a history-only record SHALL retain the path in its bound source commit, not the relocated path.

#### Scenario: reviewed historical fixture matches

- **WHEN** a history finding has the declared rule, path, full commit SHA and
  one of the declared lines
- **THEN** the finding is dispositioned and no matched value is emitted

#### Scenario: current or future occurrence does not match

- **WHEN** a working-tree finding, another commit, another line, another path,
  or another rule has the same token shape
- **THEN** the history-only disposition does not cover it and the scan fails

#### Scenario: archive does not transfer historical coverage

- **WHEN** a reviewed historical fixture moves under an archive path
- **THEN** its original rule, path, source commit and reviewed lines still match
- **AND** that history entry does not cover the archived path, a different revision, a new line or the working tree

#### Scenario: Historical source coordinates remain separate
- **WHEN** an entry uses `source_path` without history scope or alongside `path`, or duplicates a history location using another spelling
- **THEN** configuration validation fails before scanning, and a historical source coordinate alone cannot cover a current occurrence

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `scan-history-01` | **WIRED** | `scripts/secret-scan.sh` | `tests/test_secret_scan_history.py`, `tests/test_secret_scan_ledger_history.py` |

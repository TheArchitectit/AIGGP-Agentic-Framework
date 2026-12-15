# Baseline data ownership — historical `open` compatibility

## ADDED Requirements

### Requirement: Historical open rows are read as active through a consumer seal
<!-- id: base-open-01 -->
A project overlay `open`/`pending` row SHALL be read as `active` only when bound by the project’s historical seal. Hygiene, merged and direct readers, regression matching, affected-file checks and session advice SHALL agree on this effective status without changing the raw incident.

#### Scenario: sealed historical row is enforced
- **WHEN** a sealed `open`/`pending` overlay row's pattern reappears in added code
- **THEN** the regression scan reports it as an active failure, and the row's
  file carries known-bug history when it changes

#### Scenario: a sealed row and a new open row in one run
- **WHEN** the overlay carries one sealed legacy row and one unsealed `open` row
- **THEN** the sealed row is accepted and the unsealed row is the invalid-status
  finding it always was

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `base-open-01` (Historical open rows are read as active through a consumer seal) | **WIRED** | `scripts/legacy_status.py`, `scripts/gate_overlay.py`, `scripts/regression_diff.py`, `scripts/regression_legacy.py` | `tests/test_legacy_status_seal.py`, `tests/test_legacy_status_enforcement.py` |

### Requirement: The seal cannot expand without reviewed history
<!-- id: base-open-02 -->
Each seal entry SHALL bind the raw line SHA-256, reviewed registry blob SHA-256 and full 40-hex strict prior ancestor. Duplicate IDs, missing reasons, unknown schemas, wrong registry paths, nonlegacy rows and unreadable history SHALL fail. A declared entry without a live match SHALL fail; zero covered declared rows SHALL NOT pass.

#### Scenario: a new row with a matching digest
- **WHEN** a hand-written `open` row is sealed with its current bytes but the
  named base commit does not contain that line
- **THEN** the seal reports the reviewed source as absent and the row is not
  exempted

#### Scenario: the row was edited after review
- **WHEN** a sealed row's bytes change
- **THEN** the digest no longer binds and the invalid-status finding returns

#### Scenario: the seal names HEAD
- **WHEN** `base_commit` is HEAD or is not a strict prior ancestor
- **THEN** the seal is refused: the row and the seal cannot land in the commit
  they are meant to review

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `base-open-02` (The seal cannot expand without reviewed history) | **WIRED** | `scripts/legacy_seal_io.py`, `scripts/legacy_provenance.py`, `scripts/legacy_status.py` | `tests/test_legacy_status_seal.py`, `tests/test_legacy_status_enforcement.py` |

### Requirement: The writer vocabulary and sources stay strict
<!-- id: base-open-03 -->
The append path SHALL NOT gain an `open` status; `log_failure.py` keeps
`{active, resolved, deprecated}`. The exemption SHALL apply only to the project
overlay: a bundled/baseline `open` row and an explicitly named single registry
SHALL NOT be sealed, so the compatibility cannot widen the vocabulary, launder
upstream data, or hide behind a hand-picked source.

#### Scenario: bundled open row
- **WHEN** the bundled baseline carries an `open` row and a seal names it
- **THEN** the row is still an invalid status

#### Scenario: an open row carrying a real fix commit
- **WHEN** an `open` row's `fix_commit` is a commit rather than `pending`
- **THEN** it is not the legacy shape and the seal cannot exempt it

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `base-open-03` (The writer vocabulary and sources stay strict) | **WIRED** | `scripts/failure_registry_check.py`, `scripts/log_failure.py` | `tests/test_legacy_status_seal.py`, `tests/test_legacy_status_enforcement.py` |

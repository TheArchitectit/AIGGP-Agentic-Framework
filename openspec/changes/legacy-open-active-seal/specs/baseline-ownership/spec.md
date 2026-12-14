# Baseline data ownership — historical `open` compatibility

## ADDED Requirements

### Requirement: Historical open rows are read as active through a consumer seal
<!-- id: base-open-01 -->
A project overlay row whose `status` is `open` and whose `fix_commit` is
`pending` SHALL be read as `active` — its `regression_pattern` compiled and its
`affected_files` enforced — when the project's shrink-only
`legacy-status-seal.json` binds that row. Every registry consumer (the hygiene
gate, the merged read, the pattern scan, the affected-files advisory, the
session advice) SHALL use the same effective status, so a compatibility read
never fixes one gate and leaves another scanner blind.

#### Scenario: sealed historical row is enforced
- **WHEN** a sealed `open`/`pending` overlay row's pattern reappears in added code
- **THEN** the regression scan reports it as an active failure, and the row's
  file carries known-bug history when it changes

#### Scenario: a sealed row and a new open row in one run
- **WHEN** the overlay carries one sealed legacy row and one unsealed `open` row
- **THEN** the sealed row is accepted and the unsealed row is the invalid-status
  finding it always was

### Requirement: The seal cannot expand without reviewed history
<!-- id: base-open-02 -->
A seal entry SHALL bind the sha256 of the row's raw registry line and a
full 40-hex `base_commit` that is a strict prior ancestor of HEAD, whose
registry blob digests to the recorded `blob_sha256` and whose line for the
failure_id digests to the recorded `line_sha256`. A duplicate id, a missing
reason, an unknown schema, a registry path outside the project root, an entry
whose row is no longer legacy-shaped, and any provenance that git cannot
re-read SHALL fail. The seal SHALL only shrink: a declared entry that binds no
live legacy row is a finding, and a run whose exemption channel covered nothing
it declared SHALL NOT report green.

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

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `base-open-01` (Historical open rows are read as active through a consumer seal) | **WIRED** | `scripts/legacy_status.py`, `scripts/gate_overlay.py`, `scripts/regression_diff.py`, `scripts/regression_legacy.py` | `tests/test_legacy_status_seal.py` |
| `base-open-02` (The seal cannot expand without reviewed history) | **WIRED** | `scripts/legacy_seal_io.py`, `scripts/legacy_provenance.py`, `scripts/legacy_status.py` | `tests/test_legacy_status_seal.py` |
| `base-open-03` (The writer vocabulary and sources stay strict) | **WIRED** | `scripts/failure_registry_check.py`, `scripts/log_failure.py` | `tests/test_legacy_status_seal.py` |

WIRED, not EXERCISED: the tests ran green in the writer's session, but this
change has no landed commit and no sealed evidence bundle yet. Promotion is the
lead's, with the ledger row and bundle in the same push (procedure Sec. 2-3).

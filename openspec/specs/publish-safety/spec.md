# Publish leg safety

Status: CLOSED (3 of 3 requirements terminal 2026-12-05; ledger rows opened `383eb4dc`, landed per row in openspec/state-ledger.jsonl).

## Purpose

Make the publish leg of the release pipeline idempotent and safe: exactly-once upload semantics and honest failure behavior.

## Requirements

The deploy pipeline orders every reversible step before the one immutable publish: clean tree, gates, version bump, commit, tag, push, tag-reached-remote verification, and artifact verification all precede publishing, so any failure aborts with nothing published.

### Requirement: Upload exactly once
<!-- id: rel-upload-01 -->
For every registry leg, a successful upload SHALL be attempted exactly once;
a failed upload SHALL abort the pipeline before any byte is published; the
pipeline's exit status SHALL be 0 only when the publish fully succeeded and
every post-publish step succeeded.

#### Scenario: successful PyPI publish
- **WHEN** `twine upload` succeeds
- **THEN** no second upload of the same artifact is attempted and the
  pipeline continues to the release step

#### Scenario: failed build
- **WHEN** the build step fails
- **THEN** no upload is attempted and the pipeline exits non-zero

### Requirement: No vacuous artifact verify
<!-- id: rel-artifact-01 -->
When a release-artifact contract file exists, it SHALL declare at least one
`must_contain` entry; otherwise the stage SHALL fail as a configuration
error. When no contract file exists, the stage SHALL print its documented
skip notice and continue.

#### Scenario: empty contract
- **WHEN** `.guardrails/release-artifact-contract.json` exists with an empty
  or missing `must_contain`
- **THEN** deploy.sh exits 1 naming the contract file as misconfigured

### Requirement: fix_commit verification
<!-- id: rel-fixcommit-01 -->
Any hex `fix_commit` of 7-40 characters SHALL be verified to exist in the
git history of the repository that owns the registry entry; documented
sentinel values are exempt.

#### Scenario: abbreviated SHA
- **WHEN** an entry's fix_commit is a valid 7-character abbreviation
- **THEN** the hygiene gate accepts it; a non-existent abbreviation errors

### Requirement: A fix_commit is verified by reachability
<!-- id: rel-fixcommit-02 -->
Fix_commit verification SHALL test REACHABILITY from the repository's refs,
not object presence. Absence in a shallow checkout SHALL be reported as
unverifiable, never as evidence about the commit. An unverifiable row SHALL
fail in the repository that owns it, and SHALL be NOT_RUN (exit 3, naming the
row, sha and owner) in a consumer checkout that cannot re-base it — never a
verified claim, never a green pass.

#### Scenario: a rebase orphaned a bundled row
- **WHEN** a bundled row cites a commit that exists as an object but that no ref
  carries
- **THEN** the owner's checkout fails naming the row and the re-base remedy, and
  a consumer reports NOT_RUN for that row

#### Scenario: a shallow checkout
- **WHEN** the checkout's history is bounded and the commit is simply not there
- **THEN** the finding says the checkout cannot verify it, not that the commit
  does not exist

#### Scenario: a verified row
- **WHEN** the commit is reachable from a ref
- **THEN** the gate reports no finding for that row

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `rel-upload-01` (Upload exactly once) | **EXERCISED** | `scripts/deploy.sh`, `scripts/publish_pypi.sh` | `tests/test_release_pipeline_qualification.py` |
| `rel-artifact-01` (No vacuous artifact verify) | **EXERCISED** | `scripts/deploy.sh` | `tests/test_release_pipeline_qualification.py` |
| `rel-fixcommit-01` (fix_commit verification) | **EXERCISED** | `scripts/failure_registry_check.py` | `tests/test_failure_registry_check.py`, `tests/test_fixcommit_verification_qualification.py`, `tests/test_log_failure.py`, `tests/test_python_root_anchor.py` |
| `rel-fixcommit-02` (A fix_commit is verified by reachability) | **EXERCISED** | `scripts/failure_registry_check.py` | `tests/test_detector_honesty.py` |

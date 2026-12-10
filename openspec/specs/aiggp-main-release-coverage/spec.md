# aiggp-main-release-coverage Specification

## Purpose
Main is a tagged, documented release: the hub's promoted main lands on an
owner-approved version with a changelog entry, and its annotated release tag
and published release identify the same reviewed main commit — so "the hub
is released" is a fact on the tree (the Release Coverage gate), not a
claim. The rehearsal and the publication carry the same revision binding.

## Requirements

### Requirement: Approved main releases have immutable evidence
<!-- id: release-main-coverage-01 -->
A product release SHALL have an owner-approved version and changelog entry.
Its annotated release tag and published release SHALL identify the same
reviewed main commit. Release rehearsal SHALL run in isolated repositories.

#### Scenario: The existing workflow verifies a matching release
- **WHEN** VERSION identifies an annotated tag at the checked-out product commit and the changelog contains its release heading
- **THEN** the coverage step accepts the commit

#### Scenario: Main and release metadata disagree
- **WHEN** a product commit lacks a matching annotated tag or changelog heading
- **THEN** the coverage step fails with the reason for the mismatch

#### Scenario: Generated reports are the entire change
- **WHEN** a sweep push changes only eligible generated report paths
- **THEN** the coverage step reports its generated-report skip
- **AND** a mixed generated-and-product push remains subject to release coverage

#### Scenario: Local release rehearsal
- **WHEN** a reviewer runs the coverage fixture
- **THEN** each synthetic release tag stays in its disposable repository and existing release refs and metadata are preserved

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `release-main-coverage-01` (Approved main releases have immutable evidence) | **EXERCISED** | `CHANGELOG.md` | `fleet-manager/tests/test_contracts_v1.py`, `tests/test_artifact_hygiene.py`, `tests/test_auth_selection_readback.py`, `tests/test_check_charset.py` |

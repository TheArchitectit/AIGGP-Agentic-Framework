# release-checksum-manifest Specification

## Purpose
Verify that the shipped release checksum manifest unambiguously covers the current tracked script inventory.

## Requirements

### Requirement: Checksum manifest records are unambiguous and well-formed
<!-- id: fw-ci-06 -->
The checksum verifier SHALL reject any manifest record whose digest is not
exactly 64 hexadecimal characters and SHALL reject repeated normalized paths
before records are inserted into the verification mapping.

#### Scenario: malformed digest is present
- **WHEN** a checksum record has a digest with invalid characters or length
- **THEN** verification fails and reports the malformed record

#### Scenario: duplicate normalized path is present
- **WHEN** two records normalize to the same tracked path
- **THEN** verification fails for the duplicate and does not silently replace
  any prior record; malformed digests also fail before insertion

### Requirement: The shipped script checksum manifest matches tracked scripts
<!-- id: fw-ci-05 -->
`CHECKSUMS.sha256` SHALL list the current SHA-256 digest for each supported tracked script under `scripts/` and `hub/`, with no untracked or removed entries. CI SHALL reject missing, stale, or extra entries; `fw-ci-06` covers malformed or duplicate records. Changes to shipped scripts or added supported scripts SHALL regenerate the manifest from the final tracked tree.

#### Scenario: a tracked script is added or changed
- **WHEN** a delivered change adds a supported tracked script or changes its bytes
- **THEN** the manifest is regenerated for the final tracked tree and the CI verifier accepts every script digest

#### Scenario: corruption review scanner changes are covered
- **WHEN** a delivered change modifies `scripts/check_corruption.py` or adds `scripts/corruption_review.py`
- **THEN** the final manifest includes the correct digest for both scripts, and verification accepts every supported tracked script

#### Scenario: the manifest is stale or incomplete
- **WHEN** a tracked script is missing from the manifest or its digest differs
- **THEN** the CI verifier fails and identifies the affected path

#### Scenario: CI verifier reports the underlying manifest mismatch
- **WHEN** the release-checksum verifier fails under Bash `errexit`
- **THEN** CI preserves and prints the verifier's path-specific diagnostic before returning a failing status

### Requirement: The checksum inventory preserves supported Git paths
<!-- id: fw-ci-07 -->
The checksum generator and verifier SHALL enumerate supported tracked scripts from NUL-delimited Git path records, preserve valid UTF-8 names exactly, and fail closed before generation or verification when a supported path is invalid UTF-8, duplicated in the Git index, or cannot be represented by the line-oriented checksum manifest. An inventory error SHALL NOT produce or accept a partial manifest.

#### Scenario: a quoted Unicode path is included
- **WHEN** Git tracks supported ordinary and Unicode script paths while `core.quotePath` is enabled
- **THEN** generation emits one record for each exact path and verification accepts the complete inventory

#### Scenario: a pathname cannot be represented by the manifest
- **WHEN** a supported tracked script path contains a separator recognized by Python `str.splitlines()`, a backslash, or invalid UTF-8 bytes
- **THEN** both generate and verify fail with an actionable inventory error, generation leaves any existing manifest unchanged, and neither mode reports success for a partial inventory

#### Scenario: an unresolved index repeats a path
- **WHEN** Git reports the same supported path at multiple index stages
- **THEN** both generate and verify reject the duplicate path before reading or writing the manifest

#### Scenario: the supported inventory remains scoped
- **WHEN** the repository contains tracked files outside the supported `scripts/` and `hub/` roots or with unsupported final extensions
- **THEN** those files remain outside the checksum inventory

### Requirement: A deleted manifest entry is a named failure, never a crash
<!-- id: fw-ci-09 -->
The checksum tool SHALL report a tracked, manifest-listed file that is absent
from the working tree as a named FAIL naming the path, in `verify` and in
`generate`, and SHALL never terminate with a traceback. `generate` SHALL refuse
to write a manifest that omits a file it could not digest. A path that is in
the manifest but no longer tracked remains its own named finding.

#### Scenario: a manifest-listed file was deleted
- **WHEN** `verify` runs on a tree where `scripts/b.py` is still in the Git
  index and gone from the working tree
- **THEN** it exits non-zero naming `scripts/b.py` as absent, with no traceback

#### Scenario: generate with a missing file
- **WHEN** `generate` would otherwise write a manifest with a hole
- **THEN** it fails naming every file it could not digest and writes nothing

#### Scenario: a clean tree
- **WHEN** every tracked script is present
- **THEN** `verify` reports VERIFY OK and the digest count it compared

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fw-ci-06` (Checksum manifest records are unambiguous and well-formed) | **EXERCISED** | `scripts/gen-checksums.py` | `tests/test_gen_checksums.py` |
| `fw-ci-05` (The shipped script checksum manifest matches tracked scripts) | **EXERCISED** | `scripts/gen-checksums.py` | `tests/test_checksum_manifest_control.py` |
| `fw-ci-07` (The checksum inventory preserves supported Git paths) | **EXERCISED** | `scripts/gen-checksums.py` | `tests/test_gen_checksums.py` |
| `fw-ci-09` (A deleted manifest entry is a named failure, never a crash) | **EXERCISED** | `scripts/gen-checksums.py` | `tests/test_detector_honesty.py` |

# release-checksum-manifest Specification

## ADDED Requirements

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

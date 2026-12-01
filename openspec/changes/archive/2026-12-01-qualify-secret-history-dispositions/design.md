# Design: exact historical disposition matching

## Matching boundary

Legacy entries continue to match a finding only by exact `rule` and exact
repo-relative `path`. A history entry adds `scope: history`, a full lowercase
40-character `commit_sha`, and a non-empty unique positive `lines` list. It
matches only when all four fields agree with a history finding. A working-tree
finding has no commit SHA and can never match a history entry.

The scanner retains the full commit SHA internally for this predicate but
continues to emit the existing twelve-character commit prefix in its public
location report. Matched values, author data and other scanner fields remain
redacted.

## Validation and stale accounting

Validation rejects an unsupported scope, uppercase or short SHA, empty,
non-positive or duplicate lines, legacy `commit` mixed with history fields,
partial history fields, and duplicate history identities before gitleaks is
invoked. One shared `matches(entry, finding)` predicate drives coverage and
stale-entry accounting so an unmatched legacy row or a history row at another
line, SHA, path or rule remains visible.

## Reviewed source classes

The 42 immutable-source matches are classified without retaining values:

- 13 hub-auth test occurrences are synthetic rejected-credential and wire
  decision stimuli.
- 16 OAP `idempotency_key` occurrences are fixed fixture identifiers in
  positive/negative evidence envelopes.
- 13 OAP `canonical_bytes_hex` occurrences are public conformance vectors;
  their archived blobs are byte-identical. The two earlier OAP fixture
  revisions differ only in unrelated body digests/signature material.

No production credential was accepted. Current and future findings at these
paths remain uncovered unless a legacy entry or a separately reviewed exact
history record matches them.

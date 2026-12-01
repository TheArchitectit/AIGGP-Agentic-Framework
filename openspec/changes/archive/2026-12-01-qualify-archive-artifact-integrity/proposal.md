# Proposal: qualify archive artifact integrity dispositions

## Why

The DG-02 archive rehearsal leaves one public Git blob identifier in the
reviewed DG02-U-154 disposition. The current legacy rule-plus-path row is
intentionally broad enough to cover the unarchived working tree, but that
scope should not remain broad once the evidence file is physically moved into
the archive. A reviewed archive artifact needs a byte-bound working-tree form,
while the former occurrence is narrowed to its exact historical commit and
line.

## What changes

- Add an optional `scope: working-tree` disposition requiring the exact rule,
  canonical repository-relative path, positive exact lines, and a full
  lowercase `bytes_sha256` of the observed raw file bytes.
- Validate the artifact before invoking Gitleaks and re-check its bytes at
  match time. Missing, unreadable, symlinked, outside, changed, or historical
  occurrences never match it.
- Preserve legacy rule-plus-path and exact history semantics.
- Supply a candidate allowlist patch for the future physical DG-02 archive
  relocation, without activating it in the unarchived checkout.

## Non-goals

No scanner rule, generic path exclusion, signed DG-02 artifact, upstream ref,
or archive relocation is changed by this candidate.

## Impact

The secret-scan matcher and its focused synthetic controls change. The active
`.guardrails/secret-allowlist.json` remains unchanged until the archive owner
performs the physical relocation and applies the separate candidate patch.

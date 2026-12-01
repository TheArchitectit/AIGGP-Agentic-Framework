# Tasks: qualify archive artifact integrity dispositions

## 1. Contract

- [x] 1.1 Add the normative `scan-history-03` requirement for a byte-bound
  working-tree artifact disposition.
- [x] 1.2 Add the normative `scan-history-04` requirement for fail-closed
  artifact validation and preservation of legacy/history behavior.
- [x] 1.3 Record the inactive-until-relocation activation boundary and the
  exact DG02-U-154 source/path/line/hash identities.

## 2. Implementation

- [x] 2.1 Extend `scripts/secret-scan.sh` with strict working-tree artifact
  schema, path/symlink/readability containment, raw-byte SHA-256 validation,
  and duplicate identity checks.
- [x] 2.2 Match the new form only for working-tree findings and re-read the
  raw bytes at match time; preserve exact history and legacy matching.
- [x] 2.3 Update `CHECKSUMS.sha256` for the shipped scanner script.

## 3. Synthetic controls

- [x] 3.1 Positive: exact working-tree rule/path/line/raw-byte digest is
  dispositioned without exposing the scanner value.
- [x] 3.2 Negative: history finding, changed bytes, missing/noncanonical path,
  symlink, short/uppercase digest, partial fields, and duplicate artifact
  identity fail closed or remain uncovered as applicable.
- [x] 3.3 Preserve the existing exact-history and legacy rule-plus-path tests.

## 4. Qualification and handoff

- [x] 4.1 Exercise the focused suite with the pinned Windows Python and Git Bash
  path; record the symlink-control host limitation if creation is unavailable.
- [x] 4.2 After physical archive relocation only: apply the separate candidate
  allowlist patch, verify the preserved DG-02 seals, and rerun full-history,
  range, and working-tree scans.
- [x] 4.3 Run strict OpenSpec 1.14.3, index, checksum, and reversible archive
  validation checks; report exact counts and any skipped external proof.

## 1. Candidate

- [x] Verify historical scanner locations against original Git objects and prior dispositions.
- [x] Restore 16 synthetic fixture history paths without changing scanner scope.
- [x] Bind 182 generated record identifiers and one source blob reference to individual source revisions and lines; preserve all matched legacy entries.
- [x] Run both ledger families through `tests/test_secret_scan_ledger_history.py`, including unrelated path, archived path, revision, working-tree and line controls.
- [x] Exercise the original path and reject the archive path, another revision, another line and working-tree input for the isolated history entry.

## 2. Acceptance

- [ ] Independent auditor verifies each record and repeats the full-history and working-tree scan.
- [ ] Lead reconciles the audit, completes regeneration and records the actual fix commit in the append-only failure registry before archive.

- [ ] Verify typed historical source coordinates, mixed-field rejection, cross-spelling duplicates and both review tools.

# Design: byte-bound working-tree artifact dispositions

## Disposition forms

The existing forms remain unchanged:

- A legacy row without `scope` matches only an exact rule and exact
  repository-relative path in the requested scan.
- A `scope: history` row matches only its exact rule, canonical path, full
  source commit SHA and positive line.

The new optional form is:

```json
{
  "scope": "working-tree",
  "rule": "generic-api-key",
  "path": "openspec/changes/archive/2026-12-01-dg-02-evidence-ledger-reconciliation/batches/batch-013/batch-013-disposition.jsonl",
  "lines": [10],
  "bytes_sha256": "<64 lowercase hex characters>",
  "reason": "..."
}
```

`bytes_sha256` is computed over the file's raw bytes, not decoded text or a
Git blob header. The path must be canonical POSIX repository-relative text.
Validation resolves it inside the scanned checkout, refuses symlinks and
non-regular or unreadable files, and compares the observed digest before the
scanner runs. The shared matcher re-checks the same conditions and bytes when
it evaluates a finding, closing the changed-file and history boundary. A
working-tree row requires an empty Gitleaks commit field; it cannot cover any
history finding.

## Activation boundary

The candidate allowlist is deliberately not `.guardrails/secret-allowlist.json`.
It is handed off in a separately supplied sibling activation-patch directory
outside this repository; its machine-specific path is intentionally not part
of repository evidence.
After a lead verifies and physically relocates DG-02, the lead may apply the
candidate file's two rows to the active allowlist in one reviewed patch:

1. Replace the former broad DG-02 legacy row with the exact `scope: history`
   row for commit `abcbf9e6049d48f26b353edf824d9bd662df5dc6`, the original
   active path and line 10.
2. Add the `scope: working-tree` row for the archived path and its observed
   raw-byte SHA-256.
3. Recompute the raw artifact manifest/seals as required by the DG-02 archive
   ceremony, then run the full-history and working-tree scans.

Until that relocation is real, the active legacy row remains in place and the
candidate is inert. This package does not move, rewrite, or sign DG-02 files.

## Failure behavior and reporting

Malformed or unverifiable scoped rows fail with configuration exit 3 before
Gitleaks is invoked. A changed file does not become covered; its finding is
reported normally. Existing redaction and twelve-character public commit
reporting are unchanged. Stale accounting uses the same matcher, so a
candidate row that no longer matches remains visible rather than silently
disabling detection. The digest is checked during preflight and again when a
finding is matched; this is not an OS snapshot and does not serialize a
concurrent writer after the final read.

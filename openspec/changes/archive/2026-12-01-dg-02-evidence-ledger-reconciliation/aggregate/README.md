# DG-02 aggregate seal

The JSONL is reconstructed from exact Git blobs. Independent validation requires the expected aggregate and evidence digests.

- Source commit: `2fef657d9f19dc4947752d03171c70fa1c223ce2`
- Source tree: `651740abdc33e7801725b27577b698c07c8318d0`
- Aggregate SHA-256: `sha256:76b980a084967a83027a9ac49fb16054052860e39d9009fc5dcfb7aee1468cca`
- Input manifest SHA-256: `sha256:d5c8d4fd25fd8f5a52ad5d1af4f0b89a2719f4e91a014e5fbba7c842cb0d6501`
- Original source SHA-256: `sha256:7b508628884863d3aa94f68b50fa0dfcfdbe280fefb2e0a69e489d1879114d1b`
- Aggregate reviewer: `Codex independent DG-02 repository audit`
- Reviewed at UTC: `2026-12-01T21:10:23Z`
- Independent receipt source ref: `openspec/changes/dg-02-evidence-ledger-reconciliation/aggregate/independent-audit.json` at `cb9b3fb90b860e25f9be58ed3602f15fd0c6b475` (sha256:7264b58b7e95052b47f004de902b4d4a62537fea4d9761d7905f85a2237fa741)
- Delivered receipt copy: `aggregate/independent-audit.json` (must match the pinned source bytes)
- Current evidence bundle: `aggregate/evidence/evidence-manifest.json`
- Evidence manifest digest: `sha256:bc756eeca8dacc1b1c3a16770accffe2073fdcbe83b3361b7d7ba266f53495c0`
- Rows: `182`

## Rebuild and validate

The source root is read from the immutable source commit. The output root is the package path in the current checkout; after archive relocation, change only that output-root argument.

```powershell
python tools/dg02-aggregate-generate.py `
  --revision 2fef657d9f19dc4947752d03171c70fa1c223ce2 `
  --receipt-revision cb9b3fb90b860e25f9be58ed3602f15fd0c6b475 `
  --source-root openspec/changes/dg-02-evidence-ledger-reconciliation `
  --change-root openspec/changes/archive/2026-12-01-dg-02-evidence-ledger-reconciliation `
  --audit-receipt openspec/changes/dg-02-evidence-ledger-reconciliation/aggregate/independent-audit.json `
  --expected-audit-receipt-sha256 sha256:7264b58b7e95052b47f004de902b4d4a62537fea4d9761d7905f85a2237fa741 `
  --write --seal

python tools/dg02-aggregate-validate.py `
  --revision 2fef657d9f19dc4947752d03171c70fa1c223ce2 `
  --receipt-revision cb9b3fb90b860e25f9be58ed3602f15fd0c6b475 `
  --source-root openspec/changes/dg-02-evidence-ledger-reconciliation `
  --change-root openspec/changes/archive/2026-12-01-dg-02-evidence-ledger-reconciliation `
  --audit-receipt openspec/changes/dg-02-evidence-ledger-reconciliation/aggregate/independent-audit.json `
  --expected-audit-receipt-sha256 sha256:7264b58b7e95052b47f004de902b4d4a62537fea4d9761d7905f85a2237fa741 `
  --expected-aggregate-sha256 sha256:76b980a084967a83027a9ac49fb16054052860e39d9009fc5dcfb7aee1468cca `
  --expected-evidence-digest sha256:bc756eeca8dacc1b1c3a16770accffe2073fdcbe83b3361b7d7ba266f53495c0
```

To replay the relocation and changed-artifact controls, repeat the validation command above with `tools/dg02-aggregate-replay.py` in place of `tools/dg02-aggregate-validate.py`. Run the replay in a disposable checkout with write access to its temporary directories.

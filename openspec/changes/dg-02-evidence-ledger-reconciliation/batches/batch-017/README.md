# DG-02 batch 017 review

Rows DG02-U-173 through DG02-U-182 cover six runner toolchain requirements
and four Zig/OpenGL requirements. All ten remain **UNPROVEN**. The
[dispositions](batch-017-disposition.jsonl) separate the cited history from
the implementation history found during review. The original Zig citation
`4b69262` could not be resolved. The public code snapshot is `e29bbe238cb2505a48bbb8fb3e02a61645182ee8`,
and the preceding audit batch is `40d84a08b4e288527f4dd54b978c16ba92032f75`.

The [test receipt](test-receipt.json) lists 37 distinct selectors. On the
reviewed Windows snapshot, 36 passed and one symlink test skipped. The older
runner snapshot yielded 28 passes and the same skip. All eight named Zig
scope and regression tests passed. Engine detection and UI handler inventory
have only source-inspection evidence on the reviewed code. The live runner
heartbeat check also remains open. The receipt identifies the exact historical
commits and gives the full-suite counts separately.

The current batch-manifest digest is `sha256:0a14813327c1efbb4fc6a539065eed1249282218c5bd867b57c0f4619bd75996`. The following command verifies
the four-part evidence chain through the prior batch, the receipt, the individual
row findings and the public manifest's expected seal when used with the
project's cross-file audit. The standalone command checks the sealed objects.

```sh
python scripts/evidence-validate.py openspec/changes/dg-02-evidence-ledger-reconciliation/batches/batch-017/evidence --expected sha256:3e2aa69673c41495c179296be96690b94441fbbe5be75d6ca5039af587328ac1
```

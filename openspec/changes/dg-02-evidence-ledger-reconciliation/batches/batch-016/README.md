# DG-02 batch 016 review

Eight rows remain **UNPROVEN**, covering the six game-session requirements
and two per-screen requirements. The [dispositions](batch-016-disposition.jsonl)
preserve each original citation separately from the discovered implementation
range. The reviewed snapshot is `60834938c48f7e55c060f21ea1cc178acb98f60d`.

The [test receipt](test-receipt.json) records all 42 named selectors, their
per-row mapping and the exact commands and UTC intervals. All 42 passed on both
the historical and reviewed snapshots. All 33 game-session selectors also
passed at their original implementation commit. Running the two full test
files on native Windows produced the following independent results.

| Snapshot | Complete files | Pytest exit |
| --- | --- | ---: |
| Historical `e0ad31cb2b49bcda0f3bc0ab56656b04417e2885` | 3 failed, 49 passed | 1 |
| Reviewed `60834938c48f7e55c060f21ea1cc178acb98f60d` | 5 failed, 53 passed | 1 |

Each failed test ID appears in the receipt. The historical source and
passing named tests are review evidence. The 16 checked-in manifests contain
no requirement-specific accepted bundle for these eight rows, and the
canonical ledger contains no matching transition.

The predecessor batch-manifest SHA-256 is `sha256:b06b48f2d2e19bc23f0f64a0dde08046da396d4b9a16ffdc2fd38c9bb7a08089`.
The current batch-manifest SHA-256 is `sha256:c207ce101e144f79c23660ae9f1270dd9aef0c1c54178fce67e6e09027d743de`.
A verifier can reproduce the evidence integrity check from the repository root.

```sh
python scripts/evidence-validate.py openspec/changes/dg-02-evidence-ledger-reconciliation/batches/batch-016/evidence --expected sha256:fcec174d122bf3fbfcdce8d41d14440f8d60c767fe56c1ceb07039c52c690c94
```

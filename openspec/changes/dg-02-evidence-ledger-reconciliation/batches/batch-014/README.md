# DG-02 batch 014 review

**DG02-U-157 through DG02-U-160 remain UNPROVEN.** This bounded review uses the pinned AIGGP main tip recorded at review time `3d60adf6672809baba03000727a459f10ac1c42b` and the recovered historical range `40cf0f377ec618b211ee6d25e7c68beb97c013e5..30bd2174e2266c56f92583b845cb2908f0e900e1`; the original baseline citations remain empty. The historical reconciliation suite and the same suite at the reviewed tip each passed 29 tests with Python 3.12.10.

The source and test paths are recorded in the row dispositions and receipt. The fixture JSON is test data, not a source marker. The historical range is genuine ordered provenance for the implementation and tests, but no requirement-specific sealed evidence bundle, trusted expected digest, or candidate ledger transition exists for these rows. The honest result is therefore `UNPROVEN`; no state promotion is attempted. Discovery at the reviewed head found 14 checked-in evidence-manifest paths and 16 distinct reachable manifest blobs; batch-014 is the candidate manifest, not part of that predecessor inventory.

| Row | Requirement | Verified control | Remaining proof |
| --- | --- | --- | --- |
| DG02-U-157 | `fleet-003-01` | Historical deterministic fixture, identity, edited-value and hash-seed controls; 29 tests passed | Reconcile halt wording and mutable constructor ownership; requirement-specific sealed bundle, expected digest and state-gate transition |
| DG02-U-158 | `fleet-003-02` | Historical cap, halt, disruption-budget and candidate-accounting controls; 29 tests passed | Requirement-specific sealed bundle, expected digest and state-gate transition |
| DG02-U-159 | `fleet-003-03` | Historical unmanaged-runner, silent-host, drain-blocked, unknown-host and duplicate-report controls; 29 tests passed | Decide silent-draining-host/no-observation safety and add no-mutation control; requirement-specific sealed bundle, expected digest and state-gate transition |
| DG02-U-160 | `fleet-003-04` | Historical fixture, closed-report and malformed-input controls; 29 tests passed | Requirement-specific sealed bundle, expected digest and state-gate transition |

## Verification

```text
python3 -m pytest fleet-manager/tests/test_reconcile_v1.py -q
historical 30bd2174e2266c56f92583b845cb2908f0e900e1: 29 passed in 0.51s
reviewed 3d60adf6672809baba03000727a459f10ac1c42b: 29 passed in 0.57s
```

The five evidence objects (four row findings plus the shared receipt finding) are validated with:

```sh
python3 scripts/evidence-validate.py openspec/changes/dg-02-evidence-ledger-reconciliation/batches/batch-014/evidence --expected sha256:ab73b2c36af2eb2ce8055502ff202f22d7717ea85b67436b358e950dca6939f9
```

The end-to-end row/receipt binding and four real named test-ID sets are checked with:

```sh
python3 -m pytest tests/test_dg02_batch_014_integrity.py -q
```

The batch manifest separately records raw SHA-256 values for the disposition
JSONL, receipt JSON and candidate evidence-manifest bytes. Those outer-file
hashes are intentional: mutating one of them is not an object mutation inside
the evidence bundle and must be caught by the batch manifest check.

The canonical state gate is intentionally not run with a candidate transition: all four rows remain `UNPROVEN`, and the repository procedure forbids creating a promotion transition without the missing bundle and expected digest.

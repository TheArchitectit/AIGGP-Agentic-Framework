# Tasks

## 1. Reconciliation roster

- [x] 1.1 Extract all 182 unproven rows with spec/requirement IDs; verify exact one-to-one roster mapping and record a stable input digest.
- [x] 1.2 For every row, inspect the enforcement site, behavioral tests, reachable ordered commits and evidence validator result. Record each proof conjunct and the missing evidence. Initial discovery covers all 182 rows. Seventeen reviewed batches cover rows 001–182. All 182 remain UNPROVEN. The last ten rows cover runner toolchain requests and the Zig OpenGL engine. [Initial discovery](task-1.2-evidence.md) and [batch index](README.md).

## 2. Sealed disposition

- [x] 2.1 Produce a separate row-by-row JSONL disposition and seal it with the existing evidence pipeline; verify the validator accepts the aggregate report and each referenced bundle. [Aggregate disposition](aggregate/dg02-row-disposition.jsonl) (182 rows, format `dg02-aggregate-review-row/v1`, both batch schema generations mapped), sealed through `hub.coherence.evidence.seal` into [aggregate/evidence](aggregate/evidence/) with manifest digest `sha256:5214d4525bee673c5ea2fedda0f3e198810d88de0ed4cdd049feccf8cf4cbd37`. `evidence-validate.py` reports the aggregate bundle OK, and all 17 referenced batch bundles re-verified OK against their recorded digests. Seal chain recorded in [aggregate-manifest.json](aggregate/aggregate-manifest.json).
- [x] 2.2 Keep unsupported rows UNPROVEN; for qualified rows prepare append-only ledger transitions with matching closure edits; verify no prose or marker alone promoted a row. Zero of the 182 rows hold an accepted requirement-specific evidence bundle with a trusted expected digest, so **no transitions are prepared and all 182 remain UNPROVEN**. The per-row missing-conjunct census is preserved in the aggregate. `state-ledger.jsonl`, `state-unproven.jsonl` and the input roster verify byte-unchanged; no prose or marker alone promoted any row.
- [x] 2.3 Run `scripts/spec_state_gate.py` and the index check over the reconciliation range; verify the original input roster and ledger are unchanged and all new transitions have valid proof. State gate OK over the range; `spec_index.py --check` OK after regeneration. Roster and ledger unchanged; no transitions exist to prove (see 2.2).
- [ ] 2.4 Independently review the sealed disposition; verify every one of the 182 input rows appears exactly once and its decision matches the cited evidence.

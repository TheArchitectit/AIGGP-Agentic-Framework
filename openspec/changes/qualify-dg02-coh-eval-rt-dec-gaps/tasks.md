# Tasks

All behavioral work is complete; see [evidence.md](evidence.md) for the
exact commands, per-row node IDs, results, digests, gates and per-row
conjunct treatment, and [evidence-nodes.txt](evidence-nodes.txt) for the
cited-node selection run (138 node IDs). No ledger rows, no spec `Status:`
edits, no `tests/expected-counts.json` edits, no commits.

## 1. Establish the row map and read the cited suites

- [x] 1.1 Extract the eighteen rows (`coh-eval-01..06`, `coh-rt-01..07`,
  `coh-dec-01..05`) and their `missing_conjuncts` from the sealed aggregate
  disposition; verify the cited commit ranges first-hand with Git (the
  in-range file lists match the batch reviews).
- [x] 1.2 Read every owning-spec/prior-discovery test module and map each
  requirement scenario clause to the node that genuinely asserts it. Record
  naming discrepancies (coh-eval-04's named modules assert other
  requirements' behavior; coh-eval-03's named module asserts adoption-row
  display; no module carried a `coh-eval-06` marker).

## 2. Close the clause gaps (new family-named controls)

- [x] 2.1 coh-eval controls (`tests/test_coh_eval_qualification.py`, 10
  nodes): evidence-manifest-digest determinism beside canonical bytes;
  denied time capability recorded and never passing; ledger accounting
  (exactly one entry per planned assertion, summary equals tallies, crash
  and dependency-blocked rows never erased); requirement-reference rejection
  (empty, missing, unknown); enforcement policy never rewriting the VIOLATED
  outcome; declared-inputs-only mediation (declared location vs undeclared
  decoy, path-escape denial recorded, undeclared fact cannot satisfy).
- [x] 2.2 coh-rt controls (`tests/test_coh_rt_qualification.py`, 3 nodes):
  network grants rejected and derived args carry `--network=none`; a denied
  lookup recorded and never satisfying; a granted secret absent from a
  non-grantee's rows and sealed evidence (with the real redaction path
  keeping the grantee's own evidence clean).
- [x] 2.3 coh-dec controls (`tests/test_coh_dec_qualification.py`, 9 nodes):
  matrix single-valuedness over the published states, error dominance;
  exit-40 envelope naming the supported versions with null identities;
  host/environment differences never changing the canonical decision;
  enforced ERROR blocking promotion citing the error class (never a
  violation count) and inventory-mode runs never authorizing; findings sort
  chain and byte-identical findings arrays across input orders.

## 3. Row-bound receipts

- [x] 3.1 Run each requirement's own node selection in isolation (18 runs,
  138 unique cited nodes) and record exact node IDs, results and file
  SHA-256 values at working head `d357c7c` plus the concurrent-tree note.
- [x] 3.2 Record the cited-node selection run (`evidence-nodes.txt`) proving
  every cited node passes at that SHA.
- [x] 3.3 Preserve every acceptance/lifecycle conjunct verbatim and propose
  no lifecycle transition; classify each row PROVABLE-and-proven (behavior
  bound; the sealed receipt is the ceremony's) with named NOT_RUN items
  where external behavior was not measured here.

## Verification receipts

See [evidence.md](evidence.md) for exact commands, node IDs, digests, gate
results and per-row absent conjuncts. Summary:

```text
python3 -m pytest tests/test_coh_eval_qualification.py -q                10 passed
python3 -m pytest tests/test_coh_rt_qualification.py -q                   3 passed
python3 -m pytest tests/test_coh_dec_qualification.py -q                  9 passed

PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
                                                                       138 passed

python3 -m pytest tests -p no:cacheprovider -q    4 failed, 2550 passed, 5 skipped,
                                                  249 subtests (251s) — two failures
                                                  are this package's in-flight dir at
                                                  run time (now closed), two are
                                                  outside this delta (see evidence.md)
```

No fixes were forced, so no failure-registry entries were written and no
`fix_commit` stamp is owed for this package. `tests/expected-counts.json`
needs three floor rows (reported to the lead, not written here);
`CHECKSUMS.sha256` is the lead's to regenerate at landing. No commits, no
pushes, no ledger rows, no spec `Status:` edits.

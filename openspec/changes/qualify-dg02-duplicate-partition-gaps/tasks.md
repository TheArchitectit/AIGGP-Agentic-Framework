# Tasks

All behavioral work is complete; see [evidence.md](evidence.md) for the class
inventory, exact commands, node IDs, red-first outputs, digests, gates and
per-class dispositions, and [evidence-nodes.txt](evidence-nodes.txt) for the
cited-node selection run (17 node IDs). No ledger rows, no spec `Status:`
edits, no commits.

## 1. Inventory the partition invariants the membership/counting controls do not assert

- [x] 1.1 Read `fleet-manager/fleet_manager/reconcile_values.py` and
  `reconcile.py`; enumerate the candidate/deferred/changes partition
  invariants the existing controls do NOT assert and name each corruption
  class with a concrete input shape. **Eleven classes in four families named**
  (evidence.md "Inventory"): duplicates within a list (D1–D4), cross-list
  leakage (L1–L3), counting mismatches (C1–C2), ordering mismatches (O1–O3),
  plus the partition **producer** seam (S1–S2) the value boundary cannot
  cover alone. The `(A, A)` + `(A, B)` repro is class L3 — one shape of one
  family, not the whole class. What the existing controls do assert is also
  recorded verbatim (the kept-tuple comparison and the task-1.5 multiplicity
  accounting) so the boundary of the claim is exact.

## 2. One behavioral negative control per named class

- [x] 2.1 `fleet-manager/tests/test_reconcile_partition_v1.py` (14 controls,
  real constructor calls, no mocks; the ownership suite's style). Each control
  builds its corrupt shape from real fixture values, asserts the refusal by
  name, and asserts the clean model still constructs and serializes
  unchanged. **Red-first: 5 failed, 9 passed** against unmodified HEAD
  (`git stash push fleet-manager/fleet_manager/reconcile_values.py
  fleet-manager/fleet_manager/reconcile.py`), reproducing the accepted
  corruptions: D1, D2 (duplicate candidates accepted whenever the duplicated
  outcomes made the accounting count out), O2 (deferrals out of candidate
  order), S1 (the splitter returned one change both submitted and deferred),
  S2 (the factory over a two-same-host-drains state died in the wrong check
  or returned a duplicated batch).
- [x] 2.2 **Three red-first fixes landed** and logged with
  `fix_commit: "pending"` (lead stamps):
  `FAIL-a1fb4367` (the value boundary now refuses a repeated candidate —
  "each candidate appears exactly once"), `FAIL-0254c5e2` (deferrals are
  listed in candidate order, symmetric with the submitted half),
  `FAIL-3d3a5f8f` (`bound_candidates` refuses a repeated candidate by name
  with the offending index before any split). Fixes are purely additive and
  sit after the existing checks, so **every pre-existing refusal keeps its
  exact message** (the task-1.5 repro guard and the ordering pin are
  untouched). Green: 14 passed. The nine-fixture full-document replay digest
  is unchanged: `c02e48a30847384e7a6d99d696e642587d9905e14ed9d9affb90c77d89777cb9`
  (9 documents, 10673 bytes) — no factory output moved.

## 3. Decide the normative wording

- [x] 3.1 **Decision: the requirement text must name the partition
  invariants.** The published sentence ("each candidate appears exactly once,
  as submitted or as deferred") is ambiguous between occurrence and identity
  readings — the exact ambiguity the duplicate class exploits — and names no
  outcome order. A `## MODIFIED Requirements` delta for `fleet-003-02` is
  drafted in [specs/fleet-manager-reconciliation/spec.md](specs/fleet-manager-reconciliation/spec.md)
  (exact partition: each candidate proposed once; the two disjoint halves;
  neither half carries a stranger; both halves in candidate order; scenarios
  for the double proposal and the out-of-order outcome). `skip_specs` flipped
  off. `openspec validate --all --strict`: 100 passed, 0 failed. The
  candidates' ABSOLUTE batch order (class O3) is deliberately **not** named
  here: that wording belongs to `fleet-003-01`'s "an order that is not a total
  order" scenario, which the sibling active change
  (`qualify-dg02-reconciliation-proof-gaps`) owns — routed to the lead.

## 4. Close only what named tests demonstrate

- [x] 4.1 Per-class closure (evidence.md "Closure and residuals"): **13 of 14
  named classes PROVABLE-and-proven** at the cited node IDs; **O3 is
  PROVABLE-but-gap-remains** (decided boundary pinned by `test_o3_…`, the
  wording question routed); **UNPROVABLE**: none of the classes is
  historical — the family's sealed conjuncts are recorded verbatim and none
  of them is claimed closed here (evidence.md "Historical evidence
  assessment"). No aggregate score is claimed as closure.
- [x] 4.2 Residuals listed explicitly (evidence.md "Closure and residuals"):
  (a) O3's unnamed batch total order, (b) the state-model question — a
  desired-state document may carry two same-host draining drains and nothing
  in the model refuses it (the partition seams now fail closed naming the
  duplicate; whether the model should refuse two active drains per host or
  the engine should emit one completion per host is a design decision routed
  with the probe evidence), (c) historical behavior is not claimed.

## Verification receipts

See [evidence.md](evidence.md) for exact commands, node IDs, red-first output,
file SHA-256 values, gate results and per-class error strings. Summary:

```text
git stash push fleet-manager/fleet_manager/reconcile{,_values}.py   (red-first)
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests/test_reconcile_partition_v1.py -q
                                                                  5 failed, 9 passed (red)
… fixes land …
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests/test_reconcile_partition_v1.py -q
                                                                           14 passed
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
                                                              504 passed, 622 subtests
PYTHONPATH=.:tests python3 -m pytest tests -p no:cacheprovider -q
                                             2495 passed, 1 skipped, 248 subtests (291s)
PYTHONPATH=.:fleet-manager python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
                                                                            17 passed
nine-fixture full-document replay digest                          c02e48a3… (unchanged)
openspec validate --all --strict                                    100 passed, 0 failed
```

Three failure-registry entries carry `fix_commit: "pending"` (lead stamps).
`CHECKSUMS.sha256` needs no regeneration (the manifest covers `scripts/` +
`hub/` only; `gen-checksums.py verify`: 173 checksums, VERIFY OK).
`tests/expected-counts.json` is untouched — its floors cover the root `tests/`
tree only, and this package's suites live in `fleet-manager/tests/` (whose
convention is the in-suite/selection-run record; no floor row applies).
File sizes: `reconcile_values.py` 292 lines (under the 300 soft limit),
`reconcile.py` 475 (pre-existing soft-over, well under the 500 hard limit),
`test_reconcile_partition_v1.py` 321 (test limit 600).
Routed items (O3 wording, the state-model design question, the registry
pattern-polarity note, the stale published identity wording owned by the
sibling change) are listed at the end of evidence.md. No commits, no pushes,
no ledger rows, no spec `Status:` edits.

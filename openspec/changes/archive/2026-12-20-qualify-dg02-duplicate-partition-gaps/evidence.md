# Evidence — duplicate/partition integrity qualification (2026-12-05)

Working head `ba69bc3` (`ba69bc3140fd3f8aef767d148e3b95039e7fc14c`) plus the
uncommitted qualification delta. Python 3.14.10, pytest, no mocks. Runs at
2026-12-05T08:4x–09:1xZ. This record qualifies the candidate/deferred/changes
partition classes named below and **proposes no ledger transition** — the lead
performs any ceremony after independent acceptance. No spec `Status:` line,
`openspec/state-ledger.jsonl`, or other change package was touched.

Write scope (per the brief): this package directory; the family's test file
`fleet-manager/tests/test_reconcile_partition_v1.py`; and the minimal forced
fixes in the family's two implementation files
(`fleet-manager/fleet_manager/reconcile_values.py`,
`fleet-manager/fleet_manager/reconcile.py`) — 12 added lines, red-first,
logged with `fix_commit: "pending"`. Nothing else was written.

This package is DG-02 task 1.5's durable follow-up tracker, not a row-closure
package (CAMPAIGN-TRIAGE-2026-12-04 queue item 8). It closes corruption
classes; it closes no rows.

## Inventory (task 1) — what the controls assert, and what they do not

### What the existing controls assert (verbatim)

`fleet_manager/reconcile_values.py::Reconciliation.__post_init__` carries two
partition checks (plus type/shape, drift-order and identity checks that are
not partition checks):

```python
        deferred_changes = {item.change for item in self.deferred}
        kept = tuple(
            change for change in self.candidates if change not in deferred_changes
        )
        if kept != self.changes:
            raise ReconcileError("reconciliation.changes: must be the candidates that were not deferred, in candidate order")
        accounted = Counter(self.changes)
        accounted.update(item.change for item in self.deferred)
        if Counter(self.candidates) != accounted:
            raise ReconcileError("reconciliation.candidates: every candidate is either submitted or deferred, never both and never neither")
```

That is **membership** (the kept-tuple comparison: `changes` must equal the
candidates minus every change value appearing anywhere in `deferred`, in
candidate order) and **counting** (the multiplicity identity
`Counter(candidates) == Counter(changes) + Counter(deferred.change)` — the
task-1.5 fix). The reconcile-proof qualification scoped its claim exactly this
way (verbatim from
[qualify-dg02-reconciliation-proof-gaps/evidence.md](../qualify-dg02-reconciliation-proof-gaps/evidence.md)):
"The fix is limited to candidate membership/counting; it does not alter halt
identity, silent-host policy, or historical sealed audit entries." and "the
ownership fix deliberately does not claim to repair arbitrary
duplicate/partition corruption."

### Named corruption classes

Each class is named with its concrete input shape at the public boundary.
`A`, `B`, `M` are distinct real `Change` values taken from the
`bounded-by-host-mutations` fixture's actual output; `r`, `s` are non-empty
reasons. "Pre-fix" is the unmodified `ba69bc3` behavior (probe and red run
below). "Now" is the behavior this delta lands.

| Id | Family | Shape | Pre-fix | Now |
|---|---|---|---|---|
| D1 | duplicates within a list | `candidates=(A,A)`, `changes=(A,A)`, `deferred=()` — the same work submitted twice (double apply) | **ACCEPTED** | refused `reconciliation.candidates` |
| D2 | duplicates within a list | `candidates=(A,A)`, `changes=()`, `deferred=(A:r,A:s)` — the same work deferred twice, contradictory reasons (or the same reason twice) | **ACCEPTED** | refused `reconciliation.candidates` |
| D3 | duplicates within a list | `candidates=(A,A)`, `changes=(A,)`, `deferred=(A:r)` — one change both submitted and deferred ("never both" broken) | refused (`reconciliation.changes`) | refused (`reconciliation.changes`) |
| D4 | duplicates within a list | one candidate producing two outcomes: `changes=(A,A)` or `deferred=(A:r,A:s)` | refused (`reconciliation.changes` / `reconciliation.candidates`) | refused (unchanged) |
| L1 | cross-list leakage | `changes=(A,)`, `deferred=(A:r)` for one candidate `A` | refused (`reconciliation.changes`) | refused (unchanged) |
| L2 | cross-list leakage | an outcome carrying a change that is not a candidate (in `changes`, or beside a real deferral) | refused (`reconciliation.changes` / `reconciliation.candidates`) | refused (unchanged) |
| L3 | cross-list leakage | the task-1.5 masking shape: `candidates=(A,A)`, `deferred=(A:r,B:s)` with `B` a stranger | refused (`reconciliation.candidates`) | refused (unchanged) |
| C1 | counting mismatch | a proposed occurrence accounted in neither outcome: `candidates=(A,B)`, `changes=(A,)`, `deferred=()` | refused (`reconciliation.changes`) | refused (unchanged) |
| C2 | counting mismatch | an outcome occurrence invented: `deferred=(B:r,B:s)` for one `B`, or `changes=(A,B,B)` | refused (`reconciliation.candidates` / `reconciliation.changes`) | refused (unchanged) |
| O1 | ordering mismatch | `changes` reordered against candidate order | refused (`reconciliation.changes`) | refused (unchanged) |
| O2 | ordering mismatch | `deferred` out of candidate order — alone (halted batch reversed) or crossing the kept changes | **ACCEPTED** | refused `reconciliation.deferred` |
| O3 | ordering mismatch | the candidates' ABSOLUTE order (the batch's documented total order) reversed with the outcomes kept consistent | **ACCEPTED** | **ACCEPTED (decided boundary)** — see task 3 |
| S1 | partition producer | `bound_candidates(state, [A, A, B])` — the splitter returned `A` submitted AND `A` deferred | **ACCEPTED (corrupt split)** | refused `bound_candidates.candidates[i]` |
| S2 | partition producer | `reconcile()` over a state document with two same-host `draining` drains: duplicate `complete_drain` candidates | accepted (halted / `max_drains>=2`) or died in the wrong check (default caps) | refused naming the duplicate at the splitter |

Inventory boundaries (named so the claim stays exact): this family is the
three-list partition of `candidates`/`changes`/`deferred`. Drift↔candidate
cross-consistency and the identity digest's coverage are NOT in it — the
reconciliation id digests exactly the base revision, observations, limits and
halt state (fleet-003-01's own wording, corrected in the sibling change's
delta), so a partition-consistent edit keeps the id BY DESIGN; the boundary's
job here is that the three lists agree with each other.

## Red-first — the accepted corruptions before any change

Discovery probe (18 shapes at the public constructor, before any edit) — the
ACCEPTED rows are the defect class; every other shape was already refused
(the REFUSED rows below became the pin controls):

```text
ok  clean-reconstruct: ACCEPTED
ok  DUP-C-submitted: candidates=(A,A) changes=(A,A) deferred=(): ACCEPTED
ok  DUP-D-deferred: candidates=(A,A) changes=() deferred=(A:r1,A:r2): ACCEPTED
ok  DUP-D-same-reason: candidates=(A,A) changes=() deferred=(A:r,A:r): ACCEPTED
ok  DUP-split: candidates=(A,A) changes=(A,) deferred=(A:r): REFUSED (reconciliation.changes: …)
ok  DUP-S-only: candidates=(A,) changes=(A,A) deferred=(): REFUSED (reconciliation.changes: …)
ok  DUP-D-only: candidates=(A,) changes=() deferred=(A:r,A:r): REFUSED (reconciliation.candidates: …)
ok  LEAK-both: change submitted AND deferred: REFUSED (reconciliation.changes: …)
ok  LEAK-S-extra: change in changes, not a candidate: REFUSED (reconciliation.changes: …)
ok  LEAK-D-extra: change in deferred, not a candidate: REFUSED (reconciliation.changes: …)
ok  LEAK-C-missing: candidate in neither list: REFUSED (reconciliation.changes: …)
ok  COUNT-short-changes: two candidates, one submitted: REFUSED (reconciliation.changes: …)
ok  COUNT-long-changes: one candidate, two submitted: REFUSED (reconciliation.changes: …)
ok  COUNT-long-deferred: one candidate, two deferrals: REFUSED (reconciliation.candidates: …)
ok  ORDER-S: submitted out of candidate order: REFUSED (reconciliation.changes: …)
ok  ORDER-D: deferred out of candidate order: ACCEPTED
ok  ORDER-C: candidates in reverse canonical order: ACCEPTED
```

Producer probe (before any edit):

```text
bound_candidates([a,a,b]) -> submitted: ['ci-host-a'] deferred: [('ci-host-a', 'pool phase1-linux disruption budget (1) is used by this batch'), ('ucs04', 'pool phase1-linux disruption budget (1) is used by this batch')]
two-drain DesiredState constructed: drains = [('ci-host-a', DRAINING), ('ci-host-a', DRAINING)]
reconcile(default limits): REFUSED (reconciliation.changes: must be the candidates that were not deferred, in candidate order)
reconcile(max_drains=2): REFUSED (reconciliation.changes: must be the candidates that were not deferred, in candidate order)
reconcile(halted): candidates=['ci-host-a', 'ci-host-a'] changes=[] deferred=[('ci-host-a', 'the reconciler is halted; …'), ('ci-host-a', 'the reconciler is halted; …')]
```

`bound_candidates([a,a,b])` splits `a` into BOTH outcomes, and the halted
factory path returns a value whose candidates and deferrals carry the same
change twice — the corruption is reachable through the public API from a
constructible state document, not only by hand-built values.

Formal red-first run (the fixes stashed away, exactly as the exemplar packages
record their red runs):

```text
$ git stash push -m "dq02-red-first" fleet-manager/fleet_manager/reconcile_values.py fleet-manager/fleet_manager/reconcile.py
$ PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests/test_reconcile_partition_v1.py -q
5 failed, 9 passed in 0.07s

FAILED fleet-manager/tests/test_reconcile_partition_v1.py::test_d1_a_change_cannot_be_submitted_twice_in_one_batch
FAILED fleet-manager/tests/test_reconcile_partition_v1.py::test_d2_a_change_cannot_be_deferred_twice_in_one_batch
FAILED fleet-manager/tests/test_reconcile_partition_v1.py::test_o2_deferrals_out_of_candidate_order_are_refused
FAILED fleet-manager/tests/test_reconcile_partition_v1.py::test_s1_the_batch_splitter_refuses_a_duplicate_candidate_by_name
FAILED fleet-manager/tests/test_reconcile_partition_v1.py::test_s2_a_state_with_two_active_drains_never_yields_a_duplicated_batch
```

Red reasons (verbatim `E` lines):

```text
E  AssertionError: corrupt partition was accepted (['candidates', 'changes', 'deferred'])   (D1, D2)
E  AssertionError: corrupt partition was accepted (['deferred'])                            (O2, reversed deferrals)
E  AssertionError: the splitter accepted a duplicated candidate                             (S1)
E  AssertionError: ReconcileError('reconciliation.changes: must be the candidates that were not deferred, in candidate order')
E  assert 'bound_candidates.candidates' in 'reconciliation.changes: …'                      (S2, default caps — the
                                                                                             misleading pre-fix death)
```

The 9 pre-fix passes are the pin controls (D3, D4, L1, L2, L3, C1, C2, O1)
and the O3 decided-boundary control: those corruptions were already refused
(or, for O3, already accepted by decision) and the tests pin that behavior.

## Fixes landed (each logged to the failure registry, `fix_commit: "pending"`)

All three fixes are purely additive and sit AFTER the existing checks, so
every pre-existing refusal keeps its exact message — the task-1.5 repro guard
(`test_duplicate_candidate_cannot_hide_unlisted_deferred_change`) and the
existing ordering pin are byte-for-byte unaffected.

| Registry id | Class | Fix |
|---|---|---|
| `FAIL-a1fb4367` | D1, D2 | `reconcile_values.py::Reconciliation.__post_init__`: `if len(set(self.candidates)) != len(self.candidates): raise ReconcileError("reconciliation.candidates: the same change is proposed twice (each candidate appears exactly once, as submitted or as deferred)")` — the candidate list itself must be duplicate-free, closing the identity reading of fleet-003-02's "each candidate appears exactly once". |
| `FAIL-0254c5e2` | O2 | `reconcile_values.py::Reconciliation.__post_init__`: the deferral list must equal the deferred candidates in candidate order — `raise ReconcileError("reconciliation.deferred: must be listed in candidate order (a diff whose order depends on iteration makes a fixture useless)")` — symmetric with the submitted half's existing pin. |
| `FAIL-3d3a5f8f` | S1, S2 | `reconcile.py::_validated_candidates`: a repeated candidate is refused by name with its index — `bound_candidates.candidates[1]: duplicates candidates[0] (one batch proposes each change once)` — before any split, so the splitter can never return one change in both outcomes. |

Diff size: 12 added lines in production code (5 in `reconcile_values.py`,
7 in `reconcile.py` including the `seen` map), 0 removed.

## Per-class evidence (task 2)

Node IDs below are exact pytest node ids; the full cited set is
[evidence-nodes.txt](evidence-nodes.txt) (17 nodes) and its selection run is
in the receipts. Every control builds its corrupt shape from real fixture
values through the public constructors and asserts BOTH the named refusal and
the clean model (`_clean()` reconstructs the factory result and compares the
full document).

### D1 — duplicate candidates, both submitted
`test_reconcile_partition_v1.py::test_d1_a_change_cannot_be_submitted_twice_in_one_batch`
`candidates=(A,A), changes=(A,A)`. Before: accepted (the accounting counts
out). Now: refused naming `reconciliation.candidates`. This is the double-apply
hazard — the same destructive change proposed twice in one batch.

### D2 — duplicate candidates, both deferred
`…::test_d2_a_change_cannot_be_deferred_twice_in_one_batch` —
`candidates=(A,A)` with two deferrals, tested with two different reasons
(contradictory records) and with one repeated reason. Before: accepted. Now:
refused naming `reconciliation.candidates`.

### D3 — duplicated candidate split across both outcomes
`…::test_d3_a_duplicated_candidate_cannot_be_split_across_both_outcomes` —
`candidates=(A,A), changes=(A,), deferred=(A:r)`. The same change submitted
once and deferred once violates "never both and never neither". Already
refused before this change (kept-tuple comparison, naming
`reconciliation.changes`); pinned.

### D4 — one candidate duplicating an outcome alone
`…::test_d4_one_candidate_cannot_duplicate_an_outcome_on_its_own` —
`changes=(A,A)` (refused naming `reconciliation.changes`) and
`deferred=(A:r,A:s)` (refused naming `reconciliation.candidates`). Pinned.

### L1 — one change both submitted and deferred
`…::test_l1_a_change_cannot_be_both_submitted_and_deferred` —
`candidates=(A,), changes=(A,), deferred=(A:r)`. Refused
(`reconciliation.changes`); pinned.

### L2 — an outcome change that is not a candidate
`…::test_l2_an_outcome_cannot_carry_a_change_that_is_not_a_candidate` — a
stranger in `changes` (refused `reconciliation.changes`) and a stranger beside
a real deferral (refused `reconciliation.candidates`). Pinned.

### L3 — the task-1.5 masking shape
`…::test_l3_the_task_1_5_masking_shape_stays_refused` — the worked repro
`candidates=(first, first)` + `deferred=(first, second)` with `second` a
stranger, refused naming `reconciliation.candidates`. The general shape is
pinned here; the specific repro stays guarded by
`test_reconcile_ownership_v1.py::test_duplicate_candidate_cannot_hide_unlisted_deferred_change`
(cited in the selection run).

### C1 — a proposed occurrence vanishing from both outcomes
`…::test_c1_a_proposed_occurrence_cannot_vanish_from_both_outcomes` —
`candidates=(A,B), changes=(A,), deferred=()`. Refused
(`reconciliation.changes`); pinned.

### C2 — an outcome occurrence invented
`…::test_c2_an_outcome_occurrence_cannot_be_invented` — `deferred=(B:r,B:s)`
for one `B` (refused `reconciliation.candidates`) and `changes=(A,B,B)`
(refused `reconciliation.changes`). Pinned.

### O1 — submitted changes out of candidate order
`…::test_o1_submitted_changes_out_of_candidate_order_are_refused` —
`candidates=(A,B), changes=(B,A)`. Refused (`reconciliation.changes`); pinned.

### O2 — deferrals out of candidate order
`…::test_o2_deferrals_out_of_candidate_order_are_refused` — two shapes: the
halted fixture with its deferral list reversed (all three candidates deferred),
and a mixed batch whose deferrals cross the kept changes. Before: both
accepted (a value whose document no reconciler emits). Now: refused naming
`reconciliation.deferred`. **Red-first fix (`FAIL-0254c5e2`).**

### O3 — outcomes pinned to the candidates, not to their absolute order
`…::test_o3_outcomes_are_pinned_to_the_candidates_not_to_their_absolute_order`
— the decided boundary (task 3): a consistently reordered value (candidates,
deferrals both reversed together) is internally consistent and accepted, and
the test asserts that plus the visible document difference. The candidates'
absolute order — `_CANDIDATE_ORDER`'s documented batch total order — is the
diff engine's submission policy ("One total order for the whole batch … the
documented order is also the order work is submitted in", `reconcile.py`), not
a partition invariant the requirement names. Disposition: PROVABLE-but-gap-
remains; the wording question is routed (the naming home is fleet-003-01's
"an order that is not a total order" scenario, owned by the sibling active
change's delta).

### S1 — the batch splitter fed a duplicate candidate
`…::test_s1_the_batch_splitter_refuses_a_duplicate_candidate_by_name` —
`bound_candidates(state, [first, first, second])`. Before: returned `first`
submitted AND `first` deferred — a partition that violates the invariant at
the seam that produces it. Now: refused by name with the offending index
(`bound_candidates.candidates[1]: duplicates candidates[0]`). The clean split
(`[first, second]` → one submitted, one deferred on the pool budget) is
asserted in the same control. **Red-first fix (`FAIL-3d3a5f8f`).**

### S2 — factory reachability: two same-host active drains
`…::test_s2_a_state_with_two_active_drains_never_yields_a_duplicated_batch` —
a desired-state document carrying two `draining` drains for one host is
constructible (`DesiredState.__post_init__` only checks that the drain's host
exists; the transitions refuse a second drain but documents bypass them), and
the drain loop then proposes the same `complete_drain` per drain record. The
control drives `reconcile()` in all three postures (default caps,
`max_drains=2`, halted) and asserts the batch fails closed naming the
duplicate — never a double submission, never a double deferral, and never the
pre-fix death in the wrong check ("reconciliation.changes: must be the
candidates that were not deferred") with its misleading message. The clean
single-drain fixture still reconciles end to end. **Red-first fix
(`FAIL-3d3a5f8f`).** The root cause above the seam is routed (residual b).

## Normative wording decision (task 3)

**Decision: `fleet-manager-reconciliation`'s requirement text must name the
partition invariants; the current text does not suffice.** Two reasons:

1. "each candidate appears exactly once, as submitted or as deferred" is
   ambiguous between an occurrence reading (each list slot is accounted) and
   an identity reading (each change is proposed once). D1/D2 satisfy the
   occurrence reading while double-counting one change — the exact ambiguity
   the task-1.5 class exploited. The delta states the identity reading
   ("Each candidate is one change and is proposed once in the batch").
2. The outcome order is named nowhere for the deferral half. O2's refusal is
   only defensible once "the submitted changes and the deferrals appear in
   the batch's candidate order" is normative.

The delta is drafted as `## MODIFIED Requirements` for `fleet-003-02` in
[specs/fleet-manager-reconciliation/spec.md](specs/fleet-manager-reconciliation/spec.md):
the caps/budget/halt text is restated unchanged; the partition paragraph names
the exact partition (once in the batch; the two disjoint halves; never both,
never neither; no stranger; candidate order); the "every candidate accounted
for" scenario is tightened accordingly and two scenarios are added ("the same
change proposed twice", "outcomes out of candidate order"). `skip_specs` is
flipped off. `openspec validate --all --strict`: **100 passed, 0 failed**.

What the delta deliberately does NOT name: the candidates' absolute batch
order (O3). That is fleet-003-01's order scenario, which the sibling active
change's delta owns — naming it here would collide with an active change's
authoritative draft. Routed.

## Closure and residuals (task 4)

Closure is per named class, at cited node IDs, at head `ba69bc3` + this delta.
No aggregate score is claimed.

| Class | Disposition | Closes at |
|---|---|---|
| D1, D2 | **PROVABLE-and-proven** (red-first fix) | `test_d1_…`, `test_d2_…` |
| D3, D4 | **PROVABLE-and-proven** (already enforced; pinned) | `test_d3_…`, `test_d4_…` |
| L1, L2, L3 | **PROVABLE-and-proven** (already enforced; pinned) | `test_l1_…`, `test_l2_…`, `test_l3_…` |
| C1, C2 | **PROVABLE-and-proven** (already enforced; pinned) | `test_c1_…`, `test_c2_…` |
| O1 | **PROVABLE-and-proven** (already enforced; pinned) | `test_o1_…` |
| O2 | **PROVABLE-and-proven** (red-first fix) | `test_o2_…` |
| O3 | **PROVABLE-but-gap-remains** | `test_o3_…` pins the decided boundary; the gap is the unnamed batch total order (routed) |
| S1, S2 | **PROVABLE-and-proven** (red-first fix) | `test_s1_…`, `test_s2_…` |
| **UNPROVABLE** | none of the named classes is historical | — |

Explicit residuals (non-empty only where evidence genuinely stops):

- **(a) O3 — the batch's absolute candidate order is not enforced at the
  value boundary.** Decided: it is the diff engine's documented submission
  policy, not a partition invariant; the boundary pins both outcome lists to
  the candidate order it is given. If the requirement text is to name the
  total order, the wording belongs in fleet-003-01's "an order that is not a
  total order" scenario (sibling change's delta) and the follow-up is a small
  boundary check plus flipping `test_o3_…` to a refusal control.
- **(b) The state-model root cause of S2.** A desired-state document may
  carry two (or more) non-ended drains for one host — nothing in
  `DesiredState` refuses it; only the transitions do. The partition seams now
  fail closed naming the duplicate, but the honest upstream fix is a design
  call between: the model refusing two active drains per host (domain family);
  the drain loop emitting one `complete_drain` per host (the change's subject
  is the host and `with_drain_complete` ends every `draining` drain of that
  host, so one completion resolves both records); or keeping the seams'
  refusal (what this delta lands). The probe evidence above covers all three
  postures. Routed with a recommendation (model-level uniqueness) and NOT
  fixed here.
- **(c) Historical behavior is not claimed.** Whether any historical run or
  state document ever carried a duplicated batch is history and is not
  asserted by any test here.

## File digests (SHA-256) and sizes

```text
a748857aa592748803e6946fd2324089d3cd21c1335c374a43aaba6126f4f45e  fleet-manager/fleet_manager/reconcile_values.py   (292 lines)
2fa7ccf2cc6aa1384b2a4648357c2263970bdf09197c176f89f5928cd1a92fa3  fleet-manager/fleet_manager/reconcile.py          (475 lines)
c162a6f15cb3f256d9facdb86d19419913dcb3479ec5b55203a343945a71dcd1  fleet-manager/tests/test_reconcile_partition_v1.py (321 lines)
42c0c44ac1623723a499f4e7a242fc9e803addecd9434984e99cd5d33ce36943  openspec/changes/qualify-dg02-duplicate-partition-gaps/specs/fleet-manager-reconciliation/spec.md
```

File sizes: `reconcile_values.py` 292 lines — under the 300 soft limit;
`reconcile.py` 475 — soft-over pre-existing (468 before this delta), well
under the 500 hard limit; `test_reconcile_partition_v1.py` 321 — test limit
600. The regression size gate reports 0 over hard limit.

## Historical evidence assessment (constraint 1)

This package claims no history and closes no rows. The family's four sealed
rows (DG02-U-157..160 in
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl))
carry `"citation": ""` and each carries the verbatim conjunct **"No accepted
requirement-specific closure bundle and expected digest linked to the
original empty citation"** (plus its qualification conjunct: "Normative halt
identity wording and mutable constructor ownership require qualification" /
"Mutable public result-constructor deferred-list ownership requires
qualification" / "Silent draining host with no observation requires an
explicit safety decision and no-mutation control" / "Full-document replay is
separate from four hand-pinned fixture result fields"). Those conjuncts
belong to the 2026-12-04 acceptance ceremony's chain (sealed bundle,
independent acceptance, ledger rows landed) — this package neither re-opens
nor re-closes them, and no new test is offered as history. The classes named
here are qualified against the live model at `ba69bc3` + this delta only.

## Verification receipts

```text
# red-first (fixes stashed)
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests/test_reconcile_partition_v1.py -q
                                                                           5 failed, 9 passed

# qualification suite (this package), after the fixes
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests/test_reconcile_partition_v1.py -q
                                                                           14 passed

# cited-node selection run (evidence-nodes.txt, 17 nodes)
PYTHONPATH=.:fleet-manager python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
                                                                           17 passed

# full suites
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
                                                              504 passed, 622 subtests (11.8s)
PYTHONPATH=.:tests python3 -m pytest tests -p no:cacheprovider -q
                                             2495 passed, 1 skipped, 248 subtests (291s)
                                             (the skip is the rule-enforcement suite's
                                              named parser NOT_RUN)

# nine-fixture full-document replay digest (task-1.4 command, unchanged)
python3 -c "…canonical=json.dumps(documents,sort_keys=True,separators=(',',':'))…"
9
10673
c02e48a30847384e7a6d99d696e642587d9905e14ed9d9affb90c77d89777cb9

# gates over the delta
python3 scripts/regression_check.py --all --pre-commit            rc 0 (0 over hard limit;
                                                                   8 pre-existing oversize,
                                                                   70 over soft — warnings)
python3 scripts/game_regression.py --all --pre-commit             rc 0 (5 issues: 3 are this
                                                                   delta's rewrite-tripwire
                                                                   patterns matching the fixed
                                                                   block's own lines in the
                                                                   whole-tree report, 2 are the
                                                                   pre-existing hub/coherence_view.py
                                                                   matches — see routed 4)
node scripts/guardrails-scan.mjs                                  rc 0 (72 warnings, non-blocking;
                                                                   pattern scan clean; +1 vs the
                                                                   hub run: the same PREVENT-024
                                                                   false positive the ownership
                                                                   suite carries on its
                                                                   test_reconcile_v1 import line)
bash scripts/silent-success-scan.sh                               rc 0
node scripts/schema-health-check.mjs                              rc 2 (SKIPPED — no database
                                                                   configured; named NOT_RUN)
node scripts/semantic-scan.mjs                                    rc 1 FAIL-CLOSED ("evaluated
                                                                   NOTHING — this is a tooling
                                                                   error, not a clean scan")
DEVGATE_SEMANTIC_REQUIRED=0 node scripts/semantic-scan.mjs        rc 0 (explicit SKIP — evaluated
                                                                   NONE)
python3 scripts/failure_registry_check.py                         rc 0 (116 merged entries,
                                                                   0 errors — +3 this delta)
python3 tests/gen_floors.py                                       OK — 188 suites, 2496 tests,
                                                                   floors hold (expected-counts.json
                                                                   untouched; it covers root tests/
                                                                   only)
python3 scripts/gen-checksums.py verify                           173 checksums, VERIFY OK
                                                                   (no regeneration needed: the
                                                                   manifest covers scripts/ + hub/
                                                                   only)
openspec validate --all --strict                                  100 passed, 0 failed
python3 scripts/spec_traceability.py                              281/329 requirements covered
                                                                   (advisory; 48 uncovered —
                                                                   unchanged posture)
python3 scripts/spec_index.py --check                             regenerated with --write after
                                                                   this file (routed 6)
```

## Routed to the lead (outside this package's write scope)

1. **Stamp 3 `fix_commit: "pending"` entries** (table above) with the landing
   commit SHA: `FAIL-a1fb4367`, `FAIL-0254c5e2`, `FAIL-3d3a5f8f`.
2. **O3 wording (residual a)**: decide whether fleet-003-01's "an order that
   is not a total order" scenario (owned by
   `qualify-dg02-reconciliation-proof-gaps`'s delta) should also name the
   batch's candidate order. If yes: a follow-up here flips `test_o3_…` to a
   refusal control and adds the boundary check (the sort key would move into
   the value module or be shared).
3. **State-model design question (residual b)**: two same-host `draining`
   drains are constructible in a desired-state document. Decide model-level
   uniqueness (`DesiredState` refusing two non-ended drains per host —
   domain family), engine-level one-completion-per-host, or keep the seams'
   fail-closed refusal (landed here). The S2 control documents the landed
   posture and would deliberately change with either alternative.
4. **Registry pattern polarity**: a missing-guard defect has no bug-text
   signature. The three entries carry single-line **rewrite-tripwires** on the
   validation block; the blocking gate (`check_added_against_registry`)
   scans ADDED lines only — "legitimate code is never flagged — only new
   introductions" — so the fixed block's lines are context there and only a
   diff re-adding them trips the hard gate. `game_regression`'s whole-tree
   report lists 3 standing matches beside the 2 pre-existing
   `hub/coherence_view.py` ones (report-only, rc 0). If standing matches are
   unwanted, the registry family needs a convention for guard-only entries
   (the registry already carries three empty-pattern entries:
   `FAIL-508da106`, `FAIL-2f2849c7`, `FAIL-d2c32d9d`).
5. **Stale published spec wording (doc-truth, sibling-owned)**: the published
   `fleet-manager-reconciliation` fleet-003-01 body still says "a digest of
   exactly its base revision, the observations and the convergence limits" —
   omitting the halted state, which its own scenario and the sibling change's
   delta both include. Not touched here (that change owns the wording);
   flagged so the archive ceremony picks it up alongside this delta.
6. **`openspec/INDEX.md`** regenerated (`python3 scripts/spec_index.py
   --write`, then `--check` OK) for this package's delta and evidence links —
   commits with the changes.

No ledger rows, no spec `Status:` edits, no commits, no pushes.

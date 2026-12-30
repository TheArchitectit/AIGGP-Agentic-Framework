# Design — merge discipline for agent-written work

## Why it failed

The workflow already had every part: claims, sessions, gates, independent
review, finish-work. What it lacked was a **forcing function** that made
unlanded work visible and unacceptable. Work that did not land became
"preserved" and "documented", and the documentation grew until it was the
product. The fix is not more process: it is three obligations (a home, a board
row, a landing) and two hygiene rules (gates once at the tip, tips stay
clonable).

## Mechanism

1. **Registration is the home-maker.** `slice_partitions.py register` publishes a
   follow-up partition from a small manifest (id, slice, change, requirements,
   tasks, title) through the same validators first registration uses, as an
   ordinary commit on the claimant's route. The rule "records go on a claimed
   work branch" keeps holding: the registration commit rides the lead's
   coordination step and the follow-up work rides the new claim. This removes
   the false dilemma that produced the blocking notes.

2. **The board is generated.** `collaboration.py board --open` renders one row
   per body from the ledger's claim/session events plus a body index file the
   tooling owns (`openspec/slices/merge-board.jsonl`). Rows move
   `open-defect → routed → in-review → landed` mechanically; a body cannot be
   "done" without a landing SHA.

3. **Parallel sessions land through one route.** The existing `session-*` trace
   already records workers, tasks and completed revisions. The addition is
   strictness: `check-in` names the sessions it carries, and `accept` keeps its
   containment check (completed session revisions must be ancestors of the
   accepted revision).

4. **Gates once.** The wrapped pair is pinned to the landing tip by the wrapper's
   own HEAD stamp. The board row stores the quoted lines and the SHA they ran
   at; any other run is context, not evidence.

5. **Recovery refs.** `retire-work.sh` gains `--preserve <namespace>` and the
   recovery check (`check-work-branches.py --recover`) reports any body reachable
   only by a raw SHA. Deletion without a preserved tip is refused.

## Trade-offs

- A generated board adds one data file to the tree. It replaces scattered prose
  and is cheap to diff; the alternative (prose handoffs) is what failed.
- Registration can create partitions quickly. The validators (disjoint owners,
  acyclic dependencies, known tasks) and the independent review keep a partition
  from being a dumping ground; a follow-up partition names the same requirement
  its parent owned, so scope cannot drift silently.
- "Gates once" means drafts are not gated. That is intended: drafts are not
  evidence, and the landing tip is the only revision the claim is about.

## Compatibility

- No change to `refs/claims/ledger` semantics, gate definitions or the release
  cadence.
- `collab-claim-01`, `collab-sessions-01` and the finish/retire contracts keep
  their meaning; the new requirements tighten what counts as an end state.

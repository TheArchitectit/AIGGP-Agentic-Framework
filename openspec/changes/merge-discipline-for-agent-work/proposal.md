# Proposal — merge discipline for agent-written work

## Problem (measured, 2026-12-30)

An agent-operated repository produced work faster than it merged it. At the end
of the window the repository held seven unlanded tips (15–100 commits each),
three stashed WIP bodies (one 1,675 lines), a dozen shelf patches and three
orphan lines, while only three branches had landed. The symptoms, measured on
the tree:

- **Unlanded work was treated as an acceptable end state.** Tips were "preserved"
  or "abandoned with a citation", and whole bodies of code were filed under
  blocking notes arguing they were "unlandable" — instead of rebasing them and
  claiming a home.
- **No single tracking truth.** Work state lived in handoff prose (one handoff
  needed three verification passes over its own rows), shelf manifests and audit
  transcriptions. No surface listed *body → route → state → landing SHA*.
- **Homes were assumed, not created.** When a body's owning partition was
  already accepted, the workflow offered no registration path, so the work was
  written up as homeless. The repository had always registered follow-up
  partitions by hand (`8c2fff4`, `e4a53a0`); the operation was never made a
  first-class, validated one.
- **Serial landings, repeated gates.** Every landing re-derived process context
  from scratch and re-ran gate batteries; the cold-start tax and 30–60 minute
  wrapped runs were paid per session instead of once per landing tip.
- **Merge mistakes were expensive.** A merge-first landing put release tags on a
  merge's second parent and had to be redone as a rebase.

Owner instruction, 2026-12-30: this work is ours; review all of it, re-validate
it against the sprint plan, and merge it in correctly. We should be able to run
a dozen agents, track their work, and merge it in correctly.

## Fix

Codify merge discipline in the collaborative-slices contract:

1. **Done means landed.** Anything not on the integration line is an open defect
   with a route and an owner — never a preserved artifact or a note.
2. **Registration is an operation.** A follow-up partition is published by a
   validated command when a body's owner is closed, so no work is homeless.
3. **One board.** Each body of work has exactly one board row (body, route,
   claim/sessions, state, landing SHA); handoff prose points at the board.
4. **Parallel sessions under one claim.** Many workers, their own branches and
   task sets, one reviewed landing route.
5. **Gates once, at the frozen landing tip**, quoted at that SHA.
6. **Re-cut at the landing tree**; refuse merges that break first-parent tag
   lineage.
7. **Retired tips stay clonable** (durable refs before any deletion).

## Scope

- `openspec/specs/collaborative-slices/` gains the requirements above.
- The collaboration tooling gains `register` (follow-up partition publication),
  a board surface, and a recovery-ref step in the retire path; each with tests
  and negative controls per CONTRIBUTING (a new gate without a negative control
  is a rubber stamp).
- No change to the claim ledger contract, the gate definitions or the release
  cadence; this change makes the existing route the only route.

## Non-goals

- No new authorization for device, driver, model or runner work.
- No weakening of any gate; the fix makes gates run *once* and *at the right
  revision*, not less.

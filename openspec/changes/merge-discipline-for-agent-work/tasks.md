# Tasks

## 1. Registration (collab-register-01)
- [ ] 1.1 `scripts/slice_partitions.py register` (+ `collaboration.py register` passthrough): publish a follow-up partition from a JSON/inline manifest (id, slice, change, requirements, tasks, title, depends_on/blocked_on) as a normal commit; reuse the setup validators (disjoint canonical owners, acyclic dependencies, known task refs, safe paths) and refuse invalid rows naming the defect. Tests in `tests/test_collaborative_slices_setup.py` and a workflow test that registers, claims, checks in and lands.
- [ ] 1.2 Negative control: a duplicate-owner row, an unknown task ref and a dependency cycle each fail registration with the specific error, and nothing is published.

## 2. Board (collab-board-01)
- [ ] 2.1 `openspec/slices/merge-board.jsonl` body index + `collaboration.py board --open`: one row per body (body id, route, sessions, state, landing SHA, review record), derived from ledger events where possible. Row states `open-defect → routed → in-review → landed`.
- [ ] 2.2 `scripts/check-merge-board.py`: a body whose commits are not on the integration line and that has no route is an open defect; a body reported done without a landing SHA is a failure. Tests in `tests/test_collaboration_workflow.py`.
- [ ] 2.3 Negative control: a done row without a landing SHA and a body without a route both fail the check; the check never passes an empty board silently (floor on rows read).

## 3. Parallel sessions and one route (collab-sessions-02, collab-done-01)
- [ ] 3.1 `check-in` carries the session ids it lands; `accept` keeps the completed-session containment check and names any missing session. Workflow test with two parallel workers landing through one claim.
- [ ] 3.2 Negative control: acceptance is refused when a completed session's revision is not an ancestor of the accepted revision, naming the session.

## 4. Gates at the landing tip (collab-gates-01)
- [ ] 4.1 The finish-work path records the wrapped pair's quoted lines and the SHA they ran at into the board row; the wrapper's existing HEAD stamp is the tie. A `NOT_RUN` gate travels with its named blocker.
- [ ] 4.2 Negative control: a board row whose quoted lines name a SHA other than the landing SHA fails `check-merge-board.py`.

## 5. Re-cut and recovery (collab-recut-01, collab-recover-01)
- [ ] 5.1 `retire-work.sh --preserve <namespace>`: reff the tip under the namespace and cite it before deleting the branch ref; refuse deletion when preservation fails. Test in `tests/test_collaboration_workflow.py`.
- [ ] 5.2 `scripts/check-work-branches.py --recover`: report any body reachable only by a raw SHA as an open defect. Negative control: an unreffed tip is reported; a reffed tip is not.

## 6. Supersession evidence (collab-discard-01)
- [ ] 6.1 `docs/COLLABORATIVE_SLICES.md` gains the discard-evidence rule (quoted paths and revisions, independent review required) and the board's `open-defect` semantics; template README updated.
- [ ] 6.2 Negative control: the review checklist in the docs names the exact measurements a discard needs; a fixture record without them is refused by the workflow test.

## 7. Acceptance
- [ ] 7.1 Independent audit at the released revision (a session that did not write the change), then publish the capability spec with its closure rows and cut the framework release.

## 8. Push before checks (collab-push-01)

- [ ] 8.1 State the work order: commit and push, record NOT_RUN, run the checks on the pushed commit, commit and push the measured result.
- [ ] 8.2 Require a gate that refuses a check sequence on local changes, a branch ahead of its remote, or a commit on no remote branch.

## 9. Reconcile the earlier collaborative-slices scenarios

- [ ] 9.1 Resolve the meaning of `depends_on` at checkout with the capability owner. The earlier `collab-claim-01` scenario refuses an unaccepted dependency. The current two-clone protocol tests permit either claim order and use `blocked_on` for an explicit hold. Preserve the existing behavior and both pieces of evidence pending that decision.
- [ ] 9.2 Reconcile the parent-integration refusal in `collab-review-01` with the retirement of slice-level integration. Exercise the applicable entry point with one accepted partition revision omitted and verify the named refusal.
- [ ] 9.3 Exercise a real two-writer race through the claim command, including re-fetch, revalidation and remote readback. A rejected raw Git push alone does not establish the command's retry behavior.

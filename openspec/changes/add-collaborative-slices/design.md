# Design

## Decisions
1. **Scope is declared, not guessed.** A `devgate.collaboration/v1` manifest
   binds each partition to canonical `change:requirement-id` owners, TK task
   identities and literal blockers. Setup refuses duplicate owners, unknown
   task references, cycles and unsafe paths; it never infers independence
   from heading order or checkbox state.
2. **Parents stay integration gates.** Existing `SL-nnnn` history,
   requirements, evidence and dependencies are preserved; `PT-nnnn`
   partitions live under a parent and the parent accepts only after every
   partition is accepted.
3. **The ledger is an ordinary append-only Git branch.** Events append as
   JSONL (`events/` for parents, `partitions/<PT>.jsonl` for partitions) on
   the protected `slice-ledger` branch. No command rewrites history; write
   operations push normally and verify the remote ref afterwards.
4. **A claim binds its exact scope.** Every claim records `scope_commit` and
   `scope_sha256` over the partition, its tasks and its bindings. Unrelated
   commits do not invalidate a live claim; a changed claimed scope requires
   release and revalidation.
5. **Check-in is submission, not acceptance.** Check-in pushes the `work/`
   branch without force, verifies the remote ref and submits the exact `HEAD`.
   Acceptance pins that submitted SHA, requires the commit on the integration
   branch, and refuses holders and child workers of the same claim as
   reviewers — for the partition and for its parent integration.
6. **Claim handles stay in Git metadata.** `.git/slice-claims/<PT>` and its
   `.env` live in the checkout's Git directory, never in shared project
   files, so concurrent sessions cannot forge each other's handles by
   editing tracked content. Labels and handles are coordination evidence,
   not cryptographic identity; repository review remains the real control.
7. **Agent sessions are a separate trace.** `session-*` (`agent-*`) commands
   record named child workers, assigned TK IDs, UTC checkpoints, heartbeats
   and completed/abandoned exact revisions under the parent claim. Session
   check-in never claims, merges or accepts; the parent integrates completed
   child commits (ancestry-checked at submit, accept and replay) before its
   own check-in.
8. **Machine-readable first.** `collaboration.py` emits
   `devgate.collaboration.result/v1` JSON by default; `--human` renders
   boards. Protocol subtools emit `devgate.collaboration.status/v1`. Missing
   published metadata is an error, never an empty successful candidate list.

9. **Claim state lives on a non-branch ref.** The ledger is
   `refs/claims/ledger`, never a branch, so consumer branch listings and
   branch-hygiene gates stay clean. Writes build on the fetched tip of the
   ref, push normally, verify with `ls-remote` that the remote retained the
   exact revision, and only then update the local ref. Repository owners
   protect the ref namespace against force pushes and rewrites. A repository
   migrating from a `slice-ledger` branch points the claim ref at the branch
   tip first, so history is preserved and the branch can be deleted.
10. **Only partitions are claimable; slice state is derived.** An `SL-nnnn`
    parent is an integration gate, never a claimable unit. Its state derives
    from the registry baseline, archived slice-level events replayed
    read-only, and its partitions: accepted when the baseline or archive is
    accepted, or when it has at least one partition and every partition is
    accepted; otherwise proposed. Registry `blocked_on` entries still block an
    unaccepted slice. The `integration` claim command is retired, and legacy
    `events/<SL>.jsonl` history is never extended.
11. **Work branch names are generated, never chosen.** Checkout creates
    `work/<UTC claim date>-<pt>-<claim handle>` from the claim output, writes
    the handle's `.branch` pointer in the checkout's Git metadata, and refuses
    a caller-supplied `--slug`. The handle makes each claim's branch unique,
    the date orders branches, and a branch-hygiene check reports any work
    branch left open without a live claim.
12. **Landing and retirement are compare-and-delete.** `finish-work` pushes
    the branch tip to the integration branch, fast-forwards the local
    integration branch and deletes the work branch only while the remote still
    equals the reviewed SHA; `retire-work` closes a landed or abandoned branch
    under the same guard and refuses a branch with a live claim. No helper
    force-pushes.

## Limits
Agent IDs and timestamps are audit labels, not identities or trusted clocks;
real independence must be enforced by the repository's review permissions. The
stale-claim threshold (48 h) is an observation, not an automatic termination.
Replay rejects shallow clones and rewritten history but cannot judge whether
named evidence describes meaningful tests. The tool never merges branches —
the consumer's authorized merge process does, and history-preserving merges
keep the reviewed SHA reachable.

## Not in scope
No engine, model, driver or device surface; no LLM/agent lifecycle control; no
forge issue or pull-request automation; no force-push anywhere.

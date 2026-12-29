# Tasks

## 1. Declared scopes and append-only protocol
- [x] 1.1 `scripts/collaborative_slices_setup.py` and `collaborative_slices_render.py` publish `openspec/slices/` metadata from a `devgate.collaboration/v1` manifest; duplicate owners, cycles, unknown task refs and unsafe paths are errors.
- [x] 1.2 `scripts/slice_ledger.py`, `slice_partitions.py`, `slice_partition_store.py`: parent and partition lifecycle on the protected `slice-ledger` branch, claim-scope digests, remote-ref verification after every push.
- [x] 1.3 `scripts/slice_partition_replay.py`: chronological replay of parent and partition events with scope, ancestry, reviewer-independence and integration-completeness checks.

## 2. Human/agent surface and child work sessions
- [x] 2.1 `scripts/collaboration.py` and `collaboration_claim.sh`: JSON-first `next`/`status`/`checkout`/`check-in`/`accept`/`reject`/`release`, `--human` boards, local claim handles under `.git/slice-claims/`.
- [x] 2.2 `scripts/slice_sessions.py` and `slice_session_state.py`: `session-*`/`agent-*` trace of named child workers with assigned tasks, checkpoints, heartbeats and completed or abandoned revisions; parent handoff ancestry checks.

## 3. Evidence surface
- [x] 3.1 `tests/test_collaborative_slices_protocol.py`, `tests/test_collaborative_slices_setup.py`, `tests/test_collaboration_workflow.py` covering concurrency, exact-SHA acceptance, reviewer independence, session trace and a complete two-writer workflow.
- [x] 3.2 `docs/COLLABORATIVE_SLICES.md` with the separate agent/subagent session section, `templates/collaborative-slices/` manifest and demo scopes, README component and usage entries.

## 4. Acceptance
- [ ] 4.1 Independent audit at the released revision, then publish the capability spec with its closure rows.

## 5. Claim ref, derived parents and generated work branches
- [ ] 5.1 `scripts/slice_ledger.py`, `scripts/slice_partition_store.py`: move claim state to the non-branch `refs/claims/ledger` (normal push, `ls-remote` verification, local `update-ref` only after verification) with a history-preserving migration from a `slice-ledger` branch; update the protocol suites.
- [ ] 5.2 Retire slice-level claims: PT-only validation in `slice_partitions.py`, `collaboration.py` and `collaboration_claim.sh`; `derived_parents()` in the store and replay; the `integration` command removed; the slice board regenerated on every partition event; update the protocol suites.
- [ ] 5.3 Generated work branches: `work/<UTC date>-<pt>-<claim handle>` from claim output, `--slug` refused, `.branch` pointer in Git metadata, handle/branch collision guards; update the workflow suite.
- [ ] 5.4 Consumer workflow helpers: `scripts/check-work-branches.py`, `scripts/finish-work.sh`, `scripts/retire-work.sh`, `scripts/claims-status.py` with the compare-and-delete and two-phase landing contract, and their tests.
- [ ] 5.5 Docs and closure rows: update `docs/COLLABORATIVE_SLICES.md`, the template README and README component entries to the claim ref, derived parents and generated branches; add the new requirement rows to the closure table.
- [ ] 5.6 Independent audit at the released revision (a session that did not write the feature), then publish the capability spec with its closure rows and cut the framework release; this closes 4.1.

# Independent audit — v1.11.0 (tasks 4.1 and 5.6)

- Audited revision: tag `v1.11.0` = commit `b7814f0513c10d28292bb8d83ab0c7838a68f579`
- Auditor: session that did not write the feature
- Tree state: clean (`git status --porcelain` empty)
- Verdict: **PASS**

## Gates run and results

| Gate | Result | Evidence |
| --- | --- | --- |
| `python3 -B -m unittest tests.test_collaborative_slices_setup tests.test_collaborative_slices_protocol tests.test_collaboration_workflow tests.test_work_branch_policy tests.test_finish_work` | measured — 59 tests, OK | ran at the audited revision |
| `openspec validate add-collaborative-slices --strict` | measured — "Change 'add-collaborative-slices' is valid" | exit 0 |
| `python3 -B scripts/openspec_proof_gate.py --root . --check` | measured — openspec-proof OK, 354/374 proven, ledger matches tree | exit 0 |
| D-REV-1 sweep (added lines) | inspected — no absolute home paths, hostnames, serials, PCI addrs or credentials | design/scripts under change |

## Claims verified against code (inspected)

- **Claim state on a non-branch ref.** `scripts/slice_ledger.py:28` `REF = "refs/claims/ledger"`; writes push `commit:refs/claims/ledger` (`slice_ledger.py:148`, `:465`), verify with `ls-remote` (`verify_push`, `:56-58`), then `update-ref` only after verification (`:151`, `:467`). No `refs/heads/slice-ledger` write in any script or test. Matches D9 / collab-ref-01.
- **Slice state derived, not claimed.** `slice_partition_store.py:175-205` `derived_parents()` accepts when baseline/archive accepted or every partition accepted; `all_states`/`write` (`:211`, `:224`) rebuild `BOARD.md` on the same commit as a partition event. `slice_partition_replay.py:48` defines `derived_parents` and replays archive read-only (`:230`). Matches D10 / collab-derived-01.
- **PT-only.** `slice_partitions.py:70` refuses non-`PT-nnnn`; `collaboration.py:110,119` refuse slice ids; `collaboration_claim.sh:45` refuses `SL-*`. Matches collab-claim-01.
- **Integration command removed.** `collaboration.py` subparsers (`:167-197`) expose next/status/check/init/checkout/check-in/accept/reject/heartbeat/release/block/unblock/session-*; no `integrate` subcommand remains.
- **Generated work branches.** `collaboration_claim.sh:24` refuses `--slug`; branch built from claim output `work/$(date -u +%F)-<pt>-<handle>` (`:60`), handle read back and matched against the `.branch`-bearing handle file (`:56`), `.branch` pointer written (`:73`). Matches D11 / collab-branch-01.
- **Compare-and-delete, no force-push.** `finish-work.sh:53` and `retire-work.sh:49` use `--force-with-lease=<ref>:<tip>`; `retire-work.sh:43-46` refuses a live claim. No plain `push --force` to any branch in `scripts/` or `tests/`. Matches D12.

## Findings

None blocking. One non-blocking coverage note:

- The `--slug` refusal and branch-name generation live in the shell wrapper `scripts/collaboration_claim.sh` and are verified here by inspection only; no unit test invokes that wrapper to assert the refusal or the generated name. The requirement is still bound (proof gate green) and the same behaviors' guards (`check-work-branches.py`, `finish-work.sh`, `retire-work.sh`) are test-asserted in `tests/test_work_branch_policy.py` and `tests/test_finish_work.py`. Smallest honest improvement, if desired later: add a test that runs `collaboration_claim.sh ... --slug x` and asserts refusal plus a generated `work/<date>-pt-...` name. Not required for this release.

## Scope not exercised

- GPU/hardware lanes are out of scope for this static capability; no such lane was claimed green.
- `scripts/check-release.py` and `regression_check.py` were not part of the lead's requested gate set for this audit and were not run.

## Rows

Tasks 4.1 and 5.6 remain open for the lead to tick after this PASS. This audit ticks nothing.

# Evidence — extraction, lifecycle and plan qualification

Qualification receipts for `qualify-dg02-extraction-lifecycle-plan-gaps`
(DG-02 rows 145–156, plus terminal-row follow-up for DG02-U-157/159). Tested
tree: HEAD `be2f1ad80804c5e4c5e030c3595a555e88839075` plus this package's
uncommitted delta. Environment: Linux, CPython 3.14.10, pytest 9.2.0,
Node v26.11.1. Nothing in this file proposes a ledger transition, edits a spec
`Status:` line, or fills an empty citation.

## Row disposition policy (what this file claims)

All twelve rows carry the sealed acceptance conjunct

> "Original citation is empty. No accepted historical requirement bundle with
> an independently supplied expected digest was located."

and one provenance-shaped binding conjunct ("Bind the historical …",
"Recover the original …"). Per the DG-02 design rule
("Historical evidence is absent → preserve UNPROVEN and name the absent
conjunct") and the campaign's no-invented-history rule, **all twelve rows
DG02-U-145..156 remain UNPROVEN permanently**. The checked tasks below record
qualified, executed behavioral evidence at a SHA — never a row transition. An
`independently supplied expected digest` cannot be self-supplied by the writer;
none was invented. The absence is preserved verbatim per row in the table
below.

Behavioral halves of two named gaps *are* provable and are proven with node
IDs (repo-005-02's missing-scanner-runtime verdict, fleet-002-01's capacity
summary). They are recorded as `PROVABLE-and-proven` conjuncts inside rows that
nevertheless stay UNPROVEN, because the remaining conjuncts are unprovable.

## Red-first defects and fixes (2026-12-04)

Both defects were reproduced against the unfixed script with real runs, then
fixed, then re-proven green. Registry entries were appended via
`python3 scripts/log_failure.py` (append-only).

### FAIL-91c481cd — the boundary could leak into Phase B through the environment

Probe at `be2f1ad` (fixture source whose core test does `import fleet_manager`,
CLI run with `PYTHONPATH` pointing at an outside `fleet_manager` package):

```text
exit: 0
[rehearsal] phase B: core suite collection -> exit 0
[rehearsal] phase B: 2 core tests collect
[rehearsal] phase B: guardrails scan -> exit 0
[rehearsal] OK — boundary stands alone, core stands without it
```

The boundary-absent proof passed green while a core module was importing the
boundary — the hidden-dependency class REPO-005 exists to find. Cause: `phase_b`
inherited `os.environ` wholesale and never pinned `PYTHONPATH` to its workspace.
Fix: `phase_b` pins `PYTHONPATH` to the workspace and nothing else
(`fleet-manager/scripts/extraction_rehearsal.py`, blob
`eaa7951c95ed9f911ae87a7c83dc4aeda424c918` after the fix). The red control is
`test_the_boundary_cannot_leak_into_phase_b_through_the_environment` (red
before the fix — `AssertionError: 0 != 1`; green after). Regression pattern
`env = dict\(os.environ\)$` scoped to the rehearsal script;
`phase_a`'s audited line carries `# guardrails-allow FAIL-91c481cd` because it
overwrites `PYTHONPATH` on the next line.

### FAIL-f3f47cb1 — empty collection misdiagnosed; collection failure named no workspace

Red before the fix (real fixture run of the public CLI, core `tests/` empty):

```text
[rehearsal] phase B: core suite collection -> exit 5
[rehearsal] FAIL
  - phase B: the core test suite cannot be collected without the boundary
no tests collected in 0.00s
```

A suite that collected nothing was reported as a boundary dependency failure,
and the repo-005-02 scenario's "names the workspace" was satisfied only
incidentally through pytest's traceback. Fix: the empty collection (pytest
exit 5, or exit 0 with no collected nodes) is its own failure ("collection
reported no tests — a green step that collected nothing proves nothing"), and
the genuine collection failure names the workspace
(`… cannot be collected without the boundary in {workspace}`). Red controls:
`test_a_core_suite_that_collects_nothing_is_a_failure` (asserts the empty
diagnosis and that the boundary-dependency wording is NOT used) and
`test_a_core_module_that_needs_the_boundary_fails_naming_the_file` (asserts
"cannot be collected without the boundary in "). Regression pattern
`failures\.append\("phase B: the core test suite cannot be collected "`
scoped to the rehearsal script.

## Requirement-by-requirement receipts

New controls live in `fleet-manager/tests/test_extraction_phase_controls_v1.py`
(blob `c635d4cdb0e35f3cc4a07a0965d4cfbf3b5b612c`, module floor 7, real
subprocesses and the real `phase_a`/`phase_b` functions — no mocks).

### repo-005-01 (DG02-U-145) — PROVABLE-but-gap-remains

Named gaps: (1) "Bind the historical isolated run, build-input list and tests to
the claim." (2) "Original citation is empty. No accepted historical requirement
bundle with an independently supplied expected digest was located."

Behavioral qualification (task 1.1) at HEAD — 7/7 passed
(`python3 -m pytest fleet-manager/tests/test_extraction_phase_controls_v1.py -q`):

| Control (node ID) | Result |
| --- | --- |
| `test_extraction_phase_controls_v1.py::TestPhaseAStandsAlone::test_the_extracted_workspace_holds_only_the_declared_build_inputs` | passed — kept Phase A workspace holds exactly the three declared build inputs outside `fleet-manager/` (tool caches excluded) |
| `TestPhaseAStandsAlone::test_a_hidden_repository_relative_import_fails_phase_a_naming_it` | passed — Phase A exits 1 and the output names `hub.undeclared_helper` ("No module named 'hub.undeclared_helper'") |
| `TestPhaseAStandsAlone::test_a_file_the_workspace_gained_fails_phase_a_naming_it` | passed — the real `phase_a` names `hub/ghost.py` |
| `test_contracts_v1.py::TestRehearsalDeclaresTheSameBuildInputs::test_the_declared_build_inputs_are_the_pinned_import_surface` | passed — build-input list == pinned import surface |
| `test_contracts_v1.py::TestCoreImportSurfacePinned::test_the_only_core_import_is_the_schema_checker` | passed |

Gap (2) is unprovable and preserved; gap (1) demands binding a *historical*
run to the claim — an accepted historical bundle, which cannot be self-supplied
(see the ranges section). Row stays UNPROVEN.

### repo-005-02 (DG02-U-146) — PROVABLE-and-proven behavioral half; row PROVABLE-but-gap-remains

Named gaps: (1) "Require a non-success or incomplete verdict for a missing
scanner runtime, plus a requirement-bound historical receipt." (2) the
acceptance conjunct above.

Behavioral half (task 1.2, extended today) — node IDs:

| Control | Result |
| --- | --- |
| `test_contracts_v1.py::TestRehearsalDeclaresTheSameBuildInputs::test_rehearsal_cli_fails_when_node_is_missing` | passed — public CLI exits 1 (FAIL), no green |
| `…::test_rehearsal_cli_fails_when_scanner_returns_nonzero` | passed — exit 1, scan exit named |
| `…::test_rehearsal_cli_succeeds_with_nonempty_phase_b_collection` | passed — exit 0 only with a completed scan and nonempty collection |
| `test_extraction_phase_controls_v1.py::TestPhaseBStandsWithoutTheBoundary::test_a_core_suite_that_collects_nothing_is_a_failure` | passed (red-first, FAIL-f3f47cb1) |
| `…::test_a_core_module_that_needs_the_boundary_fails_naming_the_file` | passed (red-first, FAIL-f3f47cb1) |
| `…::test_the_boundary_cannot_leak_into_phase_b_through_the_environment` | passed (red-first, FAIL-91c481cd) — a leaked boundary cannot make Phase B green |

"What's missing" for the row: the requirement-bound historical receipt (the
"plus" half of gap 1) and gap 2 — both need accepted historical evidence with
an independently supplied expected digest. Unprovable from this chair; preserved.

### repo-005-03 (DG02-U-147) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Recover the reviewed manifest, gate and corresponding
historical test inputs." (2) the acceptance conjunct. Gap (1) demands recovery
of *reviewed historical* inputs binding; the reachable ranges are recorded
below, but the accepted binding is unprovable and preserved.

Behavioral qualification (task 1.3) — `python3 -m pytest
tests/test_check_boundary.py -q` → **14 passed** at HEAD. Scenario-bound node
IDs: `test_an_invocation_site_may_name_the_boundary_but_others_may_not`
(allowlist pins `.github/workflows/ci.yml`; an undeclared reference exits 1
naming file), `test_an_invocation_site_inside_the_boundary_is_a_manifest_error`
(allowance under the boundary root refused, exit 2),
`test_exempt_list_is_pinned_to_the_gate_and_its_test` (both holes pinned),
`test_core_importing_the_boundary_is_a_violation` and
`test_core_naming_a_boundary_path_is_a_violation` (dependency direction, exit 1
naming file:line), `test_boundary_importing_core_is_allowed` (the allowed
direction does not red), `test_changed_path_in_a_forbidden_root_is_a_violation`.
Workspace manifests and exit/output receipts for the rehearsal runs are the
ones already retained in [evidence-extraction-rehearsal.md](evidence-extraction-rehearsal.md)
(source/Phase A/Phase B manifest digests), refreshed by today's HEAD run
below.

### fleet-008-01 (DG02-U-148) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Bind the historical state table, terminal paths and warm-pool
accounting to accepted evidence." (2) the acceptance conjunct. Both are
historical/acceptance demands; preserved.

Behavioral qualification (task 2.1), `fleet-manager/tests/test_lifecycle_v1.py`
(126 passed with `test_adapters_v1.py`, 192 subtests, at HEAD):
`OneJobPerInstanceTests::test_a_second_job_is_a_policy_denial_and_changes_nothing`
(accepted+refused), `::test_the_terminal_states_are_the_four_the_spec_names`,
`::test_the_machine_is_closed_and_has_a_row_for_every_state`,
`::test_a_running_job_reaches_each_terminal_state`,
`::test_every_terminal_state_leads_to_destruction`,
`::test_no_terminal_job_state_is_a_warm_instance_state` (WarmPool does not
count it), `::test_there_is_no_transition_back_to_warm`,
`::test_the_two_final_states_have_no_way_out`.

### fleet-008-02 (DG02-U-149) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Bind the historical cleanup and admission decisions to their
underlying proof records." (2) the acceptance conjunct.

Behavioral qualification (task 2.2): `CleanupEvidenceTests::test_every_field_but_job_identity_is_required`
(refusal names the missing field), `::test_a_proof_without_a_job_identity_is_still_a_proof`,
`::test_a_failed_disposal_is_recorded_but_is_not_admissible`,
`AdmissionTests::test_a_replacement_is_not_admitted_while_the_predecessor_is_unaccounted`
(ordering), `::test_a_replacement_is_admitted_once_the_predecessor_is_proved_clean`,
`::test_a_replacement_is_admitted_once_the_predecessor_is_quarantined` (both
dispositions), `::test_a_destroyed_instance_shortens_the_pool_until_it_is_accounted_for`.
All passed at HEAD.

### fleet-008-03 (DG02-U-150) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Recover the original quarantine transitions and warm-stock
evidence." (2) the acceptance conjunct.

Behavioral qualification (task 2.3): `QuarantineTests::test_a_quarantine_names_the_instance_the_failure_and_the_time`
(inspection: identity, failure kind, time), `::test_a_failed_proof_quarantines_rather_than_dropping_the_instance`,
`::test_quarantined_stock_is_not_warm` (excluded from capacity),
`::test_a_quarantine_for_another_instance_is_refused`,
`::test_a_quarantine_cannot_be_applied_before_destruction`. All passed.

### fleet-008-04 (DG02-U-151) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Bind historical validation and command rendering to the
original resource-limit claim." (2) the acceptance conjunct.

Behavioral qualification (task 2.4), `fleet-manager/tests/test_adapters_v1.py`:
`ResourceLimitsTests::test_every_limit_is_required_and_named_when_missing`,
`::test_a_non_positive_limit_is_refused`,
`::test_a_limit_above_its_bound_is_refused`,
`::test_a_limit_that_is_not_a_number_is_refused`,
`::test_the_limits_are_rendered_as_the_runtime_spells_them`,
`::test_the_command_carries_the_limits_it_was_built_with`,
`::test_a_job_instance_cannot_be_built_without_resource_limits`. All passed.

### fleet-008-05 (DG02-U-152) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Recover accepted evidence matching the original typed-error
cases." (2) the acceptance conjunct.

Behavioral qualification (task 2.5): `TypedErrorTests::test_every_lifecycle_failure_lands_in_a_named_kind`
(14 value-level negative subtests: POLICY_DENIAL / UNKNOWN_STATE /
CLEANUP_FAILURE / INVALID_DESIRED_STATE / CAPACITY_EXHAUSTION each on its real
refusal path), `::test_a_lifecycle_call_never_propagates_a_contract_error`,
`::test_the_taxonomy_is_still_the_eight_kinds` (no ninth kind),
`::test_an_unexpected_exception_is_classified_by_type_only`
(`RUNTIME_FAILURE` naming `ValueError` only), `adapters.ErrorTests::test_an_unexpected_exception_is_classified_by_type_only`.
**Model/host boundary (task 2.5's required statement): these are model-level
controls over values and rendered commands. They do not prove that a host
runner collected disposal evidence or executed the rendered command; host
execution evidence is separately scoped and NOT_RUN here.**

### fleet-002-01 (DG02-U-153) — PROVABLE-and-proven behavioral half; row PROVABLE-but-gap-remains

Named gaps: (1) "Qualify the integrity of the displayed capacity summary and
bind the historical plan evidence." (2) the acceptance conjunct.

Behavioral half (task 3.1) proven — see
[evidence-plan-capacity.md](evidence-plan-capacity.md) and the six controls in
`fleet-manager/tests/test_plan_capacity_controls_v1.py::TestPlanCapacityControls`
(all passed today: immutable/typed capacity values, planner edit and direct
document non-authoritative, `apply_plan` recomputes omitted rows and refuses
wrong/wrong-host/reordered/inconsistent summaries without mutating the state,
forged and legacy replay receipts refused without mutation). Plus
`test_plan_apply_v1.py::TestAPlanIsDeterministicAndComplete::test_the_capacity_impact_is_computed_from_the_simulation`
and `::test_an_impossible_change_is_refused_at_plan_time_with_its_index`.
"What's missing": "bind the historical plan evidence" — unprovable; preserved.

### fleet-002-02 (DG02-U-154) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Bind historical revision, principal and apply-time
revalidation results." (2) the acceptance conjunct.

Behavioral qualification (task 3.2), `test_plan_apply_v1.py` (50 passed with
the capacity controls, 10 subtests):
`TestAnApplyIsBoundToItsRevision::test_a_stale_plan_is_refused_naming_both_revisions`,
`::test_apply_requires_the_apply_scope`, `::test_a_destructive_plan_requires_admin`,
`::test_a_reader_cannot_apply`, `::test_an_admin_may_apply_a_destructive_plan`,
`::test_apply_revalidates_a_plan_against_the_real_state`,
`::test_a_failure_mid_plan_is_a_refusal_and_the_log_says_so` (no partial
mutation: the refused apply produces no new revision and only the returned
refusal log acquires an event),
`::test_apply_leaves_the_log_it_was_given_unchanged`,
`::test_a_bad_timestamp_is_refused_before_any_change` (time revalidation).
Changed-capacity negative controls without mutation:
`test_plan_capacity_controls_v1.py::TestPlanCapacityControls::test_stale_replay_rejects_forged_or_legacy_receipts_without_mutation`.
All passed.

### fleet-002-03 (DG02-U-155) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Bind the original apply, replay and conflicting-key records to
the historical claim." (2) the acceptance conjunct.

Behavioral qualification (task 3.3):
`TestAnIdempotencyKeyMakesRetrySafe::test_a_replay_returns_the_recorded_result_and_changes_nothing`
(audit records `REPLAYED`, not a second apply),
`::test_a_replay_after_the_state_moved_on_is_still_a_replay`,
`::test_a_key_cannot_be_reused_for_a_different_plan` (both plan IDs named in
the refusal, nothing applied),
`::test_the_ledger_is_append_only`, `::test_a_ledger_cannot_hold_the_same_key_twice`,
`::test_the_ledger_records_the_key_the_plan_and_the_revision`. All passed.

### fleet-002-04 (DG02-U-156) — UNPROVABLE (behavior qualified at HEAD)

Named gaps: (1) "Recover the original audit and refusal records and verify
their requirement-specific expected digest." (2) the acceptance conjunct.

Behavioral qualification (task 3.4): `TestTheAuditLogIsAppendOnly::test_a_gap_in_the_sequence_is_refused`,
`::test_a_log_that_runs_backwards_is_refused`,
`::test_an_event_document_names_the_actor_and_the_plan`,
`::test_a_reason_that_looks_like_a_credential_is_refused_without_echoing` (the
value is never repeated),
`TestAnApplyIsBoundToItsRevision::test_a_failure_mid_plan_is_a_refusal_and_the_log_says_so`
(the refusal carries the entry that records it). All passed.

## Historical source/test ranges (task 4.1) — recovered, not inferred

Recovery from the reachable git history (introducing commits verified with
`git show` — enforcement, `# spec:` markers and named tests are in the tree at
those commits; nothing inferred from current markers or QA prose). Ordered
ranges (`opened..landed` in the state-gate sense; the window touches a marked
file that still exists at HEAD):

| Rows | Family | Ordered range (reachable) | In-range evidence at the landed commit |
| --- | --- | --- | --- |
| 145–146 | extraction rehearsal | `10ce67e8` (contract suite) → `f7bf16b607f569411639ea43003310eea51d88b3` (rehearsal + `# spec: repo-005-01, repo-005-02`) → `57f95b7c7e7ee8739e91bbd470e393c80ff40f90` (required-scanner fix + CLI controls) | `extraction_rehearsal.py` carries the marker and both phase checks; `57f95b7c` blobs recorded in evidence-extraction-rehearsal.md |
| 147 | boundary gate | `26c9aa81dbd0de273952ff863913a743c021f6dd` (gate + 12 tests, same commit) → `f7bf16b6` (`# spec: repo-005-03`, `invocation_paths`) | `git show 26c9aa81:tests/test_check_boundary.py` has 12 tests; gate enforces the direction and the manifest rules |
| 148–151, 152 | lifecycle | `f73a57aba93354e9187bae104d7be754816e80ac` (adapter contract + limits) → `bcbfc369b3fb440b66c4d26000cdbf521d3d66bb` (lifecycle + 64 tests, both carry `# spec: fleet-008-01..05`) | `git show bcbfc369:...` — markers on both files, 64 `def test` at the landed commit |
| 153–156 | plan/apply | `b5c5d9fa8d00e736564f2b506c1c854b6cbdfa89` (plan/apply/audit/auth + 44 tests, markers) → `e807ce950158e421265d928eb7e4e5f259906521` (capacity recomputation fix) | `git show b5c5d9fa:...test_plan_apply_v1.py` — 44 `def test`; markers on plan/apply |

What remains missing and is preserved: the *accepted* historical binding —
a requirement bundle with an independently supplied expected digest and
independent validator acceptance (the rows' acceptance conjunct). Historical
behavioral replay at the old revisions is recorded as `NOT_RUN` in this pass;
the extraction area's historical replay receipts already live in
[evidence-extraction-rehearsal.md](evidence-extraction-rehearsal.md) and
batch-013. Nothing was invented to fill these gaps.

## Terminal-row follow-up (DG02-U-157, DG02-U-159) — record only

Both rows landed `OPEN→EXERCISED` on 2026-12-04 (seal `sha256:b508fbf4…`); no
transition is possible and none is proposed. This package's two review
findings are resolved upstream in
[qualify-dg02-reconciliation-proof-gaps](../qualify-dg02-reconciliation-proof-gaps/evidence.md)
and re-verified green in today's full-suite run (458 passed):

- **DG02-U-157 follow-up** (identity-list wording + mutable constructor
  ownership): resolved — `test_reconcile_v1.py::TestTheDiffIsDeterministic::test_the_id_is_a_digest_of_the_revision_the_reports_and_the_limits`,
  `::test_the_id_is_stable_across_hash_seeds` (`halted` is an identity input),
  `test_reconcile_ownership_v1.py::test_public_constructor_owns_allowed_deferred_list`,
  `::test_dataclasses_replace_copies_allowed_deferred_list`,
  `::test_factory_tuple_and_serialized_document_behaviour_remain_stable`.
- **DG02-U-159 follow-up** (silent draining host, task 2.6): resolved by an
  explicit observed-state policy plus no-mutation negative control —
  `test_reconcile_v1.py::TestRunningWorkIsNeverDisturbed::test_a_silent_draining_host_is_not_completed_without_a_report`,
  `::test_a_drain_with_nothing_left_is_completed`,
  `::test_a_drain_with_an_observed_runner_is_not_completed`,
  `::test_a_silent_host_gets_no_assignment`,
  `::test_two_reports_for_one_host_are_refused`. The separate
  duplicate/partition follow-up stays tracked in
  [qualify-dg02-duplicate-partition-gaps](../qualify-dg02-duplicate-partition-gaps/proposal.md)
  and is not closed here.

## Commands and results (all at HEAD `be2f1ad` + this delta)

```text
python3 -m pytest fleet-manager/tests/test_extraction_phase_controls_v1.py -q
7 passed in 2.25s                                    (after fix; 3 red first)

python3 -m pytest fleet-manager/tests/test_extraction_phase_controls_v1.py \
    fleet-manager/tests/test_contracts_v1.py -q
37 passed, 24 subtests passed

python3 -m pytest fleet-manager/tests/test_lifecycle_v1.py \
    fleet-manager/tests/test_adapters_v1.py -q
126 passed, 192 subtests passed

python3 -m pytest fleet-manager/tests/test_plan_apply_v1.py \
    fleet-manager/tests/test_plan_capacity_controls_v1.py -q
50 passed, 10 subtests passed

python3 -m pytest tests/test_check_boundary.py -q
14 passed

python3 -m pytest fleet-manager/tests -q
458 passed, 420 subtests passed

python3 fleet-manager/scripts/extraction_rehearsal.py --source .
receipt: /home/user001/.cache/tmp/opencode/rehearsal-head-fixed-20261204.txt
(the earlier pre-fix run failed only on the then-red controls and is retained
at rehearsal-head-20261204.txt)
```

## Files and SHAs

| File | Git blob SHA-256 of contents (git hash-object) |
| --- | --- |
| `fleet-manager/tests/test_extraction_phase_controls_v1.py` (new) | `c635d4cdb0e35f3cc4a07a0965d4cfbf3b5b612c` |
| `fleet-manager/scripts/extraction_rehearsal.py` (fixed) | `eaa7951c95ed9f911ae87a7c83dc4aeda424c918` |

Registry: two appended entries in `.guardrails/failure-registry.jsonl`
(`FAIL-91c481cd`, `FAIL-f3f47cb1`, `fix_commit: pending` — the lead's commit
carries the fix).

**Concurrent work in the tree (not mine, untouched):** a sibling qualification
session owns `fleet-manager/tests/test_contracts_v1.py` (modified),
`fleet-manager/tests/test_contracts_consumer_controls_v1.py` (new),
`fleet-manager/tests/test_model_v1.py` (modified) and
`openspec/changes/qualify-dg02-boundary-contract-domain-gaps/` (tasks.md,
evidence.md). The whole-suite totals above include their work; the per-area
runs isolate mine.

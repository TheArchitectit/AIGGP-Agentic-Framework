# Evidence — coh-eval / coh-rt / coh-dec qualification (2026-12-05)

Working head `d357c7c19eb2289b8293bc43af1a8a941609d4f1` plus this
qualification delta and the concurrent lanes' in-flight tree (see "Tree
state as run"). Python 3.14.10, pytest 9.2.0, Linux. Runs at
2026-12-05T18:0x–18:5xZ. This record qualifies current behavior for rows
DG02-U-026..043 and **proposes no ledger transition** — the sealing,
acceptance and state-gate ceremony is the lead's after independent
acceptance. No spec `Status:` line, `openspec/state-ledger.jsonl`,
`tests/expected-counts.json`, shared test file or other change package was
touched; `openspec/INDEX.md` was regenerated (index-only, `--check` clean —
routed item 3).

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
All eighteen rows are **PROVABLE-and-proven** at the behavioral level: every
behavioral conjunct the row names is now bound to passing, row-bound nodes
at a recorded SHA. What remains on every row is the acceptance conjunct
(class D below) — the lead's ceremony, exactly the pipeline DG02-U-157..160
closed through. No row in this package is UNPROVABLE-by-design: every
citation resolves to an ordered commit range and provenance was accepted at
the unproven-row level ("provenance standard met"), so no historical claim
was manufactured or needed to be.

| Row | Req | Sealed conjunct classes | Class |
|---|---|---|---|
| DG02-U-026 | coh-eval-01 | A + B + D1 | **PROVABLE-and-proven** (canonical bytes AND evidence manifest digest replay-identical; time capability denied and recorded) |
| DG02-U-027 | coh-eval-02 | A + B + D1 | **PROVABLE-and-proven** (crash / dependency-block / central-requirement-omission all end recorded; nothing disappears from the ledger) |
| DG02-U-028 | coh-eval-03 | A + B + D1 | **PROVABLE-and-proven** (exactly one ledger entry per planned assertion; summary equals tallies; `violation-without-finding-detail` bound) |
| DG02-U-029 | coh-eval-04 | A + B + D1 | **PROVABLE-and-proven** (orphan testable requirement and assertion-without-requirement both rejected as structural/traceability failures) |
| DG02-U-030 | coh-eval-05 | A + B + D1 | **PROVABLE-and-proven** (outcome VIOLATED under advisory and enforced policy alike) |
| DG02-U-031 | coh-eval-06 | A + B + D1 | **PROVABLE-and-proven** (declared-inputs-only: decoy location never read, path escape denied and recorded, undeclared fact cannot satisfy) |
| DG02-U-032 | coh-rt-01 | B + D1 | **PROVABLE-and-proven** (tag-only image rejected before assertions run; digest mismatch refused) |
| DG02-U-033 | coh-rt-02 | B + D1 | **PROVABLE-and-proven** (every isolation-grant rejection class + self-report mismatch is a launch failure) |
| DG02-U-034 | coh-rt-03 | A + B + D1 | **PROVABLE-and-proven** (egress denied at the enforced boundary; denied lookup recorded; dependent assertion never SATISFIED) — named NOT_RUN: live in-container egress measurement |
| DG02-U-035 | coh-rt-04 | A + B + D1 | **PROVABLE-and-proven** (redaction before sealing; non-grantee cannot access a granted secret and it is absent from its evidence) |
| DG02-U-036 | coh-rt-05 | B + D1 | **PROVABLE-and-proven** (limit/timeout/output-overflow exhaustion is ERROR, never PASS) |
| DG02-U-037 | coh-rt-06 | B2 + D2 | **PROVABLE-and-proven** (repository-supplied evaluators rejected at planning; only allowlisted built-ins execute; built-ins run with no network/secrets) |
| DG02-U-038 | coh-rt-07 | B2 + D2 | **PROVABLE-and-proven** (atomic export; partial output is an error, never a truncated pass) |
| DG02-U-039 | coh-dec-01 | B2 + D2 | **PROVABLE-and-proven** (matrix single-valued over published states; ERROR dominates FAIL; exit/result disagreement is ERROR) |
| DG02-U-040 | coh-dec-02 | B2 + D2 | **PROVABLE-and-proven** (envelopes with null identities, never PASS/ADVISORY; exit-40 envelope names the supported versions before resolvers run) |
| DG02-U-041 | coh-dec-03 | B2 + D2 | **PROVABLE-and-proven** (host/environment differences never change canonical bytes or decision; envelope fields excluded) |
| DG02-U-042 | coh-dec-04 | B2 + D2 | **PROVABLE-and-proven** (full exit-code sweep; enforced ERROR blocks promotion citing the error class; inventory runs never authorize) |
| DG02-U-043 | coh-dec-05 | B2 + D2 | **PROVABLE-and-proven** (sort chain pinned; findings arrays byte-identical across input orders and runs) |

## The conjunct classes and what each needed

**A — "The cited diff does not change a named behavioral test module from the
owning specification or prior discovery."** (coh-eval-01..06, coh-rt-03,
coh-rt-04) A statement about the IMMUTABLE cited commit ranges. Verified
first-hand with Git (`git diff --name-only` over each cited range): the
coh-eval-01 range changes `hub/coherence/canon.py` +
`tests/test_hub_coherence_issue.py` (the spec names
`tests/test_hub_coherence_conformance.py`); the shared `d9886a2..25c3ad2`
range changes 9 files whose only test modules are
`tests/test_hub_coherence_3d_slice.py` + `tests/expected-counts.json`; the
`550ed9d..9cd10c6` range changes only `hub/coherence/evaluators.py`; the
`ec001e3..9c46180` range (coh-rt-04) changes 29 files, none of them a
container-runtime-named test module. The conjunct is therefore **preserved
verbatim** — no qualification can make a historical diff change files, and
none is invented. What the conjunct NEEDS (a named behavioral test module
bound to the claim) is supplied at the qualification head instead: every one
of these rows' clauses is now bound to named test modules at a recorded SHA —
the owning spec's or prior discovery's modules where they genuinely assert
the clauses, and this package's new family modules where the cited suites
left clauses unasserted. Whether the sealed wording of A is closed by the
new requirement-specific bundle or remains a named historical conjunct is
the lead's ceremony adjudication; this package claims nothing about it.

**B — "The aggregate test run does not establish a row-bound behavior
receipt."** (coh-eval-01..06, coh-rt-01..05) Needed an isolated,
row-specific run of the requirement's OWN test nodes with exact node IDs,
results and a recorded SHA. Done: one isolated pytest run per row (18 runs,
below), each node first read to confirm it genuinely asserts the clause it
is cited for. Where reading showed the cited suites do NOT assert a clause,
the missing control was written (new family modules) and its node joins the
row's selection. Closed behaviorally; the sealed receipt is the ceremony's.

**B2 — "module-level success is not an isolated row-specific behavioral
receipt."** (coh-rt-06, coh-rt-07, coh-dec-01..05) The batch recorded
module-level aggregate outcomes (`PASS_NAMED_MODULES_IN_AGGREGATE_RUN`).
Needed the same move as B: node-level, row-isolated receipts. Done: each
row's exact nodes run in isolation with results recorded below.

**D1/D2 — the acceptance conjunct.** D1 (coh-eval, coh-rt-01..05): "No
canonical requirement-specific bundle and accepted expected digest were
identified in the prior discovery and reviewed tracked evidence." D2
(coh-rt-06/07, coh-dec-01..05): "no canonical requirement-specific evidence
bundle with an accepted expected digest was identified; the review seal is
not a closure bundle". **Preserved verbatim on all eighteen rows.** Closed
only by the lead's ceremony: sealed requirement-specific bundle →
independent acceptance → ledger row + spec state edit in one commit → state
gate. Nothing here claims it; the lifecycle fields stay `NONE` and the
state-gate review stays NOT_RUN ("No lifecycle transition is proposed").

## Red-first — none forced

Every control in this package asserts behavior that already holds at the
working head; no fix was forced, so there is no red-first reproduction to
record, no `scripts/log_failure.py` entry and no `fix_commit: "pending"`
stamp owed for this package. (Where a control was initially mis-fixtured —
the coh-dec-04 ERROR fixture first declared a matching product line and so
carried no VIOLATED row — the fixture was corrected before any run was
recorded; the shipped control is the one in the receipts.)

## Per-requirement evidence

Node IDs below are exact pytest node ids; the full cited set is
[evidence-nodes.txt](evidence-nodes.txt) (138 nodes) and its selection run
is recorded in the receipts. "Isolated receipt" = the row's own selection
run alone.

### coh-eval-01 — deterministic evaluation (DG02-U-026)

Isolated receipt: **4 passed**.
`tests/test_hub_coherence_conformance.py::TestFixtureA::test_coherent_pass_and_deterministic`
(the real CLI over a real fixture, 100 replays, canonical result bytes
identical) and
`::TestFixtureE_Nondeterminism::test_evaluator_reading_time_is_not_deterministic_pass`
(a would-be time reader never passes) — both read first-hand and genuine for
the scenario's two THEN halves, minus one clause: the fixture binds the
**evidence manifest digest** only transitively (it is inside the canonical
payload). New controls bind it explicitly and bind the denial record:
`tests/test_coh_eval_qualification.py::TestCohEval01DeterministicEvaluation::test_repeated_runs_reproduce_canonical_bytes_and_the_evidence_manifest_digest`
(two real CLI runs: result bytes AND `evidence_manifest_digest` equal) and
`::test_an_undeclared_time_capability_is_denied_and_the_check_cannot_pass`
(the denial is recorded on the ledger row (`unapproved-evaluator`) and the
decision is not PASS). Named NOT_RUN: the scenario's "on supported hosts"
cross-host dimension — single host here; the canonical profile's exclusion
of host fields is bound under coh-dec-03.

### coh-eval-02 — complete required assertion execution (DG02-U-027)

Isolated receipt: **8 passed**. Scenario clauses and their genuine nodes:
plugin crash → `tests/test_hub_coherence_decision.py::TestErrorExecutionSignals::test_evaluator_crash_signals_execution_error`
(UNRESOLVED, stable `evaluator-crash:<Exc>` reason, enforcement BLOCK, run
error) and the CLI-level
`TestCrashDecisionMatrix::test_simultaneous_crash_and_violation_is_error32`;
repository attempts to skip →
`tests/test_hub_coherence.py::TestPlan::test_central_required_omitted` +
`tests/test_hub_coherence_conformance.py::TestFixtureD_Bypass::test_centrally_required_assertion_cannot_be_omitted`
+ `::TestOverlayCannotWeaken::test_disable_centrally_required_assertion_rejected`;
dependency-blocked →
`tests/test_hub_coherence.py::TestEvaluate::test_dependency_blocked` (reason
`dependency-blocked`) +
`tests/test_hub_coherence_decision.py::TestErrorExecutionSignals::test_dependency_blocked_signals_execution_error`.
"MUST NOT disappear from the result" was unasserted anywhere (real gap) →
new controls
`tests/test_coh_eval_qualification.py::TestCohEval0203LedgerAccounting::test_every_planned_assertion_gets_exactly_one_ledger_entry_and_the_summary_matches`
and `::test_a_crash_and_a_dependency_block_never_erase_their_rows` (real
CLI: every planned id present exactly once; crash/blocked rows carry their
reasons inside the ERROR envelope).

### coh-eval-03 — assertion results ledger (DG02-U-028)

Isolated receipt: **4 passed**. Scenario 2 (`violation-without-finding-detail`
+ enforced blocking) is genuinely asserted by
`tests/test_hub_coherence_adoption_ledger.py::TestSingleFindingUnaffected::test_no_detail_path_is_untouched`
and
`tests/test_hub_coherence_schema.py::TestEnforcementBlocks::test_violation_without_finding_detail_blocks`;
the real-CLI ledger row contract (row shape, reasons, schema-valid) by
`tests/test_hub_coherence_adoption_ledger.py::TestCliLedgerRow::test_fail_run_row_reports_collapsed_advisory_sibling`.
Scenario 1 (ledger accounting: exactly N entries; summary equals tallies)
was unasserted (real gap) → the new
`tests/test_coh_eval_qualification.py::TestCohEval0203LedgerAccounting::test_every_planned_assertion_gets_exactly_one_ledger_entry_and_the_summary_matches`
(cited for both coh-eval-02 and -03). Naming note: the spec's named module
is adoption-display-focused; the accounting clause lives in the new control
and `hub/coherence/result.py::_summary` is its subject.

### coh-eval-04 — semantic assertion traceability (DG02-U-029)

Isolated receipt: **6 passed**. **Naming discrepancy recorded:** the owning
spec names `tests/test_hub_coherence_allowlist.py` and
`tests/test_hub_coherence_traceability.py`, but reading them shows they
assert evaluator allowlisting (coh-rt-06) and the source-marker scan
evaluator (the assert family) — NOT this requirement's assertion↔requirement
traceability. The genuine clause nodes are
`tests/test_hub_coherence_conformance.py::TestPlanningTraceability::test_orphan_testable_requirement_rejected`
(scenario 1: orphan testable requirement → planning failure),
`::test_unknown_requirement_reference_rejected`,
`::test_traceable_package_passes` (negative control) and
`tests/test_hub_coherence_assertion_schema.py::TestSchemaCompleteness::test_an_undersized_requirement_refs_is_rejected`.
Scenario 2's empty-reference case was only pinned indirectly (schema
minItems) → new controls
`tests/test_coh_eval_qualification.py::TestCohEval04RequirementTraceability::test_an_assertion_without_a_requirement_reference_is_rejected`
(empty AND missing refs → `plan.PlanError`, structurally invalid) and
`::test_an_unknown_requirement_reference_is_rejected`.

### coh-eval-05 — underlying truth is preserved (DG02-U-030)

Isolated receipt: **5 passed**. The scenario's exact THEN (finding remains
VIOLATED with advisory enforcement; decision ADVISORY) is asserted in part
by
`tests/test_hub_coherence_conformance.py::TestFixtureB::test_identity_drift_violated`
(decision ADVISORY, violated tallies) and
`::TestFixtureC_Ratchet::test_named_baseline_debt_is_advisory_at_stage2`
(enforcement labels); enforcement-variance-without-outcome-change by
`tests/test_hub_coherence_adoption_policy.py::TestFixtureC_Exceptions::test_active_exception_is_exception_advisory`
and
`tests/test_hub_coherence_modes.py::TestStage3CoreShelter::test_core_class_named_debt_loses_its_shelter_at_stage_3`.
The outcome-invariance clause ("policy MUST NOT change the assertion
outcome") was not asserted across policy regimes → new control
`tests/test_coh_eval_qualification.py::TestCohEval05UnderlyingTruthPreserved::test_enforcement_policy_never_rewrites_the_violated_outcome`
(real CLI at stage 1 and stage 3: `outcome == "VIOLATED"` in both; only
enforcement/decision differ).

### coh-eval-06 — evaluators execute only declared inputs (DG02-U-031)

Isolated receipt: **5 passed**. **Real behavioral gap:** no test module
carried a `coh-eval-06` marker and the spec's named modules
(`tests/test_hub_coherence.py`, `tests/test_hub_coherence_traceability.py`)
assert neither the undeclared-path clause nor the undeclared-input clause.
Three new controls bind the scenario end to end with real calls
(`tests/test_coh_eval_qualification.py::TestCohEval06DeclaredInputsOnly`):
`test_an_evaluator_reads_only_the_subject_location_its_assertion_declares`
(declared file vs undeclared decoy with contradictory content — the verdict
follows the declared location in both directions),
`test_an_undeclared_path_escape_is_denied_recorded_and_never_satisfied`
(`../outside.md` escape whose content WOULD satisfy: `Unresolved
selector-escapes-subject:../outside.md` recorded on the ledger row, never
SATISFIED, zero findings),
`test_an_undeclared_captured_fact_cannot_satisfy_a_declared_input` (an
undeclared fact carrying the approved value cannot substitute for the
declared-but-unbound one). The fact-scope seam is additionally pinned by
`tests/test_hub_coherence_runtime.py::TestCapturedFactMediation::test_facts_scoped_to_declared_ids_only`
(seam-instrumented; cited as companion) and empty-selector UNRESOLVED
semantics by
`tests/test_hub_coherence.py::TestEvaluate::test_empty_selector_ledger_is_unresolved_not_violated`.
Established behavior recorded: the mediation seam
(`hub/coherence/evaluate.py::_mediated_call`) hands evaluators only the
package, the declared subject root and the scoped facts; path containment
sits in `hub/coherence/evaluators.py::_extract` (digest at run: see below).

### coh-rt-01 — immutable runtime (DG02-U-032)

Isolated receipt: **8 passed**. Scenario ("tag-only image rejected before
assertions run") genuinely asserted by
`tests/test_hub_coherence_launcher.py::TestLauncherValidation::test_tag_only_image_rejected`
(validate-time rejection),
`::test_bad_digest_rejected`,
`::test_name_tag_with_digest_accepted` (negative control),
`tests/test_hub_coherence_container.py::TestContainerExec::test_launch_rejection_is_exit30_before_assertions`
(rejection lands BEFORE assertions run),
`::test_registry_digest_mismatch_rejected_before_run`,
`::test_ref_digest_mismatch_with_declared_pin_rejected`, and the profile
registry contract in
`tests/test_coherence_image_identity.py::TestExecutionProfilesRegistry::test_resolve_profile_and_mismatch`
+ `::test_unknown_profile_unresolvable`. Pure qualification — no gap, no new
control. Named NOT_RUN: "production invocation" digest pinning on a
deployed runner (the batch's own note: a passing fixture does not attest a
deployed runner).

### coh-rt-02 — launcher-validated isolation (DG02-U-033)

Isolated receipt: **14 passed**. Scenario 1's rejection classes are each
asserted at the launcher boundary
(`tests/test_hub_coherence_launcher.py::TestLauncherValidation`):
`test_root_user_rejected`, `test_missing_user_rejected`,
`test_writable_rootfs_rejected`, `test_cap_drop_missing_rejected`,
`test_cap_add_forbidden`, `test_host_network_rejected`,
`test_non_none_network_rejected`, `test_writable_mount_rejected`,
`test_host_socket_bind_rejected`, `test_unbounded_scratch_rejected`;
acceptance side `test_valid_config_yields_effective_context` and the
enforced-args proof `TestLauncherPodmanArgs::test_args_enforce_isolation`.
Scenario 2 ("self-report not trusted") is asserted directly by
`test_self_report_mismatch_rejected` (mismatch between claimed and effective
context is a launch failure) and `test_self_report_agreement_accepted`
(negative control). Pure qualification — no gap, no new control.

### coh-rt-03 — default-deny network (DG02-U-034)

Isolated receipt: **14 passed**. The clauses bind across three seams:
structural default-deny
(`tests/test_hub_coherence_runtime.py::TestStaticDefaultDeny::test_no_network_module_imported_anywhere`),
the capture-step semantics of the approved external lookup
(`::TestCapturedFactMediation` 4 nodes: bound fact satisfies, mismatch
violates, unbound is UNRESOLVED-never-SATISFIED, null digest binds nothing;
`::TestCapturedFactContent` 4 nodes: digest-verified capture content,
tamper/missing/traversal rejected) and the enforced boundary
(`tests/test_hub_coherence_launcher.py`: `test_non_none_network_rejected`,
`test_host_network_rejected`, `test_args_enforce_isolation`).
New row-binding control
`tests/test_coh_rt_qualification.py::TestCohRt03DefaultDenyNetwork::test_a_network_grant_is_rejected_and_the_derived_args_carry_no_network`
(real `validate_launch` refusal + derived `--network=none`) and
`::test_a_denied_lookup_is_recorded_and_never_satisfies` (the denied lookup
is recorded on the ledger row and the dependent required assertion is never
SATISFIED). **Named NOT_RUN:** a live in-container egress attempt and its
per-attempt recording — kernel-level denial is the launcher's enforced
network namespace and cannot be manufactured against this service's
in-process seams; the enforced-context proof above is the boundary evidence.

### coh-rt-04 — least-privilege secrets (DG02-U-035)

Isolated receipt: **6 passed**. Scenario 2 (redaction before sealing;
unredacted secret is an evidence error) genuinely asserted by
`tests/test_hub_coherence_runtime.py::TestSecretRedactionAtSeal` (3 nodes).
Scenario 1 (non-grantee cannot access; secret absent from its evidence and
logs) had only a seam-instrumented fact-scope control
(`::TestCapturedFactMediation::test_facts_scoped_to_declared_ids_only`) and
the structural env reader audit
(`::TestStaticDefaultDeny::test_environ_read_only_by_the_signing_module`) →
new real-call control
`tests/test_coh_rt_qualification.py::TestCohRt04LeastPrivilegeSecrets::test_a_granted_secret_is_absent_from_a_non_grantee_s_rows_and_evidence`
(a secret granted to one capability: its grantee consumes it while the
non-grantee stays UNRESOLVED on its own unbound fact; the secret appears in
no non-grantee row and in no non-grantee sealed object; the real redaction
path keeps it out of the grantee's own sealed evidence too — with a
non-vacuity assertion that the value was genuinely exercised). Named
NOT_RUN/SHOULD: short-lived credential issuance is a SHOULD-level property
of the credential issuer, outside this service's seams.

### coh-rt-05 — bounded execution (DG02-U-036)

Isolated receipt: **8 passed**. Limit configuration is enforced at the
launcher (`test_missing_limit_rejected`, `test_bad_limit_rejected`,
`test_unbounded_scratch_rejected`) and the kill path targets the recorded
container id
(`tests/test_hub_coherence_launcher.py::TestLauncherKillTarget::test_timeout_kills_by_cid_not_image`);
timeout and output overflow map to ERROR-class exits
(`tests/test_hub_coherence_container.py::TestContainerExec::test_timeout_maps_to_exit32`,
`::test_output_overflow_maps_to_exit32`,
`::test_timeout_surfaces_error_not_pass`) and evaluator-count exhaustion is
an ERROR-execution condition
(`tests/test_hub_coherence_exitcodes.py::TestExitCodeSweep::test_32_execution_error`).
Pure qualification — the "limit exhaustion is ERROR, not PASS" clause is
genuine in the cited nodes; no new control. Named NOT_RUN: real-container
kill/overflow measurement (the real-podman nodes in
`TestLauncherRun` require a locally built `localhost/devgate-coherence`
image, absent on this host — they self-skip rather than pass and were not
cited for this row).

### coh-rt-06 — built-in evaluators for the initial runtime (DG02-U-037)

Isolated receipt: **14 passed** (replacing the batch's module-level
aggregates with node-level receipts). Scenario ("repository supplies
executable evaluator → rejected as unapproved; only allowlisted built-ins
execute") genuinely asserted by
`tests/test_hub_coherence_allowlist.py::TestPlannerEvaluatorAllowlist`
(4 nodes: all built-ins accepted, repository evaluator rejected at
planning, overlay swap rejected, malformed shape rejected),
`tests/test_hub_coherence_assertion_schema.py::TestEvaluatorAllowlistPreserved`
(2 nodes),
`tests/test_hub_coherence_conformance.py::TestFixtureD_Bypass::test_unapproved_evaluator_rejected_at_planning`
+ `::TestOverlayCannotWeaken::test_unapproved_evaluator_rejected`, and the
execution-level
`tests/test_hub_coherence.py::TestEvaluate::test_unapproved_evaluator_unresolved`
(UNRESOLVED `unapproved-evaluator` — never executes). "Bundled inside the
pinned image by digest" is bound at the image boundary
(`tests/test_hub_coherence_container.py::TestContainerfile::test_from_is_digest_pinned`)
and "no network and no secrets by default" by the two
`TestStaticDefaultDeny` nodes; version-family rejection (foreign/retired
`api_version`, foreign package schema version) by
`tests/test_hub_coherence_compat.py::TestForeignVersionIsRefused::test_foreign_request_api_version_is_refused_by_the_cli`
+ `::test_foreign_package_schema_version_is_refused`. No new control needed.

### coh-rt-07 — writable output handling (DG02-U-038)

Isolated receipt: **11 passed** (node-level receipts replacing the batch's
module aggregates). Scenario ("killed while writing → no complete canonical
result, ERROR-class, never a truncated pass") genuinely asserted by
`tests/test_hub_coherence_runtime.py::TestAtomicArtifactExport` (3 nodes:
interrupted seal and interrupted result emit leave no canonical partial;
emit is complete-or-absent) and
`tests/test_hub_coherence_container.py::TestContainerExec`:
`test_missing_result_bundle_is_error`, `test_unparseable_result_is_error_not_pass`,
`test_no_result_file_is_error_not_pass`,
`test_noncontract_exit_code_is_error`,
`test_staged_request_written_atomically` (atomic staged request),
`test_outputs_inside_mount_source_rejected`. The "only writable filesystem"
clause is bound by
`tests/test_hub_coherence_launcher.py::TestLauncherPodmanArgs::test_every_writable_target_is_bounded`
+ `::TestLauncherValidation::test_writable_mount_rejected`. No new control
needed.

### coh-dec-01 — single decision precedence matrix (DG02-U-039)

Isolated receipt: **15 passed** (node-level receipts replacing module
aggregates). The matrix itself is genuine in
`tests/test_hub_coherence.py::TestResult` (5 nodes) and the mixed-run
scenario ("simultaneous crash and violation", both classes visible,
repeatable) in `tests/test_hub_coherence_decision.py` (6 nodes). The
"exit code and result disagree" scenario is genuinely asserted by
`tests/test_hub_coherence_schema.py::TestErrorEnvelopes::test_exit_result_disagreement_is_error_for_caller`
(note: not in the spec's named modules for this row — recorded as a naming
discrepancy). The bijection sentence ("every decision state to exactly one
exit code") and determinism were unasserted → new controls
`tests/test_coh_dec_qualification.py::TestCohDec01DecisionMatrix`
(3 nodes: single-valued matrix with deterministic repeats; every published
exit code maps to exactly one decision state; ERROR dominates FAIL and never
resolves permissively). **Established behavior recorded honestly:** the
frozen matrix keys the ERROR state's five documented exits (30/31/32/33/40)
by error class — `hub/coherence/result.py::decide` maps each error CLASS to
exactly one exit — so "exactly one exit code" holds per (decision,
error-class) pair, which is what the requirement's own scenario table
publishes. No fix was forced; the wording tension is left for the lead.

### coh-dec-02 — structured error envelopes (DG02-U-040)

Isolated receipt: **8 passed** (node-level receipts). Genuine clause nodes:
`tests/test_hub_coherence_schema.py::TestErrorEnvelopes::test_null_identities_not_fabricated`
(scenario 1: null identities, no invented digest),
`::test_error_is_never_pass_or_advisory`,
`::test_malformed_request_yields_envelope_not_traceback`,
`::test_error_envelope_validates_against_frozen_schema`,
`tests/test_hub_coherence_exitcodes.py::TestExitCodeSweep::test_30_invalid_input`
and `::test_40_protocol`, plus
`tests/test_hub_coherence_decision.py::TestCrashDecisionMatrix::test_crash_envelope_validates_against_frozen_schema`.
Scenario 2's second THEN ("exits 40 with an envelope **naming the supported
versions**, before any resolver runs") was asserted only for the exit code →
new control
`tests/test_coh_dec_qualification.py::TestCohDec02StructuredErrorEnvelopes::test_an_unsupported_protocol_envelope_names_the_supported_versions`
(real CLI on a `v99` request: exit 40, `error.class == "protocol"`, reason
contains `supported: devgate.spec-coherence/v1`, every identity field
explicitly null — no resolver ran).

### coh-dec-03 — canonical versus envelope separation (DG02-U-041)

Isolated receipt: **10 passed** (node-level receipts). Canonical exclusion
of the nondeterministic fields is genuinely asserted by
`tests/test_hub_coherence_schema.py::TestErrorEnvelopes::test_canonical_result_has_no_attestation_fields`
(`timestamp`, `duration_ms`, `hostname` absent) with canonical-profile
stability in `tests/test_hub_coherence.py::TestCanon` (5 nodes) and
`::TestResult::test_canonical_no_error_field_nonnull`; replay determinism by
`tests/test_hub_coherence_conformance.py::TestFixtureA::test_coherent_pass_and_deterministic`
and
`tests/test_hub_coherence_decision.py::TestCrashDecisionMatrix::test_repeated_crash_runs_yield_the_same_decision`.
The scenario's "two runs on different hosts at different times" clause was
unasserted → new control
`tests/test_coh_dec_qualification.py::TestCohDec03CanonicalVersusEnvelope::test_host_and_environment_differences_never_change_the_canonical_decision`
(two real CLI runs under different HOSTNAME/TZ/LANG environments: canonical
result bytes and decisions identical; no run-envelope field reaches the
payload). Named NOT_RUN: literal two-host execution — the environment seam
varies exactly the dimensions the requirement names as envelope content.

### coh-dec-04 — exit code contract (DG02-U-042)

Isolated receipt: **12 passed** (node-level receipts). Scenario 1 (full
sweep: one fixture per exit code, documented code, matching decision state,
parseable result/envelope, the published table) is genuinely asserted by
`tests/test_hub_coherence_exitcodes.py::TestExitCodeSweep` (9 nodes:
0/10/20/30/31/32/33/40 + the real-CLI exit-33 shapes) with the caller
contract ("use both exit code and parsed result") in
`tests/test_hub_coherence_schema.py::TestErrorEnvelopes::test_exit_result_disagreement_is_error_for_caller`.
Scenario 2 ("promotion is blocked and the blocked reason cites the error
class, not a violation count") and the Stage-0 clause ("MUST NOT be
reported as a coherence authorization") were unasserted → new controls
`tests/test_coh_dec_qualification.py::TestCohDec04ExitCodeContract::test_an_enforced_error_blocks_promotion_citing_the_error_class`
(a real enforced-stage exit-32 run whose envelope carries the VIOLATED row
beside the ERROR; the consumer gate
`hub/coherence/consumer_policy.promotion_verdict` refuses with
`sealed-decision-not-promotion-pass: decision='ERROR'` — the error class,
never a violation count; the full `hub/coherence/attest.verify_promotion`
seam refuses the run) and `::test_an_inventory_mode_run_is_never_a_coherence_authorization`
(stage-0 run is ERROR, `attest.required(0, …)` is False — never signed,
never an authorization; contrast `attest.required(3, …)` True).
**Established behavior recorded honestly:** through
`attest.verify_promotion` an ERROR run is refused earlier, at the artifact
verification step (`missing-artifact` — an ERROR envelope carries no
attestation), so the error-class reason surfaces at the design's named
decision-level gate (`consumer_policy`, applied by every consumer "before
advancing a candidate"). No fix forced; recorded for the lead.

### coh-dec-05 — finding sort order and stability (DG02-U-043)

Isolated receipt: **5 passed** (node-level receipts). The existing
`tests/test_hub_coherence.py::TestResult::test_findings_sorted` asserts only
assertion-ID order of two findings (weak for the clause),
`tests/test_hub_coherence_conformance.py::TestFixtureE_Nondeterminism::test_unordered_traversal_is_stable`
pins traversal-order stability at the manifest layer, and
`TestCrashDecisionMatrix::test_repeated_crash_runs_yield_the_same_decision`
pins whole-result replay. The sort chain and the "byte-identical findings
arrays" clause were unasserted → new controls
`tests/test_coh_dec_qualification.py::TestCohDec05FindingSortOrder::test_permuted_finding_orders_produce_identical_canonical_results`
(the real `result.build`/`to_canonical` over permuted finding orders: bytes
identical; the chain assertion pins assertion ID → subject location →
finding key at every tie-break level) and
`::test_two_runs_over_identical_inputs_produce_identical_findings_arrays`
(two real CLI runs: identical findings arrays). Scope note: finding-key
DERIVATION stability is the coh-assert-06 family (another lane's scope) and
is deliberately not duplicated here.

## File digests (SHA-256, as run)

```text
5edbe5eedadd016c2cf77aba98e4e1a727184e8b0e88952de130151a0128f772  tests/test_coh_eval_qualification.py
7c3187352706e76d4af82f6b28a7dee2d223855ad142aaa750c368f93791e565  tests/test_coh_rt_qualification.py
90a5c0d62506d9be4d605a20717ac59cea580eb83dff1b74662d7ed623b2be74  tests/test_coh_dec_qualification.py
```

Code the controls exercise (binding digests as run):

```text
71c7eafad5804bc735c196eecc4eaab177d4decce9ee973b3d648e1d7e8a15c5  tests/fixtures/coherence/fixtures.py
37e71ebb92a013396a43eb307437fc27fafcde28af0e09e03c5c4beef36d4daa  hub/coherence/evaluate.py
c804a617e7fe078e9ef9eca59e277fe6a3cd85a8df68b9bb4ea0cbb901189353  hub/coherence/evaluators.py
457ae174632adc1edc32af7664f85036a1c6d62fdec873116cb3a16af642380b  hub/coherence/result.py
22b0989b84082127295e68fd083d07f0515a8afab84276c054c5041b86af5dc4  hub/coherence/plan.py
2406723de6b505fe9209f5e76d8d5b6f1196f7d4e3f242ae68b70b8ec09b11b9  hub/coherence/consumer_policy.py
b34caaef6446e2e09879aa7529dcd49ce956bd1fc091893dcb29fc2ae62d62ee  hub/coherence/attest.py
d74e0d72c530da92328ac5fb669a4cfd920c03101dafcb56e1640c444e7faa5f  hub/coherence/evidence.py
8b05365210d27b8f95fbfafead62fc858645041fff5c6e1a17b834f8738d64fa  hub/coherence/launcher.py
8cac9c0f5a48941617cd27ebb92baddc9f96ec40d13818dfd400035355ec746f  hub/coherence/context.py
```

**Tree state as run:** HEAD `d357c7c` with concurrent lanes' uncommitted
work present (including an uncommitted change to
`hub/coherence/evaluators.py` — digest above is the AS-RUN working-tree
content, not a committed blob). This package writes only its own directory
and the three new test modules; every receipt above binds to the digests
listed here, and the lead re-runs the selections at the landing commit.

## Historical evidence assessment

None of DG02-U-026..043 is an accepted requirement-specific historical
bundle with an expected digest. Their review chains cite batch-003/004
finding documents and a bundle-manifest digest — review evidence, not
accepted requirement-specific bundles. The acceptance conjunct (class D) is
therefore preserved on every row and is the ceremony's to close:
requirement-specific bundle → independent acceptance → ledger row + spec
state edit in one commit → state gate. The class-A conjunct is preserved
verbatim as a historical observation (verified first-hand above). No
transition is submitted here and no history was invented.

## Verification receipts

```text
# qualification suites (this package)
python3 -m pytest tests/test_coh_eval_qualification.py -q                 10 passed
python3 -m pytest tests/test_coh_rt_qualification.py -q                    3 passed
python3 -m pytest tests/test_coh_dec_qualification.py -q                   9 passed

# per-row isolated receipts (18 runs; node selections in the row map source)
coh-eval-01 4 passed   coh-eval-02 8 passed   coh-eval-03 4 passed
coh-eval-04 6 passed   coh-eval-05 5 passed   coh-eval-06 5 passed
coh-rt-01   8 passed   coh-rt-02  14 passed   coh-rt-03  14 passed
coh-rt-04   6 passed   coh-rt-05   8 passed   coh-rt-06  14 passed
coh-rt-07  11 passed   coh-dec-01  15 passed  coh-dec-02   8 passed
coh-dec-03 10 passed   coh-dec-04  12 passed  coh-dec-05   5 passed

# cited-node selection run (evidence-nodes.txt, 138 nodes)
PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
                                                                      138 passed (8.3s)
                                     (re-run at closeout: 138 passed (8.5s),
                                      module digests unchanged)

# closeout re-runs (the two suite failures this package caused)
python3 -m pytest tests/test_spec_catalog.py::test_sprint_plans_cover_the_published_requirements_and_change_packages tests/test_spec_traceability.py::test_bundled_specs_have_traceable_ids_and_no_external_game_framework_pointer -q
                                                                      2 passed
python3 -m pytest tests/test_coh_eval_qualification.py tests/test_coh_rt_qualification.py tests/test_coh_dec_qualification.py -q
                                                                     22 passed

# OpenSpec strict validation and index (this package adds a change package)
openspec validate --all --strict                        103 passed, 0 failed
python3 scripts/spec_index.py --write                   wrote openspec/INDEX.md
python3 scripts/spec_index.py --check                   OK — INDEX.md matches
                                                        the generator (regenerated
                                                        here; see routed item 3)

# full suite
python3 -m pytest tests -p no:cacheprovider -q
                                    4 failed, 2550 passed, 5 skipped,
                                    249 subtests (251s) — failures below

# gates over the delta
python3 tests/gen_floors.py          OK — 197 suites, 2559 tests (floors hold;
                                     NO expected-counts.json write — read-only mode)
node scripts/guardrails-scan.mjs     rc 0 (72 warnings, non-blocking; pattern scan clean)
node scripts/semantic-scan.mjs       rc 0 (semantic scan clean)
bash scripts/silent-success-scan.sh  rc 0
node scripts/schema-health-check.mjs rc 2 (SKIPPED — no database configured)
python3 scripts/regression_check.py --all --pre-commit                rc 0
python3 scripts/failure_registry_check.py                             rc 0 (119 entries)
python3 scripts/game_regression.py --all --pre-commit                 rc 1 — 5 issues,
                                                                     none in this delta
                                                                     (pre-existing matches
                                                                     in hub/coherence_view.py
                                                                     and fleet-manager)
python3 scripts/gen-checksums.py verify   VERIFY OK — 174 checksums match (as run)
python3 scripts/spec_traceability.py      rc 0 — 281/329 covered, advisory
```

**Full-suite failures (4) and their ownership:**

1. `tests/test_spec_catalog.py::test_sprint_plans_cover_the_published_requirements_and_change_packages`
   and
   `tests/test_spec_traceability.py::test_bundled_specs_have_traceable_ids_and_no_external_game_framework_pointer`
   — **this package's in-flight directory at run time** (the suite ran while
   only `evidence-nodes.txt` existed). The package is now complete
   (`proposal.md`, `sprint-plan.md`, `tasks.md`, `evidence.md`); both tests
   re-run green after closeout (see below).
2. `tests/test_registry_hygiene_qualification.py::test_the_complete_committed_tree_carries_only_the_named_historical_host_data`
   — **outside this delta**: `docs/runner-monitor-monitor-hub.md` (committed
   content) now carries the host address `10.0.2.100`, which postdates the
   hub lane's named-finding set. Routed to the lead (hub family).
3. `tests/test_pi_extension_adapter.py::test_pi_extension_carrier_accepts_and_refuses`
   — **environment/tooling**: the pinned `tsx@4.23.15` runtime is not
   installed on this host ("pi was not tested"); the test fails rather than
   skips by design. Game/pi family; routed to the lead.

## Routed to the lead (outside this package's write scope)

1. **The ceremony** for all eighteen rows: sealed requirement-specific
   bundles, independent acceptance, ledger rows + spec state edits, state
   gate. Both sealed acceptance conjuncts (D1/D2) stay verbatim until then.
2. **`tests/expected-counts.json` floor rows (NOT written here):**
   `test_coh_eval_qualification` (10 tests),
   `tests/test_coh_rt_qualification` (3), `tests/test_coh_dec_qualification`
   (9). `python3 tests/gen_floors.py` passes read-only without them (floors
   only guard shrinkage); `gen_floors.py --update` would add them but also
   rewrite the file this package may not touch.
3. **`CHECKSUMS.sha256` and `openspec/INDEX.md`**: `CHECKSUMS.sha256` was
   regenerated by a concurrent lane during this work (verify passed, 174
   entries, as run) and is not touched here — the lead regenerates and
   commits it at landing. `openspec/INDEX.md` was regenerated by this
   package (`spec_index.py --write` → `--check` OK) because the package adds
   a change package; with three concurrent lanes adding packages, the lead
   re-runs `python3 scripts/spec_index.py --write` at the landing commit.
4. **Scope discrepancy in the campaign brief:** the named "cache-lookup vs
   full reevaluation" and "month-old replay" gaps belong to `coh-ctx-05`,
   `coh-ev-04` and `coh-ctx-03` (DG02-U-051/055/049) — the coh-ctx/ev/
   game-reg lane's rows. None of DG02-U-026..043 carries them; nothing was
   done on them here (their families are out of scope by the concurrency
   rule).
5. **Spec naming discrepancies** (publication-time material, not touched):
   `coherence-evaluation`'s Verification column points coh-eval-04 at
   `test_hub_coherence_allowlist.py`/`test_hub_coherence_traceability.py`,
   which assert other requirements' behavior (the genuine nodes are the
   conformance `TestPlanningTraceability` class and the assertion-schema
   module); coh-eval-03's named module asserts adoption display, not ledger
   accounting. Consider updating the Verification columns at archive time.
6. **Two recorded wording/behavior notes** (no fix forced): coh-dec-01's
   "every decision state to exactly one exit code" holds per (decision,
   error-class) pair — the ERROR state spans five documented exits by class;
   and coh-dec-04's error-class block reason surfaces at the
   `consumer_policy` decision gate while `attest.verify_promotion` refuses
   an unsigned ERROR run earlier with `missing-artifact`.
7. **Named NOT_RUN items**: cross-host determinism (coh-eval-01), live
   in-container egress measurement (coh-rt-03), deployed-runner digest
   pinning (coh-rt-01), real-container kill/overflow measurement (coh-rt-05,
   no local image), short-lived credential issuance (coh-rt-04, SHOULD),
   literal two-host envelope divergence (coh-dec-03).

No ledger rows, no spec `Status:` edits, no commits, no pushes.

# Evidence — mon, session, and rule qualification (2026-12-05)

Working head `d357c7c` for the red-first and per-row isolated runs, then
`fd4d4ed` (the lead landed concurrent wave 1 mid-session) for the final
cited-node selection run and re-validation. Python 3.14.10, bash, node v20+
(the schema gate under real `node`), a real hub HTTP server on loopback, and
the real shipped scripts/templates/docs. The tree carried the concurrent
lanes' uncommitted deltas during these runs (`scripts/game_regression.py` and
other packages in flight) — every cited node is re-proven at `fd4d4ed` + this
package's delta in the selection run below. This record qualifies current
behavior for 18 rows and **proposes no ledger transition** — the lead performs
the ceremony after independent acceptance. No spec `Status:` line,
`openspec/state-ledger.jsonl`, `tests/expected-counts.json`, or other change
package was touched.

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
Classes: **RECEIPT-SEALED** = the row's own genuine tests now have an
isolated row-bound passing receipt (the sealed "no isolated receipt" conjunct
is answered; the acceptance conjunct stays with the lead). **REAL-GAP-FIXED**
= a real behavioral/doc gap reproduced red and fixed (registry entry).
**REAL-GAP-CONTROLLED** = a real behavioral hole now controlled (no fix
needed, or fix routed). **CEREMONY-ONLY** = every named conjunct is the
lead's acceptance ceremony or historical citation — preserved verbatim, with
row-bound test receipts provided so a bundle can be sealed.

| Row | Req | Sealed conjuncts (verbatim, in disposition order) | What each needed / what was done |
|---|---|---|---|
| DG02-U-044 | mon-enroll-01 | "module-level success is not an isolated row-specific behavioral receipt"; "no canonical requirement-specific evidence bundle with an accepted expected digest was identified; the review seal is not a closure bundle" | (1) isolated row-bound run of the row's own nodes — **RECEIPT-SEALED**, 5 passed, plus a new control asserting the recorded identity the named tests only send; (2) lead's ceremony — preserved |
| DG02-U-045 | mon-alert-01 | same two verbatim | (1) **RECEIPT-SEALED** 5 passed + a new independent control of the full `(repo, check-class, runner)` dedupe key and affected-repo routing; (2) preserved |
| DG02-U-046 | mon-monitor-hub-01 | same two verbatim | (1) the named tests do NOT establish the runbook requirement (the batch-004 review was right) — **REAL-GAP-CONTROLLED**: first behavioral controls of the runbook/off-repo contract, 6 passed with support nodes; (2) preserved |
| DG02-U-165..170 | session-01..06 | "No accepted requirement-specific evidence bundle and trusted expected digest was discovered"; "No candidate lifecycle transition is proposed" | both conjuncts per row are the lead's ceremony — **preserved verbatim**; row-bound behavioral receipts provided (this package's per-row node mapping: 9/9/9/4/8/3 passed) because the batch-016 receipt carries no per-row test IDs |
| DG02-U-173 | mon-tc-01 | "No independently accepted requirement-specific evidence bundle and trusted expected digest was found."; "No lifecycle transition is proposed."; "The original roster supplies no commit citation."; "One named selector skipped because symlink creation requires a Windows privilege unavailable in this run." | (1)(2)(3) lead's ceremony / historical citation — preserved; (4) **answered on this platform**: the named selector runs genuinely on Linux and passes in the row's isolated set (5 passed) |
| DG02-U-174..178 | mon-tc-02..06 | "No independently accepted requirement-specific evidence bundle and trusted expected digest was found."; "No lifecycle transition is proposed."; "The original roster supplies no commit citation." | all three per row preserved; row-bound receipts provided (4/6/4/5/5 passed) |
| DG02-U-068 | rule-config-01 | "The schema scenario names schema-contract.json. The shipped gate reads schema-health.json, so the specified filename did not activate validation."; "No accepted requirement-specific closure bundle and expected digest linked to the cited claim in the reviewed tree." | (1) **REAL-GAP-FIXED** red-first (`FAIL-4c371782`): the specified filename now activates real validation; (2) lead's ceremony — preserved |
| DG02-U-069 | rule-fresh-01 | "The specified disabled-by-default skip notice did not appear. A successful scan of enabled families does not satisfy the fresh-install scenario."; "No accepted requirement-specific closure bundle and expected digest linked to the cited claim in the reviewed tree." | (1) **REAL-GAP-CONTROLLED, fix routed**: reproduced red verbatim; the forced fix collides with a shared test file's premise (details below) — adjudication is the lead's; (2) preserved |
| DG02-U-001 | fleet-add-01 | "changed-file range does not establish an in-range requirement source marker"; "test reference is present but no row-bound passing test result is sealed"; "canonical row-specific evidence bundle and accepted expected digest remain absent; this batch seal records the review disposition only"; "fleet walkthrough unit test passes, but its contract test does not independently verify every operational walkthrough requirement" | (1) unprovable history — preserved verbatim, UNPROVEN permanently; (2) **RECEIPT-SEALED** (the row's named walkthrough node isolated, 1 passed); (3) lead's ceremony — preserved; (4) **REAL-GAP-CONTROLLED**: an independent contract control now verifies every operational walkthrough requirement (4 passed) |

No row in this package is claimed closed. Rows whose named conjuncts are all
ceremony/history stay UNPROVEN until the lead's sealed bundle + independent
acceptance + ledger row + spec state edit; nothing here manufactures that
history.

## Red-first — defects reproduced before any change

### rule-config-01 — the inert specified filename (2 failed, 10 passed)

At head `d357c7c` with the additive test module present and
`scripts/schema-health-check.mjs` UNMODIFIED:

```text
PYTHONPATH=.:tests python3 -m pytest tests/test_mon_session_rule_qualification.py -q
4 failed, 8 passed, 1 xfailed
```

Red at HEAD (the two rule-config-01 nodes):

```text
test_the_specified_schema_contract_filename_activates_validation
E   AssertionError: [schema-health-check] No database configured — SKIPPED
    (exit 2, not a pass).
E     [schema-health-check] To enable: create <project>/.guardrails/
    schema-health.json with {"adapter": "...", "expected_columns": [...]}
E   assert 2 == 0
```

A project following the scenario's specified `.guardrails/schema-contract.json`
got NO validation — the declared adapter and expected columns never ran
(`Missing column: t.c` was never reachable from the specified filename), and
two disagreeing declarations silently validated against one of them:

```text
test_two_disagreeing_schema_contract_files_fail_closed
E   AssertionError: assert 'disagree' in
    '[schema-health-check] Missing column: t.zzz … Deploy blocked.'
```

(The other two reds in that run were fixture bugs in the new module's fake
issues API — fixed in the module, not product defects; the mon-alert,
mon-monitor-hub and fleet controls were green at HEAD against unmodified
product code.)

### rule-fresh-01 — the missing fresh-install skip notice (reproduced red)

A fresh consumer layout (submodule `.devgate/` carrying the SHIPPED baseline
byte-identical, no project overlay) running the real scan:

```text
silent-success-scan: 4 enabled family(ies); scanning …/fresh-SM0r

silent-success-scan: OK — every detected marker is allowlisted or excluded
(0 allowlisted, 0 excluded by family exclude_globs, 0 allowlist entr(ies)).
exit=0
```

The specified "no families enabled … — skipping" notice does NOT appear —
exactly the sealed conjunct ("The specified disabled-by-default skip notice
did not appear. A successful scan of enabled families does not satisfy the
fresh-install scenario."). The cause is the shipped
`.guardrails/prevention-rules/silent-success-rules.json`, which ships four
families `enabled: true` (`go_return_nil_after_ignored_error`,
`python_pass_todo_body`, `python_inline_swallowed_exception`,
`python_todo_in_shipped_service`) — a fresh consumer therefore scans with
live families (one of them over `*.py`) and can go red on its first run,
against the requirement's own "Fresh installs are green" and the scan
script's header ("EVERY family ships enabled:false"). The reproduction
control is kept in the module as a named xfail (it runs every suite, red),
because the forced fix is not this package's to land (below).

## Fixes landed (registry entry carries `fix_commit: "pending"`)

| Registry id | Row | Fix |
|---|---|---|
| `FAIL-4c371782` | rule-config-01 (DG02-U-068) | `scripts/schema-health-check.mjs::loadProjectConfig` resolves the project config from the scenario's specified `.guardrails/schema-contract.json` AND the documented `.guardrails/schema-health.json` (identical declarations are one contract stated twice; disagreeing declarations fail closed with a named error). The specified filename now activates real validation (a missing column is reported; a real column passes) and every documented behavior is unchanged: `tests/test_schema_health_config.mjs` 7/7 and `tests/test_schema_health_exitcodes.py` 7/7 green after the fix. Regression guard scoped to `scripts/schema-health-check.mjs`: the old sole-path resolution line must not reappear. |

**Truth decision, stated honestly:** the scenario's promise is the contract —
a config at the specified filename SHALL activate validation — so the gate
was wrong, not the spec. The documented `schema-health.json` name keeps
working because AGENTS.md, the shipped overlay tests and existing consumers
depend on it. Which name becomes canonical in the docs is routed to the lead
(both are in the project-root `.guardrails/` overlay the requirement body
names; the requirement body says "schema contracts").

## Per-requirement evidence

Node IDs below are exact pytest node ids; the full cited set is
[evidence-nodes.txt](evidence-nodes.txt) (101 nodes) and its selection run is
recorded in the receipts. Every isolated run below was executed at head
`d357c7c` + the then-current concurrent delta, and the whole cited set was
re-proven at `fd4d4ed` + this delta.

### mon-enroll-01 — talk-home enrollment (DG02-U-044)

Named tests read first: `tests/test_hub_registry.py::test_enrollment_token_
one_time` (one-time consumption, replay refused) and `::test_heartbeat_token_
issue_and_revoke` (issue/verify/revoke, verifier cleared), plus
`tests/test_hub_enroll_heartbeat.py`'s `test_enroll_happy_path` (HTTP
enrollment, one-time replay 401) and `test_heartbeat_cycle_and_revoke`
(heartbeats, wrong token 401, revoked 401) — genuine behavioral coverage of
the requirement's enforcement clauses over the real hub. Isolated run:
**5 passed**. New control
`test_enrollment_records_the_full_runner_identity` (real `/enroll` intake):
the recorded runner identity is exactly name, repo, labels, host alias —
the scenario clause the named tests send but never assert.

### mon-alert-01 — deduplicated outbound alerts (DG02-U-045)

Named tests read first: `tests/test_hub_alerts.py::test_jsonl_log_appended`,
`::test_first_alert_files_new_issue`, `::test_recurrence_comments_not_new_
issue`, `::test_dedupe_by_different_runner` — genuine. Isolated run:
**5 passed** including the new
`test_the_alert_dedupe_key_is_repo_check_class_runner_and_files_on_the_
affected_repo`: through the real `hub.alerts.GitHubIssueNotifier` against a
local fake issues API, five alerts prove the key is `(repo, check-class,
runner)` in every component (same key recurrence → comment, never a second
issue; changed class, changed repo, or changed runner each open their own),
the issue lands on the AFFECTED repo (all writes are outbound API calls — no
inbound path is exercised or needed), and every alert appends to the
append-only JSONL log on the alerts volume.

### mon-monitor-hub-01 — monitor-hub duties stay off-repo (DG02-U-046)

The batch-004 review was right that `tests/test_hub_main.py` and
`tests/test_hub_services.py` do not establish the requirement (they cover
credential handling: `test_no_token_branch_says_so_loudly`,
`test_load_enrollment_tokens_refuses_placeholder_and_says_why`,
`test_hub_services.py::test_no_secret_leaks_in_services_responses` — cited as
support, 3 passed). The requirement itself had NO behavioral control. Three
new controls (**6 passed isolated**):
`test_the_runbook_alone_documents_every_monitor_hub_machine_duty` (each duty
the scenario names documented on the hub machine: persistent volume, GitHub
API token minted into the chmod-600 env drop-in, enrollment tokens into the
same drop-in, loopback-or-LAN-only bind with the enforced fail-closed
boundary, linger, quadlet daemon-reload/start — and every quick-reference
step names the machine it runs on),
`test_no_runbook_step_reads_a_secret_from_this_repository` (the "Nothing in
this repository is a secret" contract; every `chmod 600` target lives outside
the repo tree; enrollment tokens are minted on the hub machine; the example
carries placeholders only; no command writes a secret into the repo tree),
and `test_the_monitor_hub_surfaces_carry_no_committed_credential_token_or_
host_detail` (runbook + every `templates/runner-monitor/` file scanned for
token values, credentialed URLs, private hostnames and host IPs outside
documentation space; the runbook's one named container-internal constant is
the hygiene control's pinned non-fleet value). **Named reading recorded:** the
scenario's "no step requires … opening an inbound firewall rule" is read as
no inbound path into the owner's environment; the runbook's only firewall
step is the port-scoped, enrolled-runner-hosts-scoped rule on the hub machine
itself (its wording is what the control pins), and the bind is
loopback-or-LAN-only under the enforced boundary.

### session-01..06 — the game session brain (DG02-U-165..170)

`tests/test_game_session_start.py` read in full (real `scripts/
game_session_start.py` subprocesses, real `sessions.jsonl` appends, real
`spec_gap_scan.py` / `scene_inventory.py` reports): every node maps to a
named scenario. The batch-016 receipt carries NO per-row test IDs, so this
package built the per-row mapping and ran each row's set isolated:

| Row | Req | Nodes (tests/test_game_session_start.py::) | Result |
|---|---|---|---|
| U-165 | session-01 | `test_a_valid_work_manifest_is_accepted_and_logged_once`, `test_an_unknown_field_is_refused_and_nothing_is_logged`, `test_a_missing_required_field_is_refused`, `test_an_unknown_kind_is_refused`, `test_a_non_utc_opened_at_is_refused`, `test_a_manifest_that_does_not_parse_is_refused_not_crashed`, `test_a_non_object_manifest_is_refused`, `test_a_capture_block_without_a_stream_id_is_refused`, `test_the_capture_rule_is_conditional_not_unconditional` | 9 passed |
| U-166 | session-02 | `test_play_under_determinism_with_a_seed_is_accepted`, `test_play_under_determinism_without_a_seed_is_refused`, `test_play_under_determinism_with_a_blank_seed_is_refused`, `test_play_under_determinism_off_needs_no_seed`, `test_an_undeclared_determinism_key_means_off`, `test_play_in_a_root_without_a_game_manifest_is_refused`, `test_work_without_a_game_manifest_proceeds_with_an_unknown_banner`, `test_a_non_boolean_determinism_flag_cannot_be_read`, `test_shell_and_opencode_carrier_adapters_accept_and_refuse` | 9 passed |
| U-167 | session-03 | `test_the_work_advisory_carries_every_block`, `test_an_absent_phase_lists_no_gates`, `test_a_declared_capture_names_the_inspection_surface`, `test_the_play_advisory_has_no_gap_line_and_a_screen_pointer`, `test_an_unreadable_registry_reads_as_unknown`, `test_registry_advice_is_scope_filtered_and_skips_resolved`, `test_guardrailsignore_filters_advice_only`, `test_play_advisory_renders_evaluated_screen_inventory_report`, `test_registry_hit_surfaces_seed_and_stream_id_join_tags` | 9 passed |
| U-168 | session-04 | `test_a_valid_work_manifest_is_accepted_and_logged_once`, `test_a_reopened_session_appends_a_second_row`, `test_the_log_directory_is_created`, `test_a_play_row_carries_seed_and_stream_id` | 4 passed |
| U-169 | session-05 | `test_the_gap_line_counts_what_the_scanner_gates_on`, `test_the_gap_number_is_read_not_recomputed`, `test_a_report_for_another_root_is_unknown`, `test_a_malformed_report_is_unknown`, `test_a_report_that_is_not_the_scanners_shape_is_unknown`, `test_an_absent_report_is_unknown_never_zero`, `test_an_explicit_gap_report_path_is_honoured`, `test_spec_gap_scan_write_report_feeds_brain_default_path` | 8 passed |
| U-170 | session-06 | `test_a_refusal_is_two_and_a_malfunction_is_one`, `test_no_manifest_supplied_cannot_say`, `test_the_machine_result_carries_the_advisory_and_the_gap` | 3 passed |

Both sealed conjuncts per row are preserved verbatim (see the historical
assessment): these receipts give the lead's bundle its per-test records; they
are not the accepted bundle themselves.

### mon-tc-01..06 — runner toolchain requests (DG02-U-173..178)

The batch-017 receipt's own `row_test_ids` were re-run per row, isolated, at
this delta (the row's named selectors — nothing re-mapped):

| Row | Req | Selectors (from batches/batch-017/test-receipt.json) | Result |
|---|---|---|---|
| U-173 | mon-tc-01 | `tests/test_hub_toolchain_requests.py::test_vocab_is_the_spec_list_and_derived_counts_agree`, `::test_vocab_negatives_create_no_rows`, `tests/test_hub_toolchain_requests_wire.py::test_refusal_is_not_echoed_with_the_bad_value`, `tests/test_runner_toolchain_probe.py::test_python_is_python3_and_pip_is_the_module_not_the_binary`, `::test_gpp_is_never_inferred_from_gcc` | **5 passed** — including the selector batch-017 SKIPPED ("symlink creation requires a Windows privilege unavailable in this run"): it runs genuinely on this Linux platform (stub interpreter + probe under the fixed bounds) and passes, so that conjunct now has a passing row-bound receipt |
| U-174 | mon-tc-02 | `tests/test_hub_toolchain_requests.py::test_request_row_shape_matches_the_schema`, `::test_same_lane_same_tool_is_one_row`, `tests/test_hub_toolchain_requests_wire.py::test_concurrent_identical_reports_yield_one_row`, `::test_an_unassigned_lane_gets_null_rather_than_an_empty_requirement` | 4 passed |
| U-175 | mon-tc-03 | `tests/test_hub_operator_auth.py::test_credential_classes_closed`, `::test_operator_decide_approve`, `::test_replay_nonce`, `::test_negative_control_heartbeat_token_refused`, `::test_negative_control_builder_refused`, `::test_negative_control_mc_write_key_refused` | 6 passed |
| U-176 | mon-tc-04 | `tests/test_hub_operator_auth.py::test_concurrent_decisions`, `::test_idempotent_decision`, `::test_expired_nonce`, `::test_deny_requires_note` | 4 passed |
| U-177 | mon-tc-05 | `tests/test_hub_toolchain_evidence.py::test_build_evidence_moves_approved_to_built_and_stores_the_triple`, `::test_digest_plus_clean_probe_fulfills`, `::test_digest_with_the_tool_still_missing_stays_built`, `::test_digest_under_the_operator_credential_is_refused`, `::test_digest_under_a_heartbeat_token_is_refused` | 5 passed |
| U-178 | mon-tc-06 | `tests/test_hub_toolchain_record.py::test_stale_request_is_not_reported_as_healthy`, `tests/test_hub_toolchain_requests.py::test_coverage_goes_stale_by_age_not_by_a_written_flag`, `::test_probe_failed_needs_the_spokes_own_words`, `tests/test_hub_toolchain_evidence.py::test_a_stale_lane_does_not_converge_on_its_last_good_report`, `::test_probe_failed_coverage_never_converges` | 5 passed |

### rule-config-01 — configuration lives in the project overlay (DG02-U-068)

Red-first and fix above. Post-fix nodes: the three new controls
(`test_the_specified_schema_contract_filename_activates_validation` — the
specified filename drives real validation in BOTH directions (real column
passes, missing column reports `Missing column: t.c`, exit 1);
`test_the_documented_schema_health_filename_still_validates`;
`test_two_disagreeing_schema_contract_files_fail_closed`) plus
`tests/test_schema_health_exitcodes.py` (7 nodes: skip=2, unusable=1,
cold-install=2, real failure=1 / real pass=0, deploy dispatch) — **10 passed**.
`tests/test_schema_health_config.mjs` runs outside pytest (node):
**7/7 ok, exit 0** — its "skip names the config surface" check still matches
the skip message. **Named residual:** that mjs file's header comment still
says schema-health.json is the "only" configuration surface — comment
staleness in a shared test file this package may not edit; routed.

### rule-fresh-01 — fresh installs are green (DG02-U-069)

Reproduction above; the control
`test_a_fresh_consumer_with_no_overlay_gets_the_skip_notice` is in the module
as a named xfail (runs every suite; currently red = xfailed). **Why the fix
is not landed here:** the forced fix (the shipped baseline ships
`enabled: false` for all families) breaks three nodes of the existing shared
`tests/test_silent_success_gate.py`, whose premise is the opposite
(`test_devgate_tree_itself_passes_with_live_families` asserts "4 enabled
family(ies)"; `test_planted_swallowed_exception_fails_the_gate` and
`test_allowlisted_hit_is_accepted_but_reported` copy the shipped rules into
their fixture as the enabling overlay). The repo's two contracts are in
direct conflict: `tests/test_silent_success_overlay.py::
test_no_overlay_is_baseline_only` locks that a no-overlay consumer runs the
bundled baseline's enabled families, and rule-fresh-01 requires a no-overlay
consumer to see the no-families-enabled skip notice — jointly implying the
SHIPPED baseline must carry zero enabled families, which contradicts the
canary's self-gate liveness (an fw-* audit finding) and the rules-file header
corrected in `74731bf` ("four families ship enabled"). Editing
`tests/test_silent_success_gate.py` is outside this package's write scope
(shared test file). Both options and the exact nodes are routed to the lead.
Row stays UNPROVEN with both conjuncts preserved verbatim.

### fleet-add-01 — documented N+1th runner procedure (DG02-U-001)

Isolated run of the row's named test
`tests/test_template_supply_chain.py::TestFleetAddRunnerWalkthrough::
test_add_a_runner_walkthrough_and_discoverability` — **1 passed** (the
row-bound receipt the disposition recorded as missing). The real hole was the
next conjunct: that "contract test" is three substring probes ("https://",
"SSH", "EnvironmentFile") plus a no-IPv4 regex — it verifies almost none of
the operational walkthrough requirements. The new module's independent
contract control verifies EVERY one against the shipped
`templates/runner/add-a-runner.md` and `templates/runner/self-hosted-runner.container`
(**4 passed**):
`test_the_walkthrough_covers_every_operational_add_runner_requirement`
(shared-entrypoint bind-mount and "Do NOT fork the entrypoint"; dedicated
work volume `devgate-runner-<project>-work:/_work`; the token command writes
EXACTLY the env file the shipped quadlet's `EnvironmentFile=` reads; chmod
600; registration + verification (`daemon-reload`, `start`, the runners API,
`podman logs`, "Listening for Jobs"); durability section restoring
`.runner`/`.credentials`/`.credentials_rsaparams`),
`test_the_walkthrough_documents_both_submodule_transport_options` (public →
HTTPS, "Zero credential needed"; private → SSH with a per-repo deploy key),
`test_the_walkthrough_is_secret_free_with_role_placeholders_only` (no token
value, no credentialed URL, no host IP outside documentation space, no
private hostname; every github.com reference is the OWNER/REPO placeholder),
`test_the_walkthrough_honors_base_own_01_and_points_to_private_infra` (no
line instructs editing inside `.devgate/`; the private infra repo pointer;
README discoverability re-asserted independently). The existing shared test
was NOT edited.

## Historical evidence assessment (task 5.3 / all rows)

Preserved verbatim, per row — never claimed here:

- Every row's acceptance conjunct:
  "no canonical requirement-specific evidence bundle with an accepted expected
  digest was identified; the review seal is not a closure bundle"
  (U-044/045/046), "No accepted requirement-specific evidence bundle and
  trusted expected digest was discovered" (U-165..170), "No independently
  accepted requirement-specific evidence bundle and trusted expected digest
  was found." (U-173..178), "No accepted requirement-specific closure bundle
  and expected digest linked to the cited claim in the reviewed tree."
  (U-068/069), "canonical row-specific evidence bundle and accepted expected
  digest remain absent; this batch seal records the review disposition only"
  (U-001). Each closes only through the lead's ceremony: sealed
  requirement-specific bundle → independent acceptance → ledger row + spec
  state edit in one commit → state gate.
- "No candidate lifecycle transition is proposed" / "No lifecycle
  transition is proposed." (U-165..178) — no transition is submitted by this
  package.
- "The original roster supplies no commit citation." (U-173..178) — the
  roster's empty citation is historical; no test creates it. UNPROVEN
  permanently as a historical conjunct.
- "changed-file range does not establish an in-range requirement source
  marker" (U-001) — the cited range `d743784c..4f6f3bc6` is immutable; a
  marker added today cannot establish an IN-RANGE marker. UNPROVEN
  permanently as a historical conjunct.
- "One named selector skipped because symlink creation requires a Windows
  privilege unavailable in this run." (U-173) — NOT historical: answered on
  this platform by a passing isolated run (above). The lead's bundle may cite
  that receipt; the conjunct text is quoted here for the record.

No history was invented; no absent conjunct is claimed.

## File digests (SHA-256, at the recorded runs)

```text
3457acd841552844814b2b20afbfeb418c9cb47371660016900ddba9928810a6  scripts/schema-health-check.mjs   (changed by this package)
74abba2232d9115935b898a188a5c3f7e1b0e91b9b954472ceaea264af234d90  tests/test_mon_session_rule_qualification.py  (new)
c8cef34c5479755f698b594814ef5e7593d3af18964becb4435c5d481512fcd3  scripts/game_session_start.py
78ae1cb0b3f35ed7bb4add84ead7d895b962ad4f7ed56586cae930cd02f54abe  hub/alerts.py
65e5de504b431e7ce9fb342f6ad87aa0c6af48d6951b47a8a2c0a3c5779583d0  hub/registry.py
df634e63fca1a7ca09ce17c543bc69e8b7bef79a38c6e3b2546a5601f397b757  hub/server.py
f49dd640a4909ae3612ed0121767395b8e098f2f5c2363fbaf2fbc75364703bb  docs/runner-monitor-monitor-hub.md
3ee08ae5a9ceef13bf470d1b791a71ce1d640e35422da40302fd727273d7a3c4  templates/runner/add-a-runner.md
37fa168c1c45d6fc7c64dcaf08cdcd41edb2f8e36274cd81734e68d9404f4b9d  templates/runner/self-hosted-runner.container
6d5e9fd2a2b31b6b6cc79843d11ba9e07f78b2c768d4d8857e9158deda424204  templates/runner/README.md
3ed7263b4ef7f7a6f90789f91d4884d8b613af4a9810d625a4bb126268a89101  tests/test_hub_registry.py
dfc9c1bc54a6c148f55fdc4b7173c7c663069fa783656c67d5a451bc7bca8bbc  tests/test_hub_enroll_heartbeat.py
95e7580e66e400dc7c02310476c16c0dd46f33d7ac9db7a0c0ef53e800f335b0  tests/test_hub_alerts.py
c1e7e19327b8c0e226f56f1f76b7d881013f266ce6fb0e5821730d1b6a7b07e7  tests/test_hub_main.py
21ae1453d90475320fea1b51222e7f1eed5dee57a6f078a0a74f85a35dc79dda  tests/test_hub_services.py
66e1d52328eb0e4b9b5bc74641bb358b6b73fc9e5ca4caed3b79681b41f44eb6  tests/test_game_session_start.py
6c6b1f7d93b3ba7f99390b3b2fd47c37d699e0b51220a6e1c3db14bd7f123554  tests/test_hub_toolchain_requests.py
1d53acc6c1869467f34630de7114c805ab39e6fc7da311332c5f3cccd5e17589  tests/test_hub_toolchain_requests_wire.py
6ccdae8b6ee5e61fe8a64bc005caccbbfbe54c8ccd84c57cac545a9da346519d  tests/test_runner_toolchain_probe.py
b54dc8bbe83118da08993098ff5821594b7917e1092ee2ee3b1945441e9a9529  tests/test_hub_operator_auth.py
3f7505edc5d4ef1f25e051d4f5a9f2105d33a983e6c62fc2463b7bf881a64e56  tests/test_hub_toolchain_evidence.py
999db8a0ed3dcb90b44baa2319c805f028d9e34fd0b03ae731467ed46d179948  tests/test_hub_toolchain_record.py
c0344b8ad194639cce5a9ff0069dfcec88a10ac586d887ddc990381360325b3d  tests/test_schema_health_exitcodes.py
5f6a3b318d872bed800e3fa6a4a2cf29151e361fa15d5cdc51ffc8fa31fcdfea  tests/test_template_supply_chain.py  (carries the concurrent
    wave-1 lane's landed additions at fd4d4ed; the cited walkthrough node is
    unchanged by them)
```

## Verification receipts

```text
# red-first (head d357c7c + delta, gate UNMODIFIED)
PYTHONPATH=.:tests python3 -m pytest tests/test_mon_session_rule_qualification.py -q
                                                                          4 failed,
                                                                          8 passed,
                                                                          1 xfailed
# post-fix module run (head fd4d4ed + delta)
PYTHONPATH=.:tests python3 -m pytest tests/test_mon_session_rule_qualification.py \
  tests/test_schema_health_exitcodes.py -q                   19 passed, 1 xfailed

# rule-fresh-01 reproduction (real scan, fresh-consumer layout, no overlay)
bash .devgate/scripts/silent-success-scan.sh      "4 enabled family(ies); scanning …"
                                                  exit 0 — NO skip notice (red)

# per-row isolated runs (head d357c7c + delta)
mon-enroll-01 (5 nodes)                                    5 passed
mon-alert-01 (5 nodes)                                     5 passed
mon-monitor-hub-01 (6 nodes)                               6 passed
session-01/02/03/04/05/06 (9/9/9/4/8/3)            all passed (41 nodes)
mon-tc-01..06 (5/4/6/4/5/5)                        all passed (29 nodes)
fleet-add-01 (5 nodes)                                     5 passed

# cited-node selection run (evidence-nodes.txt, 101 nodes)
PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
                                                  101 passed (head fd4d4ed
                                                  + this delta, 8.95s)

# shared gate scripts after the fix
node tests/test_schema_health_config.mjs                    7/7 ok, exit 0
python3 scripts/failure_registry_check.py                   121 merged entries,
                                                            0 errors (carries
                                                            FAIL-4c371782 with
                                                            fix_commit pending)
python3 scripts/spec_index.py --write && … --check         INDEX.md regenerated
                                                            (this package's row
                                                            added), check OK
openspec validate --all --strict                            105 passed, 0 failed
python3 scripts/regression_check.py --all --pre-commit      0 over hard limit,
                                                            0 scope gaps
node scripts/semantic-scan.mjs                              clean (rc 0)
bash scripts/silent-success-scan.sh                         OK (this repo's
                                                            enabled families)
python3 scripts/gen-checksums.py generate && … verify       174 checksums,
                                                            VERIFY OK
```

**Full-suite honesty (moving tree):** an initial
`python3 -m pytest tests -q -x` snapshot (151 s) stopped at
`tests/test_registry_hygiene_qualification.py::test_the_complete_committed_tree_carries_only_the_named_historical_host_data`
— **1 failed, 1931 passed** — and the failure is NOT this package's delta:
the failing control's findings name `openspec/changes/qualify-dg02-coh-eval-
rt-dec-gaps/evidence.md` and `openspec/changes/qualify-dg02-zig-base-fw-
screen-gaps/evidence.md`, two wave-1 packages landed at `6d65d86` whose
evidence quotes the runbook's named container-internal address literal, which
that control's exclusion list does not cover. This package's files carry no
host-IP literals precisely to avoid that trap (and its test module sits in
the `tests/` exclusion). Routed to the lead.

The complete run at the final state (262 s, `fd4d4ed` + this delta + the
concurrent lanes' in-flight files):

```text
python3 -m pytest tests -p no:cacheprovider -q
3 failed, 2577 passed, 5 skipped, 1 xfailed, 249 subtests passed
```

Attribution of the three failures, checked one by one — none is this
package's delta at handoff:

1. `test_the_complete_committed_tree_carries_only_the_named_historical_host_data`
   — the wave-1 evidence-file literals above (routed; fixing needs either
   those packages' wording or that control's shared test file — both outside
   this lane's scope).
2. `test_spec_catalog.py::test_sprint_plans_cover_the_published_requirements_and_change_packages`
   and 3. `test_spec_traceability.py::test_bundled_specs_have_traceable_ids_and_no_external_game_framework_pointer`
   — both now name ONLY the concurrent coh-ctx lane's half-created package
   `qualify-dg02-coh-ctx-ev-game-reg-gaps` (missing `sprint-plan.md` /
   `tasks.md` at the time of the run; that lane is mid-write). This package
   passes both: its index link was added by the documented
   `python3 scripts/spec_index.py --write` regeneration done here
   (`--check` OK). The two reds are transient and resolve when that lane
   completes its package.

The `1 xfailed` is this package's named rule-fresh-01 reproduction (by
design, see above).

## Routed to the lead (outside this package's write scope)

1. **Stamp `FAIL-4c371782`** (`fix_commit: "pending"`) with the landing SHA.
2. **`tests/expected-counts.json`** — one floor row needed:
   `"test_mon_session_rule_qualification": <gen_floors value>` (13 collected
   nodes; regenerate with `python3 tests/gen_floors.py --update`, which also
   recomputes any concurrent lane's rows).
3. **rule-fresh-01 adjudication (DG02-U-069)** — the shipped-baseline vs
   canary contradiction. Option A (spec side): the four families ship
   `enabled: false`; requires reworking three nodes of the shared
   `tests/test_silent_success_gate.py` (exact nodes: `test_planted_swallowed_
   exception_fails_the_gate`, `test_allowlisted_hit_is_accepted_but_reported`,
   `test_devgate_tree_itself_passes_with_live_families` — the fixture must
   synthesize its enabling overlay instead of copying the shipped rules) and
   deciding where DevGate's own self-gate opt-in lives (standalone layout has
   one rules slot). Option B (canary side): amend the rule-fresh-01 scenario
   via spec delta — which changes what the sealed conjunct can close against.
   Also stale either way: `scripts/silent-success-scan.sh`'s header still
   claims "EVERY family ships enabled:false" while four ship enabled.
4. **The acceptance ceremony** for all 18 rows' bundle/transition conjuncts:
   sealed requirement-specific bundle (the per-row node records above are the
   per-test material) → independent acceptance → ledger row + spec state
   edit → state gate. Rows U-173..178 additionally need the roster-citation
   conjunct answered (historical; preserved) and U-001 its in-range source
   marker (historical; preserved).
5. **Schema config naming policy (DG02-U-068 residual)**: decide whether the
   docs standardize on `schema-contract.json` (the scenario's name) or
   `schema-health.json` (AGENTS.md + tests); the gate now honors both and
   refuses disagreeing dual declarations. Also the stale "only configuration
   surface" header comment in `tests/test_schema_health_config.mjs` (shared
   test file — not edited here).
6. **Complete-tree hygiene control breakage at HEAD** (pre-existing, from
   wave-1's landing): `tests/test_registry_hygiene_qualification.py::
   test_the_complete_committed_tree_carries_only_the_named_historical_host_data`
   fails on the two wave-1 `evidence.md` files that quote the runbook's named
   container-internal address. Fix is either their wording (other change
   packages — outside this lane's scope) or that control's exclusion/named
   set (a shared test file — outside this lane's scope).
7. **`CHECKSUMS.sha256`** regenerated here (174 entries, VERIFY OK); the
   delta includes one concurrent lane's in-flight `scripts/game_regression.py`
   digest — re-run `python3 scripts/gen-checksums.py generate` at the landing
   commit. **`openspec/INDEX.md`** was regenerated by this package's addition
   (`scripts/spec_index.py --write`, `--check` OK); it also picked up the
   concurrent coh-ctx lane's package row as the generator found it — the
   index is generated, so re-run `--write` at landing.

No ledger rows, no spec `Status:` edits, no commits, no pushes.

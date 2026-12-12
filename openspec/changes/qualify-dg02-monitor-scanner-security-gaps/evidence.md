# Evidence — monitor, scanner and security qualification (2026-12-05)

Working head `9cb8b2c` plus the uncommitted qualification delta. Python
3.14.10, node on PATH, real `curl` on PATH. Runs at 2026-12-05T05:4x–06:5xZ.
This record qualifies current behavior for rows 097–108 and **proposes no
ledger transition** — the lead performs the ceremony after independent
acceptance. No spec `Status:` line, `openspec/state-ledger.jsonl`, or other
change package was touched.

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../archive/2026-12-10-dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
Class labels: **PROVABLE-and-proven** = every behavioral conjunct the row
names is now bound to passing, cited controls; what remains is the acceptance
conjunct ("No accepted requirement-specific historical bundle and expected
digest were discovered") and its sealed-receipt twin — the lead's ceremony,
exactly the pipeline DG02-U-157..160 closed through. **PROVABLE-but-gap-remains**
= behavior proven but a named residual the ceremony does not create.
**UNPROVABLE** = a sealed historical-provenance conjunct ("provenance remains
rejected"); no test creates history.

| Row | Req | First sealed conjunct (verbatim) | Class |
|---|---|---|---|
| DG02-U-097 | rule-marker-01 | "Language-specific scaffold syntax and the historical accepted receipt need proof." | **PROVABLE-and-proven** (scaffold clause proven; the historical accepted receipt is the acceptance bundle the ceremony binds) |
| DG02-U-098 | mon-online-01 | "The reviewed tests do not establish the complete real dead-quadlet scenario and its historical receipt." | **PROVABLE-and-proven** (complete dead-quadlet now established at the real HTTP intake with real elapsed time; the receipt is the ceremony's) |
| DG02-U-099 | mon-queue-01 | "Match registered labels, apply per-repository thresholds and include the required alert details." | **PROVABLE-and-proven** (red-first fix landed) |
| DG02-U-100 | mon-gates-01 | "Prove default-branch selection and unambiguous commit identification alongside a historical receipt." | **PROVABLE-and-proven** (red-first fix landed; the receipt is the ceremony's) |
| DG02-U-101 | mon-drift-01 | "An hourly-schedule case exceeds one period plus grace; per-workflow schedule handling needs implementation." | **PROVABLE-and-proven** (red-first fix landed) |
| DG02-U-102 | gate-tscn-01 | "The cited historical range lacks a sealed requirement-specific test receipt." | **PROVABLE-and-proven** (every scenario clause cited; the sealed receipt is the ceremony's) |
| DG02-U-103 | gate-rstest-01 | "The cited historical range lacks a sealed requirement-specific test receipt." | **PROVABLE-and-proven** (red-first fix landed; the sealed receipt is the ceremony's) |
| DG02-U-104 | gate-size-01 | "The cited historical range lacks a sealed requirement-specific test receipt." | **PROVABLE-and-proven** (red-first fix landed; the sealed receipt is the ceremony's) |
| DG02-U-105 | coh-sec-01 | "Establish named-path and invalid-input exit-class behavior through the complete service and accepted historical evidence." | **PROVABLE-and-proven** (complete-service controls land the named-path/exit-class clauses; the accepted historical evidence is the ceremony's bundle) |
| DG02-U-106 | mon-sec-01 | "The concurrency test permits 401 as well as the specified already_enrolled result for the losing request." | **PROVABLE-and-proven** (strict contract proven over real races; old permissiveness removed) |
| DG02-U-107 | mon-sec-02 | "A local stubbed harness does not establish CI-log behavior or accepted historical evidence." | **PROVABLE-but-gap-remains** (real script + real hub + real response: the output stream a CI log is made of carries no token; a HOSTED CI log capture is deployment evidence, **NOT_RUN** on this host; the Windows spoke `runner-enroll.ps1` is **NOT_RUN** on this platform) |
| DG02-U-108 | ci-sec-01 | "Establish valid commit provenance for templates/github-workflows/ and prove the remaining health-check, adjacent-version and secrets drop-in clauses." + "The cited templates/github/workflows/ path is absent and is not a commit range; provenance remains rejected." | **UNPROVABLE, permanently** — named absent conjuncts recorded below; the behavioral sub-clauses are nonetheless qualified (red-first fixes landed) and cited |

Every row also carries verbatim: **"No accepted requirement-specific
historical bundle and expected digest were discovered."** That conjunct is
closed only by the lead's ceremony (sealed requirement-specific bundle,
independent acceptance, ledger row + spec state edit) — as DG02-U-157..160
demonstrated. Nothing here claims it.

### DG02-U-108's absent conjuncts, verbatim (constraint 1: no history invented)

1. "Establish valid commit provenance for templates/github-workflows/ and
   prove the remaining health-check, adjacent-version and secrets drop-in
   clauses."
2. "No accepted requirement-specific historical bundle and expected digest
   were discovered."
3. "The cited templates/github/workflows/ path is absent and is not a commit
   range; provenance remains rejected."

The citation field is the literal `templates/github/workflows/` — a path that
does not exist (the shipped location is `templates/github-workflows/`) and not
a commit range. Per the campaign triage's historical-provenance class and the
DG-02 design rule, **the row stays UNPROVEN permanently**. No test creates
history and no historical claim was manufactured. Two lead actions ride with
this (outside this package's write scope): the closure-table pointer
correction in `openspec/specs/security-boundaries/spec.md` (Implementation
column: `templates/github/workflows/` → `templates/github-workflows/`) and
the ledger ceremony itself.

## Red-first — defects reproduced before any change

### DG02-U-099/100/101 — monitor contracts (14 failed, 6 passed at HEAD)

The two new modules were run against the unmodified hub:

```text
PYTHONPATH=.:tests python3 -m pytest \
  tests/test_monitor_contracts_qualification.py \
  tests/test_monitor_online_drift_qualification.py -p no:cacheprovider -q
14 failed, 6 passed in 9.73s
```

Failures: all four label-matching controls (same alert with an empty runner
list; unregistered label alerted; unlabeled run alerted; matched label not
named), the per-repository threshold override, the full-SHA/default-branch
control, the latest-conclusion control, the every-watched-branch control, the
complete dead-quadlet (test-harness token issue, then real staleness), and all
four schedule controls (hourly 2h silence silent, multi-day, explicit
period+grace, absent/unknown schedule). This reproduces batch-009's measured
findings and adds the hourly-schedule silence.

### gate-rstest-01 — `#[cfg(test)]` blanking swallowed production

Real scanner on real fixture trees (pre-fix `scripts/guardrails-scan.mjs`):

```text
=== single-line-opener exit 1
[GUARDRAILS][error] PREVENT-RS-UNWRAP api/h.rs:1 — unwrap
GUARDRAILS: 1 violation(s) found.
=== two-line-opener exit 1
[GUARDRAILS][error] PREVENT-RS-UNWRAP api/h.rs:1 — unwrap
[GUARDRAILS][error] PREVENT-RS-UNWRAP api/h.rs:6 — unwrap
GUARDRAILS: 2 violation(s) found.
=== out-of-line-mod exit 1
[GUARDRAILS][error] PREVENT-RS-UNWRAP api/h.rs:1 — unwrap
GUARDRAILS: 1 violation(s) found.
```

With `#[cfg(test)] mod tests {` on ONE line (file lines 2–4), production
line 5 was silently blanked: 1 violation instead of 2. With `#[cfg(test)] /
mod tests;` (a declaration, no body), production line 4 vanished the same way.
Both are false NEGATIVES — the gate went quiet on real violations. The
qualification module was red on exactly these two controls plus the size
naming controls before the fixes:

```text
python3 -m pytest tests/test_scanner_parsing_qualification.py -p no:cacheprovider -q
4 failed, 3 passed
```

### gate-size-01 — the naming list was an extension tuple

Pre-fix `_classify_file` (probe, real classifier):

```text
tests/foo_test.rs (300, 500)        ← should be (None, 600)
tests/thing.test.go (300, 500)      ← should be (None, 600)
tests/thing.spec.go (300, 500)      ← should be (None, 600)
tests/thing.test.py (300, 500)      ← should be (None, 600)
tests/thing_test.rs (300, 500)      ← should be (None, 600)
tests/test_thing.py (None, 600)     ✓
```

`*_test.rs`, `*.test.*` and `*.spec.*` — three of the requirement's six naming
forms — were judged at SRC_HARD (500). A 550-line `tests/thing_test.rs` was
flagged as an oversize SOURCE file: a false positive on tests and a silently
wrong limit.

### rule-marker-01 — the scaffold spoke all syntaxes at once

The qualification module against a throwaway copy carrying the HEAD
`scripts/findings_to_spec.py` (the new module fails the five per-language
scaffold controls; the three gate-recognition controls pass):

```text
5 failed, 4 passed in 0.23s
FAILED test_a_python_file_is_instructed_in_python_syntax
FAILED test_a_rust_file_is_instructed_in_slash_syntax
FAILED test_a_sql_file_is_instructed_in_dash_syntax
FAILED test_a_shell_file_is_instructed_in_hash_syntax
FAILED test_each_affected_file_is_instructed_in_its_own_syntax
```

The pre-fix scaffold emitted one generic blurb naming `// spec:`, `# spec:`
and `-- spec:` for every affected file — not "the target file's own syntax",
and un-followable for a finding spanning languages.

### mon-sec-01 — the old test really did accept a losing 401

Mutation probe: the duplicate-enrollment race run against a hub whose losing
decision was mutated to the token-error path, evaluated with the OLD
(pre-edit) assertion and the new strict contract on the same real outcome:

```text
mutated race outcomes: [(401, {'ok': False, 'error': 'unknown_or_revoked_token'}),
                        (200, {'ok': True, 'runner_name': 'dup', 'heartbeat_token': '…'})]
OLD permissive assertion accepts the mutated outcome: True
NEW strict contract accepts the mutated outcome: False -> one 200 and one 409
```

The implementation's loser path was already `409 already_enrolled`; the defect
was the TEST's permissiveness (the named gap), now removed from
`tests/test_hub_hardening.py` and pinned strict in the qualification module.

### ci-sec-01 — adjacent versions and the secrets drop-in

```text
python3 -m pytest tests/test_template_security_qualification.py -p no:cacheprovider -q
3 failed
  every digest pin needs its human-readable version adjacent:
    10× templates/gitlab-ci/*.yml image: ghcr.io/aiggp/devgate-runner@sha256:…
    templates/runner/self-hosted-runner.container:27 Image=ghcr.io/actions/actions-runner@sha256:…
  templates/runner/add-a-runner.md: the documented command writes
    ~/.config/containers/systemd/devgate-runner-<project>.secrets.env but the
    shipped unit reads ~/.config/containers/systemd/devgate-runner.secrets.env
    — the drop-in would never be consumed
```

The secrets mechanism had THREE documented name shapes
(`devgate-runner-<project>.secrets.env`, `<project>-runner.secrets.env`,
`devgate-runner.secrets.env`); the docs' verbatim command created a file the
shipped quadlet never reads. All three controls are green after the template
and doc fixes below. The immutable-pin audit itself is
tests/test_template_supply_chain.py (cited below) and was already green.

## Files

| File | Change | sha256 |
|---|---|---|
| `hub/monitor_policies.py` | new: queue label matching, per-repo thresholds, cron-derived per-workflow drift periods, the two checks | `5eb072905bab5cb984b5a6774f9a1411a3068ea24d359bb5e8b34bab1f4849d1` |
| `hub/monitor.py` | delegates queue/drift policy; full-SHA + latest-per-name gate alerts | `c1395191e8bdae0655b7df7ae24bf92dd46527a10a63b5f9bd12979c41c8bd3c` |
| `hub/config.py` | `queue_threshold_min_by_repo`, `drift_periods_min`, `drift_graces_min` (+ env parsing/validation) | `a6ff39497a1db6ae690a606b10052ccfcde54529a2eefa5ad9943200d56fe593` |
| `scripts/guardrails-scan.mjs` | `blankTestModulesRust`: attribute-line braces + out-of-line `mod x;` exit | `829d70c14547ea19b7135d5e919769d63d4947b82e3d795128aa1c435ac1114c` |
| `scripts/regression_sizes.py` | naming list per the requirement (`*_test.rs`, `*.test.*`, `*.spec.*`) | `97c2568fd60894cc483932be84a15b6d46dc440eb27aae1076c7cfb092f1aa1e` |
| `scripts/findings_to_spec.py` | per-target-file marker syntax in the scaffold | `47fd92c707e047dd243651daecca89627b153f7d9d1380548c3b818bcac70b5b` |
| `tests/test_monitor_queue_qualification.py` | new: 7 controls | `a1d538d42be0e46a0d659a868b0ca03f58f67cdd2be0a8a06b9d94d5dc46fc4d` |
| `tests/test_monitor_gates_qualification.py` | new: 4 controls | `2b06542ede41f25a861feb9bced2e0c041aeb52a145a881b5176930993184d97` |
| `tests/test_monitor_online_qualification.py` | new: 4 controls | `a38c990aeb1f234223af247ec1c5006639ca61ea56d82d86c5257a4c65c4c0e9` |
| `tests/test_monitor_drift_qualification.py` | new: 5 controls | `e9d24a3f2c4a5eed21a9f86fb0f5d2718fcb7183cb99cd357dc707936fd80f91` |
| `tests/test_hub_security_qualification.py` | new: 5 controls (mon-sec-01/02) | `977c99e6b4a8f83a907bcb251a48edbe176fb43f3b8e3b6bcb596e47005a59ff` |
| `tests/test_coherence_security_qualification.py` | new: 5 controls (coh-sec-01, complete service) | `aee5dcd3d66af1ab3c4d6ba3b2464b2701dce14a17eea833bff47d7b439e3d28` |
| `tests/test_scanner_parsing_qualification.py` | new: 7 controls (gate-tscn/rstest/size) | `abec739c35c77c0395a1833597272c48ef68887976271130f2eceefed0aa0ea9` |
| `tests/test_rule_marker_qualification.py` | new: 9 controls (rule-marker-01) | `5759a3c920d259e29b75cb4149a773b4a077601fc5bd31af410d5c4e3c7a7317` |
| `tests/test_template_security_qualification.py` | new: 3 controls (ci-sec-01 clauses) | `38be03ad17e7340ed7a9539d866421898ba9832783ceed935d4165e1ec8a3f0c` |
| `tests/test_hub_hardening.py` | losing-enrollment contract tightened to `already_enrolled` only | `54738b698acf05923f0d44290cae4dd2fb81488ca564a1067784f3298677b001` |
| `tests/test_hub_monitor.py` | queue fixture gains job labels; drift fixture states its period explicitly | `9e51f7d799195489c11bee9d0f16faac292ad502d449948c284486009519fee7` |
| `tests/test_hub_monitor_default_deny.py` | drift period explicit in the harness (conclusion law unchanged) | `93deaa06d26ce2ef057315174ff84ad8125919ecb0bd8e49088a7d1cd0d7ba0e` |
| `tests/test_hub_monitor_image.py` | run-id keying pin re-expressed under the registered-label contract | `24382725e7d42df15886df92af56650cb9bc7fe138563dd0cab404bc83da15a5` |
| `tests/mutation_battery_monitor_default_deny.py` | M7 anchor followed the drift site into `monitor_policies.py` | `6dba65714b01755adec3fb00b9708e3204cbd4d1e5eb57828036e55d8c81b71d` |
| `templates/gitlab-ci/*.yml` (10) | adjacent version record for the image pin | (one note block each) |
| `templates/runner/self-hosted-runner.container` | version/date record adjacent to `Image=` | `37fa168c1c45d6fc7c64dcaf08cdcd41edb2f8e36274cd81734e68d9404f4b9d` |
| `templates/runner/README.md`, `templates/runner/add-a-runner.md` | one canonical secrets-file name, matching the shipped unit | `6d5e9fd2a2b31b6b6cc79843d11ba9e07f78b2c768d4d8857e9158deda424204`, `3ee08ae5a9ceef13bf470d1b791a71ce1d640e35422da40302fd727273d7a3c4` |
| `tests/expected-counts.json` | +9 suite floor rows (fw-floor-01 wiring) | (9 added lines only) |
| `.guardrails/failure-registry.jsonl` | append-only: 9 entries, `fix_commit: "pending"` | `0ecdb158f43af5e7bd70a4d35fd9a905f24c2b1d64025da93b4021401d3d9a73` |
| `CHECKSUMS.sha256` | regenerated for the 5 changed tracked files | (see lead note) |

The monitor qualification modules were split from two larger drafts to stay
under the 300-line soft limit; their digests above are post-split.

## Behavioral qualification — commands and results

Repo-documented invocation from the repository root:

```text
$ PYTHONPATH=.:tests python3 -m pytest \
    tests/test_monitor_queue_qualification.py \
    tests/test_monitor_gates_qualification.py \
    tests/test_monitor_online_qualification.py \
    tests/test_monitor_drift_qualification.py -p no:cacheprovider -q
20 passed in 15.57s

$ python3 -m pytest tests/test_hub_security_qualification.py \
    tests/test_hub_hardening.py -p no:cacheprovider -q
11 passed in 5.33s

$ python3 -m pytest tests/test_coherence_security_qualification.py -p no:cacheprovider -q
5 passed in 0.25s

$ python3 -m pytest tests/test_scanner_parsing_qualification.py \
    tests/test_regression_sizes.py tests/test_guardrails_scan_node.py -p no:cacheprovider -q
30 passed in 0.97s

$ node tests/test_guardrails_scan.mjs ; echo exit: $?
exit: 0

$ python3 -m pytest tests/test_rule_marker_qualification.py \
    tests/test_findings_to_spec.py tests/test_spec_traceability.py -p no:cacheprovider -q
40 passed in 1.41s

$ python3 -m pytest tests/test_template_security_qualification.py -p no:cacheprovider -q
3 passed in 0.57s

$ python3 -m pytest tests -p no:cacheprovider -q
2366 passed, 243 subtests passed in 244.15s

$ PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
490 passed, 622 subtests passed in 11.35s
```

Every node ID cited below was extracted into
[evidence-nodes.txt](evidence-nodes.txt) and run as one selection (87 unique
node IDs):

```text
$ PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) \
    -p no:cacheprovider -q
87 passed in 26.79s
```

### Exact node IDs by requirement

Every node below passed in the runs above. New controls are named explicitly;
existing suite nodes are the requirement's pre-existing behavioral surface.

**mon-online-01** — API-offline, heartbeat-only stale, healthy, and the
complete real dead-quadlet (real `/enroll` + `/heartbeat` HTTP into a real
HubState registry, real elapsed staleness, alert naming runner and repo):

```text
tests/test_monitor_online_qualification.py::test_an_api_offline_runner_alerts_naming_the_runner_and_repository
tests/test_monitor_online_qualification.py::test_a_stale_heartbeat_alone_alerts_even_when_the_api_says_online
tests/test_monitor_online_qualification.py::test_a_healthy_runner_raises_nothing
tests/test_monitor_online_qualification.py::test_the_complete_dead_quadlet_scenario_heartbeats_stop_and_the_hub_alerts
tests/test_hub_monitor.py::test_check_runner_status_alerts_on_stale_heartbeat
tests/test_hub_monitor.py::test_check_runner_status_no_alert_when_healthy
```

**mon-queue-01** — registered-label matching (matched, unmatched,
unknown-label, no-labels, multiple-runner, threshold boundary), per-repo
override, alert details (repo, run, label, age):

```text
tests/test_monitor_queue_qualification.py::test_a_queued_run_for_a_registered_label_alerts_naming_repo_run_label_and_age
tests/test_monitor_queue_qualification.py::test_an_empty_runner_list_raises_no_queue_alert
tests/test_monitor_queue_qualification.py::test_a_queued_run_for_an_unregistered_label_does_not_alert
tests/test_monitor_queue_qualification.py::test_a_queued_run_whose_jobs_carry_no_labels_is_not_attributed
tests/test_monitor_queue_qualification.py::test_the_matching_label_is_named_when_several_runners_are_registered
tests/test_monitor_queue_qualification.py::test_the_threshold_boundary_alerts_at_the_threshold_and_not_just_under
tests/test_monitor_queue_qualification.py::test_a_per_repository_threshold_override_replaces_the_default
tests/test_hub_monitor.py::test_check_queue_drain_alerts_on_stalled_run
tests/test_hub_monitor.py::test_check_queue_drain_no_alert_for_fresh_run
tests/test_hub_monitor_image.py::test_queue_stall_uses_run_id_field
```

**mon-gates-01** — default-branch selection through the API, latest
conclusion per check name (re-run semantics), failure and timeout, every
watched branch, full-SHA commit identity:

```text
tests/test_monitor_gates_qualification.py::test_a_failure_on_the_resolved_default_branch_names_the_branch_and_the_full_sha
tests/test_monitor_gates_qualification.py::test_timed_out_is_reported_like_failure
tests/test_monitor_gates_qualification.py::test_the_latest_conclusion_wins_when_a_check_was_rerun
tests/test_monitor_gates_qualification.py::test_every_watched_branch_is_checked_and_named
tests/test_hub_monitor.py::test_check_gate_results_alerts_on_failure
tests/test_hub_monitor.py::test_check_gate_results_no_alert_on_success
```

**mon-drift-01** — hourly and multi-day schedules, failed scans, explicit
per-workflow period AND grace, absent/unknown schedule surfaced as
`drift_schedule_unknown`:

```text
tests/test_monitor_drift_qualification.py::test_an_hourly_schedule_two_hours_silent_alerts_naming_the_repo_and_last_run_time
tests/test_monitor_drift_qualification.py::test_a_multi_day_schedule_is_quiet_within_its_period_and_alerts_beyond_it
tests/test_monitor_drift_qualification.py::test_a_failed_scan_alerts_even_when_the_schedule_is_fresh
tests/test_monitor_drift_qualification.py::test_an_explicit_period_and_grace_configure_each_schedule
tests/test_monitor_drift_qualification.py::test_an_absent_schedule_is_surfaced_not_replaced_by_an_invented_window
tests/test_hub_monitor.py::test_check_drift_scan_alerts_on_overdue
tests/test_hub_monitor.py::test_check_drift_scan_alerts_on_failed
tests/test_hub_monitor.py::test_check_drift_scan_no_workflow_found
```

**mon-sec-01** — the exact duplicate-enrollment contract over real races (one
200, one `{"ok": false, "error": "already_enrolled"}` — never a token error),
with one and with two distinct valid tokens; body caps and idle SIGTERM are
the pre-existing hardening nodes:

```text
tests/test_hub_security_qualification.py::test_the_losing_duplicate_enrollment_receives_already_enrolled_never_a_token_error
tests/test_hub_security_qualification.py::test_the_loser_is_already_enrolled_even_with_two_distinct_valid_tokens
tests/test_hub_hardening.py::TestBodyCap::test_oversized_body_rejected_413
tests/test_hub_hardening.py::TestBodyCap::test_negative_content_length_rejected
tests/test_hub_hardening.py::TestBodyCap::test_invalid_content_length_rejected
tests/test_hub_hardening.py::TestBodyCap::test_normal_body_passes_cap
tests/test_hub_hardening.py::TestConcurrentEnroll::test_duplicate_enroll_is_atomic
tests/test_hub_hardening.py::TestSignalShutdown::test_sigterm_exits_promptly_while_idle
```

**mon-sec-02** — real `scripts/runner-enroll.sh` against a real hub process
(real curl, real response): the token from the real response appears nowhere
in stdout/stderr (the bytes a CI log captures), the 0600 env file holds it,
no other file under the host tree carries it; the registry at rest holds a
salted hash that verifies the token and nothing else; revocation removes the
verifier:

```text
tests/test_hub_security_qualification.py::test_a_real_enrollment_prints_no_token_material_to_its_output_streams
tests/test_hub_security_qualification.py::test_the_registry_at_rest_holds_a_salted_hash_not_the_token
tests/test_hub_security_qualification.py::test_revocation_removes_the_stored_verifier
tests/test_hub_registry_schema.py::TestRegistrySchemaMatchesCode::test_real_saved_registry_validates
tests/test_hub_registry_schema.py::TestRegistrySchemaMatchesCode::test_revoked_registry_validates
tests/test_hub_registry_schema.py::TestRegistrySchemaMatchesCode::test_schema_rejects_plaintext_token_field
```

**coh-sec-01** — through the complete service (`python3 -m hub.coherence
--request`): traversal/absolute/NUL/symlink inventory paths rejected as
invalid input (exit 30 class) with the offending path named; selector escape
UNRESOLVED with a stable containment reason; the planted host secret appears
nowhere in stdout, stderr, the result document, findings or any output file:

```text
tests/test_coherence_security_qualification.py::test_an_inventory_traversal_is_invalid_input_naming_the_escaping_path
tests/test_coherence_security_qualification.py::test_an_absolute_inventory_path_is_invalid_input_naming_the_path
tests/test_coherence_security_qualification.py::test_a_nul_bearing_inventory_path_is_invalid_input_naming_the_path
tests/test_coherence_security_qualification.py::test_a_symlinked_inventory_escape_is_rejected_before_its_target_is_read
tests/test_coherence_security_qualification.py::test_a_selector_that_escapes_the_subject_tree_is_unresolved_and_leaks_nothing
tests/test_hub_coherence_containment.py::TestInventoryContainment::test_relative_traversal_rejected_before_read
tests/test_hub_coherence_containment.py::TestSelectorContainment::test_selector_traversal_is_unresolved_not_read
```

**gate-tscn-01** — Godot text format (not XML: raw `<`/`&` survives), nested
node-path connection matched to the bare button name, orphan reported BY NAME
with exit 1:

```text
tests/test_scanner_parsing_qualification.py::test_a_scene_is_parsed_as_godot_text_not_xml
tests/test_scanner_parsing_qualification.py::test_an_orphan_is_reported_by_name_and_the_gate_exits_one
tests/test_scene_inventory.py::TestTscnParsing::test_valid_scene_parses_and_connected_button_is_not_orphaned
tests/test_scene_inventory.py::TestTscnParsing::test_orphaned_button_detected
tests/test_scene_inventory.py::TestTscnParsing::test_scan_project_passes_valid_scene
tests/test_scene_inventory.py::TestTscnParsing::test_scan_project_fails_orphaned_scene
```

**gate-rstest-01** — both opener forms blank only their module, production
before AND after stays gated with accurate line numbers, out-of-line
`mod tests;` does not blank production:

```text
tests/test_scanner_parsing_qualification.py::test_a_single_line_cfg_test_opener_blanks_only_its_module
tests/test_scanner_parsing_qualification.py::test_the_following_line_opener_blanks_only_its_module
tests/test_scanner_parsing_qualification.py::test_an_out_of_line_cfg_test_declaration_does_not_blank_production
tests/test_guardrails_scan_node.py::TestGuardrailsScanNodeSuite::test_node_suite_passes
tests/test_guardrails_scan_node.py::TestGuardrailsScanNodeSuite::test_the_zig_comment_section_actually_ran
```

**gate-size-01** — every naming form in the requirement's list judged at
TEST_HARD, non-test at the same size flagged at SRC_HARD, `tests/` and `test/`
both walked:

```text
tests/test_scanner_parsing_qualification.py::test_every_requirement_naming_form_is_judged_at_test_hard
tests/test_scanner_parsing_qualification.py::test_a_test_naming_form_in_a_test_directory_stays_under_test_hard_at_550
tests/test_regression_sizes.py::test_pytest_file_over_source_limit_stays_under_test_hard
tests/test_regression_sizes.py::test_oversize_test_file_is_flagged_at_test_hard
tests/test_regression_sizes.py::test_source_dirs_include_test_directories
```

**rule-marker-01** — `//`, `#`, `--` markers counted in BLOCKING mode per
language, and the scaffold instructs each affected file in its own syntax
(positive per language; negative: a `.py` target is never told `// spec:`):

```text
tests/test_rule_marker_qualification.py::test_a_python_hash_marker_counts_in_blocking_mode
tests/test_rule_marker_qualification.py::test_a_js_slash_marker_counts_in_blocking_mode
tests/test_rule_marker_qualification.py::test_a_sql_dash_marker_counts_in_blocking_mode
tests/test_rule_marker_qualification.py::test_a_python_file_is_instructed_in_python_syntax
tests/test_rule_marker_qualification.py::test_a_rust_file_is_instructed_in_slash_syntax
tests/test_rule_marker_qualification.py::test_a_sql_file_is_instructed_in_dash_syntax
tests/test_rule_marker_qualification.py::test_a_shell_file_is_instructed_in_hash_syntax
tests/test_rule_marker_qualification.py::test_each_affected_file_is_instructed_in_its_own_syntax
tests/test_rule_marker_qualification.py::test_the_scaffold_never_leaves_the_marker_id_empty
tests/test_spec_traceability.py::test_hash_marker_blocks_clean_when_present
tests/test_spec_traceability.py::test_dash_marker_covers_sql_or_lua_requirement
tests/test_spec_traceability.py::test_blocking_fails_on_uncovered
```

**ci-sec-01** (behavioral sub-clauses only; the ROW is UNPROVEN permanently —
see the absent conjuncts above):

```text
tests/test_template_security_qualification.py::test_every_pinned_image_records_its_human_readable_version_adjacent
tests/test_template_security_qualification.py::test_the_runner_monitor_healthcheck_probes_the_endpoint_the_hub_serves
tests/test_template_security_qualification.py::test_the_documented_secrets_dropin_is_one_canonical_form_the_units_parse
tests/test_template_supply_chain.py::TestActionPinning::test_every_uses_is_sha_pinned
tests/test_template_supply_chain.py::TestImagePinning::test_no_latest_tags_in_templates
tests/test_template_supply_chain.py::TestImagePinning::test_containerfile_froms_are_digest_pinned
tests/test_template_supply_chain.py::TestCanonicalSecretsMechanism::test_quadlets_declare_environment_file
tests/test_template_supply_chain.py::TestCanonicalSecretsMechanism::test_docs_do_not_instruct_raw_env_in_container_d
```

## Boundaries made explicit (NOT_RUN and verifier notes)

- **Hosted CI logs (mon-sec-02).** The tool-output surface is proven against
  the REAL hub response; a GitHub Actions log capture is deployment evidence
  and is **NOT_RUN** (no CI run on this host). `runner-enroll.ps1` (Windows
  spoke) is **NOT_RUN** on this platform.
- **systemd/quadlet runtime (ci-sec-01).** The secrets scenario is proven up
  to the unit boundary: the docs' verbatim command creates exactly the file
  the unit's `EnvironmentFile=` reads, and the drop-in parses under
  EnvironmentFile semantics. Generating/starting the quadlet is **NOT_RUN**
  (no systemd user manager in this sandbox); systemctl is stubbed in the
  enroll runs because a unit manager is a host side effect, not the behavior
  under test.
- **GitHub API transport.** Monitor controls drive the real MonitorLoop and
  real GitHubClient against the repo's own fake GitHub harness
  (tests/hub_monitor_harness.py); no live GitHub calls (none exist for these
  paths).
- **Cron derivation.** Periods are derived from the workflow file's own
  `cron:` entries (POSIX 5-field, dom/dow OR-semantics when both restricted);
  the maximum gap between consecutive scheduled instants over a 74-day window
  is "one scheduled period". Multiple schedules merge. Unparseable or absent
  schedules surface, never fall back.
- **Spoke composition (mon-online-01).** The dead-quadlet control posts real
  heartbeats over real HTTP to the real `/heartbeat` handler; the spoke
  helper's own payload contract is pinned by
  `tests/test_runner_enroll.py::test_heartbeat_posts_valid_json_and_exits_zero`.

## Mutation batteries (the changed surfaces re-verified)

```text
PYTHONPATH=.:tests python3 tests/mutation_battery_monitor_default_deny.py → 9/9 killed (M7 anchor re-pointed)
PYTHONPATH=.:tests python3 tests/mutation_battery_size_scope.py          → 4/4 killed
PYTHONPATH=.:tests python3 tests/mutation_battery_zig_comment.py         → 3/3 killed
PYTHONPATH=.:tests python3 tests/mutation_battery_image_state.py         → 42/42 killed
PYTHONPATH=.:tests python3 tests/mutation_battery_scan_view.py           → 16/16 killed
every negative control behaved in each battery
```

## Gates

```text
node scripts/guardrails-scan.mjs
  → pattern scan clean; 64 non-blocking warnings; exit 0

python3 scripts/regression_check.py --unstaged --pre-commit
  → no potential regressions; 0 over hard limit; 8 pre-existing oversize
    warnings; 69 soft-limit warnings; exit 0

python3 scripts/failure_registry_check.py
  → 99 merged entries; 0 error(s), 0 warning(s); exit 0

python3 scripts/check_manifest_join.py --repo .
  → OK — 1 join agrees in both directions (my 9 suites wired into
    tests/expected-counts.json floors)

python3 tests/gen_floors.py
  → OK — 173 suites, 2366 tests (floors hold)

python3 scripts/check_charset.py && python3 scripts/check_encoding.py && \
python3 scripts/check_corruption.py
  → all OK (2112 / 2103 / 2103 text files)

bash scripts/silent-success-scan.sh
  → OK; exit 0

python3 scripts/spec_traceability.py --root .
  → 281/329 covered; advisory only; exit 0

node scripts/semantic-scan.mjs
  → NOT_RUN as evidence: the typescript compiler API is unavailable, so the
    gate evaluated nothing (exit 1). Not counted as a pass (lead/tooling
    decision: install typescript or set DEVGATE_SEMANTIC_REQUIRED=0).

node scripts/schema-health-check.mjs
  → skips (no database configured); not counted as a pass

python3 scripts/gen-checksums.py generate && python3 scripts/gen-checksums.py verify
  → 168 checksums match; the diff updates exactly the 5 changed tracked files
```

File sizes: `hub/monitor.py` 433 and `hub/monitor_policies.py` 380 (under the
500 hard limit), the new test modules 157–234 lines (all under the 300 soft
limit). `tests/test_regression_sizes.py` (557) and the other pre-existing soft
warnings were not modified.

## Failure-registry entries (lead action required)

Nine append-only entries were written with `scripts/log_failure.py`, all with
`"fix_commit": "pending"` — **the lead stamps each with the landing SHA**:

| ID | Category | Defect |
|---|---|---|
| `FAIL-1027ebbc` | runtime/high | queue alerts ignored registered labels; one global threshold (mon-queue-01) |
| `FAIL-6ffafc99` | runtime/high | hardcoded 24h drift window replaced the workflow's schedule (mon-drift-01) |
| `FAIL-df4df98b` | runtime/medium | gate alerts used `sha[:8]` (mon-gates-01) |
| `FAIL-55e19017` | runtime/high | `#[cfg(test)]` blanking swallowed production (gate-rstest-01) |
| `FAIL-8d81fdb4` | test/medium | `*_test.rs`/`*.test.*`/`*.spec.*` judged at SRC_HARD (gate-size-01) |
| `FAIL-053cc833` | test/medium | scaffold spoke all comment syntaxes at once (rule-marker-01) |
| `FAIL-599c7d31` | test/medium | concurrency test permitted a losing 401 (mon-sec-01) |
| `FAIL-e4079477` | config/medium | three secrets-file name shapes; docs wrote a file the unit never reads (ci-sec-01) |
| `FAIL-aec2da7a` | config/low | digest pins without adjacent version records (ci-sec-01) |

## Historical evidence assessment (task 2.6)

Reviewed leads, none of which is an accepted requirement-specific historical
bundle with an expected digest:

- `openspec/changes/archive/2026-12-10-dg-02-evidence-ledger-reconciliation/batches/batch-009/`
  (findings, disposition, test receipt) — the measured observations this
  package's controls reproduce and close.
- `docs/qa/2026-10-24-*` narratives and the archived runner-monitor/registration
  designs — implementation leads, not accepted row evidence.
- The sealed row citations are commit ranges (rows 097–107) or, for row 108,
  the absent path `templates/github/workflows/`.

Task 2.6's ceremony — binding each historical claim to accepted
requirement-specific evidence and an expected digest, independently validating
the bundles, and submitting transitions to the state gate — is the LEAD's,
after independent acceptance of this evidence. **No transition is submitted
here and no history was invented.** The one row whose provenance is
structurally absent (DG02-U-108) is preserved UNPROVEN with its conjuncts
named verbatim above.

## Lead actions collected here

1. Stamp `fix_commit` on the nine registry entries.
2. `git add` the new tracked file `hub/monitor_policies.py`, re-run
   `python3 scripts/gen-checksums.py generate`, and commit `CHECKSUMS.sha256`
   with the change (it currently verifies over the tracked set; the new file
   joins the inventory once staged).
3. Correct the stale closure pointer in
   `openspec/specs/security-boundaries/spec.md`:
   `templates/github/workflows/` → `templates/github-workflows/` (spec-file
   edit, outside this package's write scope; the scenario text already names
   `templates/github-workflows`).
4. Ledger ceremony + spec state edits after independent acceptance.
5. Observation (out of family): `tests/test_dg02_batch_014_integrity` currently
   collects exactly AT its recorded floor (2); its floor row was left
   untouched, and a full `tests/gen_floors.py --update` would refresh six
   out-of-family rows (it would also LOWER that floor) — deliberately not run.

# Tasks — backfill-hub-uncited-bindings

Measured at `f339bf6` with `scripts/implementation_audit.py --root . --json`:
349 requirements, 767 scenarios, 25 **UNCITED-BINDING**, 0 TEST-MISSING,
0 SCENARIO-UNBOUND, 21 EVIDENCE-ONLY. Every cell below was decided by reading
the carrier: a marker only where the file exercises the requirement, a rebind
only to a test that fails when the requirement breaks.

### 1. Marked in place (cell already named the right file)

- [x] **bd-04** — `tests/test_open_item_gates.py` already drives
      `BranchDrift.test_repository_free_root_is_not_green` (a repository-free
      root exits 3, not 0). Marker added.
- [x] **evc-03** — `tests/test_open_item_gates.py`: the pass direction
      (`STUB(issue=…, why=…)` in `test_fully_annotated_marker_passes`) existed,
      the refusal did not. Wrote `test_stub_with_no_issue_names_the_missing_field`.
      Marker added.
- [x] **evc-06** — `tests/test_open_item_gates.py`
      (`test_empty_root_is_not_green`: exit 3). Marker added.
- [x] **oia-04** — `tests/test_open_item_gates.py`
      (`test_backlog_with_no_open_rows_is_not_green`: exit 3). Marker added.

### 2. Rebound to an existing, already-marked control

- [x] **mon-enroll-01** — `fleet-manager/tests/test_channel_*.py` do not test
      hub enrollment. Rebound to `tests/test_hub_registry.py` (one-time
      enrollment token, heartbeat issue/revoke) and
      `tests/test_hub_enroll_heartbeat.py` (enroll → heartbeat → revoke over
      HTTP). Marker added to both.
- [x] **fleet-app-09** — rebound from the fleet-manager contract tests to
      `tests/test_fleet_app_enroll.py`
      (`test_one_repo_error_does_not_stop_the_others_and_exits_nonzero`,
      already marked `# spec: fleet-app-09`).
- [x] **rule-fresh-01** — rebound from four unrelated suites to
      `tests/test_mon_session_rule_qualification.py`, whose named
      rule-fresh-01 control runs a fresh consumer (no overlay) and requires the
      no-families-enabled skip notice at exit 0.
- [x] **screen-inv-02** — rebound to `tests/test_scene_inventory.py`
      (`TestNoVacuousGreen`: empty scope is NOTHING SCANNED, `--fail-if-empty`
      exits 2; the file already carries the id in its marker line).
- [x] **rel-upload-01** — rebound from the fleet-manager plan tests to
      `tests/test_release_pipeline_qualification.py` (the real `deploy.sh`
      driven against scripted registries, already marked `rel-upload-01`).
- [x] **rule-marker-01** — rebound to
      `tests/test_rule_marker_qualification.py` (`//`, `#`, `--` per-language
      recognition in blocking mode) and `tests/test_spec_traceability.py`
      (both already marked).
- [x] **ci-sec-01** — rebound from the registry-hygiene/secret suites to
      `tests/test_template_security_qualification.py` and
      `tests/test_template_supply_chain.py` (SHA-pinned actions, digest-pinned
      images, the adjacent version, the HEALTHCHECK; both already marked).
- [x] **zig-engine-01** — rebound to `tests/test_scene_inventory.py`
      (`TestZigEngineDetection`: manifest field first, project markers second,
      unknown never guessed; already marked).

### 3. Rebound and marked (the right control was in an unnamed, unmarked file)

- [x] **srch-03** — `tests/test_open_item_gates.py`
      (`test_exists_mode_checks_presence_only`; the default `hash` mode is the
      divergence case). Cell trimmed of the unrelated extraction-phase test.
- [x] **srch-04** — `tests/test_open_item_gates.py`
      (`test_manifest_with_no_groups_is_not_green` existed; the one-path group
      refusal did not). Wrote `test_a_single_path_group_fails`. Cell rebound.
- [x] **sr-03** — the fleet-manager rows/state tests do not read the rotation
      ledger. Wrote `test_row_missing_a_required_field_fails_naming_the_line`
      in `tests/test_open_item_gates.py` (a row without `family` fails naming
      line 1 and the field). Cell rebound.
- [x] **game-reg-02** — `tests/test_game_regression.py` locks `file_glob`
      scoping (a `*.go` pattern does not fire on a `.md` quoting it),
      `guardrails-allow` keyed on id, and `.guardrailsignore`. Marker added;
      cell trimmed to it.
- [x] **game-reg-03** — same file
      (`test_zero_files_is_nothing_scanned_not_pass`: NOTHING SCANNED, exit 0
      default, 2 under `--fail-if-empty`). Marker added; cell trimmed.
- [x] **gate-root-01** — `tests/test_gate_common.py`
      (`project_root_for`: `.devgate` submodule vs standalone, never walks
      parents). Marker added; cell rebound.
- [x] **gate-allwindow-01** — `tests/test_regression_scope.py`
      (`TestAllWindowCliContract`: a post-tag violation on a clean tree fails
      pre-commit, every scan arm sees the same window). Marker added; cell
      rebound.
- [x] **gate-size-01** — `tests/test_regression_sizes.py` (the 550-line test
      file is evaluated against TEST_HARD, not SRC_HARD) and
      `tests/test_scanner_parsing_qualification.py` (every naming form; already
      marked). Marker added to the sizes suite; cell rebound.
- [x] **spec-fmt-04** — a control that has been downgraded to a no-op is
      invisible, so `tests/test_specs_negative_control.py` stages the real
      control against a scripted CLI: an ACCEPTING validator must fail the
      control, a rejecting one naming the designed defect must pass it, and an
      unknown-item probe is a MISCONFIGURED control. Cell rebound.
- [x] **spec-state-04** — `tests/test_spec_state_gate_controls.py` gains
      `test_spec_state_04_window_without_a_marked_file_fails` (the state edit
      lands over a window that touches no marked file → the gate names the
      requirement and the empty marker intersection) with its positive control
      (the marked window reconciles). Marker line extended; cell rebound.
- [x] **spec-state-08** — `tests/test_spec_state_backfill_control.py` drives
      the real sweep: a spec citing a fork-only commit is recorded UNPROVEN
      with the citation named, a resolvable marked window is ACCEPTED, and the
      sweep never writes the ledger. Cell rebound.
- [x] **trace-03** — the stitcher's
      `actions/stitcher-codereview/test/fixture-c-reverse-drift.test.ts`
      asserts `checkReverseDrift` produces a `drift-uncovered` finding at the
      declared severity; `tests/test_check_corruption.py` and
      `tests/test_coherence_local_wrapper.py` do not test reverse drift.
      Marker added; cell trimmed to the fixture.
- [x] **fw-ci-04** — `tests/test_fw_guards.py`
      (`TestExecBitCheck`: a shebang file at index mode 100644 fails and names
      `git update-index --chmod=+x`, the remediation clears it). Marker added;
      cell rebound.

### 4. The ceremony

- [x] Measure before: `UNCITED-BINDING: 25` at `f339bf6`.
- [x] Run the touched suites green (the targeted pytest files + the stitcher's
      reverse-drift fixture): 331 passed, 3 subtests passed; the stitcher
      fixture 4 passed.
- [x] `python3 scripts/regenerate_openspec.py --root .` (the proof ledger, the
      index, the acceptance seal, the checksums): re-pin 28, re-seal 28,
      proof/index/checksums gate OK.
- [x] `openspec validate --all --strict` (104/104); `python3
      scripts/spec_state_gate.py --repo .` -> OK; the completion audit after:
      UNCITED-BINDING 25 -> 0, TEST-MISSING 0, SCENARIO-UNBOUND 0,
      EVIDENCE-ONLY 21 (unchanged — the classification work, not this item).
- [x] Archive this package and update the routing record.

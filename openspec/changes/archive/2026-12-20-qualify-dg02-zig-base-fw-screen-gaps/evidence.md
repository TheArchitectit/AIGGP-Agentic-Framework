# Evidence — zig, baseline, CI-template, framework-CI, gate and screen qualification (2026-12-05)

Working head `d357c7c19eb2289b8293bc43af1a8a941609d4f1` plus this lane's
uncommitted qualification delta (file digests below). Python 3.14.10,
node v26.11.1, real `git` and `bash` on PATH. Runs at 2026-12-05T09:3x–11:2xZ.
This record qualifies current behavior for 21 sealed rows and **proposes no
ledger transition** — the lead performs the ceremony after independent
acceptance. No spec `Status:` line, `openspec/state-ledger.jsonl`,
`tests/expected-counts.json`, or other change package was touched.

A note on scope arithmetic: the dispatch named "14 rows" and "(18 rows)" but
its explicit row↔requirement list — and the sealed disposition — contain
**21 rows / 21 requirements** (U-015..017, 023..024, 059..061, 070..072,
161..164, 171..172, 179..182). The explicit list was treated as authoritative.
Two dispatch examples were also misattributed and were dealt with by each
row's own sealed `missing_conjuncts`: the "symlink creation requires a Windows
privilege" named gap belongs to **DG02-U-173 (`mon-tc-01`, another lane's
row)** and the "current templates and shared test file exist, but the invalid
citation does not connect them to this row" gap belongs to **DG02-U-023/024**,
not to `fleet-006-02`.

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
Classes: **PROVABLE-and-proven** = every behavioral conjunct the row names is
now bound to passing, cited controls; what remains is the acceptance conjunct
("No accepted requirement-specific evidence bundle and trusted expected digest
…") and the lifecycle-conjunct ("No candidate lifecycle transition is
proposed") — the lead's ceremony, exactly the pipeline DG02-U-157..160 closed
through. **PROVABLE-but-gap-remains** = behavior proven but a named residual
the ceremony does not create. **UNPROVEN (external)** = the named conjunct is
deployment/host evidence this run cannot produce. **UNPROVABLE, permanently** =
a sealed historical-provenance conjunct; no test creates history.

| Row | Req | First sealed conjunct (verbatim) | Class |
|---|---|---|---|
| DG02-U-015 | base-own-01 | "the aggregate focused test run is not an isolated row-specific behavior result" | **PROVABLE-and-proven** (isolated row-bound run landed) |
| DG02-U-016 | base-write-01 | "the aggregate focused test run is not an isolated row-specific behavior result" | **PROVABLE-and-proven** |
| DG02-U-017 | base-specs-01 | "the aggregate focused test run is not an isolated row-specific behavior result" | **PROVABLE-and-proven** |
| DG02-U-023 | ci-run-01 | "citation is not an ordered full commit range; cited implementation path does not resolve to a source marker" | **PROVABLE-but-gap-remains** — behavior proven (executed step bodies + genuine bootstrap executions); the citation conjuncts are **UNPROVABLE, permanently** |
| DG02-U-024 | ci-match-01 | "citation is not an ordered full commit range; cited implementation path does not resolve to a source marker" | **PROVABLE-but-gap-remains** — same shape |
| DG02-U-059 | fw-ci-01 | "The test job excludes fork pull requests. GitHub returned protected=false for main and an empty applicable rules list during review. A successful main push does not establish pre-merge enforcement on every PR." | **UNPROVEN (external)** — pre-merge enforcement is GitHub-side deployment evidence; local clauses cited |
| DG02-U-060 | fw-ci-02 | "The default tree scan was not warning-clean and the review found no per-warning waiver accounting for that result. The empty-range probe covers the regression gate only." | **UNPROVEN (contradicted in current behavior)** — measured at HEAD below; maintainer decision routed |
| DG02-U-061 | fw-ci-03 | "The reviewed main-push suite and local rejection show detection. Neither supplies a required pre-merge decision for the original citation." | **UNPROVEN (external)** — required-check decision is GitHub-side; detection cited |
| DG02-U-070 | gate-root-01 | "The recorded fixtures cover the named layouts and selected gates. They do not establish historical execution of every gate." | **UNPROVABLE, permanently** — historical execution evidence is absent; current layout behavior cited |
| DG02-U-071 | gate-vacuous-01 | "The empty-discovery fixture used an empty selected root. No run in this receipt demonstrates discovery losing an eligible, documented test file already present in that root." | **PROVABLE-and-proven** (the losing-file control landed; no fix forced) |
| DG02-U-072 | gate-allwindow-01 | "The prevention-rule and registry scans used different windows. The specified post-tag critical pattern was missed by the prevention-rule scan." | **PROVABLE-and-proven** (defect reproduced against the reviewed tree; fixed at `74731bf`; CLI control landed) |
| DG02-U-161 | fleet-006-01 | "No accepted requirement-specific evidence bundle and trusted expected digest was discovered" | **PROVABLE-and-proven** (22 nodes isolated; the acceptance conjunct is the ceremony's) |
| DG02-U-162 | fleet-006-02 | "No accepted requirement-specific evidence bundle and trusted expected digest was discovered" | **PROVABLE-and-proven** |
| DG02-U-163 | fleet-006-03 | "No accepted requirement-specific evidence bundle and trusted expected digest was discovered" | **PROVABLE-and-proven** |
| DG02-U-164 | fleet-006-04 | "No accepted requirement-specific evidence bundle and trusted expected digest was discovered" | **PROVABLE-and-proven** |
| DG02-U-171 | screen-inv-01 | "No accepted requirement-specific evidence bundle and trusted expected digest was discovered" | **PROVABLE-and-proven** |
| DG02-U-172 | screen-inv-02 | "No accepted requirement-specific evidence bundle and trusted expected digest was discovered" | **PROVABLE-and-proven** |
| DG02-U-179 | zig-engine-01 | "No named behavioral selector for this requirement was established in the reviewed source." | **PROVABLE-but-gap-remains** (4 selectors + red-first fix; the row's "The original Zig commit citation is unresolved." is **UNPROVABLE, permanently**) |
| DG02-U-180 | zig-ui-inv-01 | "No named behavioral selector for this requirement was established in the reviewed source." | **PROVABLE-but-gap-remains** (4 selectors; same historical residual) |
| DG02-U-181 | zig-scope-01 | "No independently accepted requirement-specific evidence bundle and trusted expected digest was found." | **PROVABLE-but-gap-remains** (6 nodes isolated; historical citation residual) |
| DG02-U-182 | zig-regress-01 | "No independently accepted requirement-specific evidence bundle and trusted expected digest was found." | **PROVABLE-but-gap-remains** (its own scenario now controlled; historical citation residual) |

Every row in 161–182 also carries verbatim **"No candidate lifecycle
transition is proposed"** / **"No lifecycle transition is proposed."**, and
every row carries the acceptance-bundle conjunct. Both are the lead's
ceremony. Nothing here claims them.

### Absent conjuncts preserved verbatim (constraint 1: no history invented)

Historical-provenance class (UNPROVEN permanently — no test creates history):

1. DG02-U-023/024: "citation is not an ordered full commit range; cited
   implementation path does not resolve to a source marker" and "current
   templates and shared test file exist, but the invalid citation does not
   connect them to this row". The citation field is the literal
   `templates/github/workflows/` — not a commit range (and not the shipped
   `templates/github-workflows/` path).
2. DG02-U-070: "The recorded fixtures cover the named layouts and selected
   gates. They do not establish historical execution of every gate."
3. DG02-U-179..182: "The original Zig commit citation is unresolved." The
   citation field is the literal `4b69262`, which the batch review recorded as
   "not a reachable ordered range".

External/deployment class (UNPROVEN — not establishable from this host):

4. DG02-U-059: "The test job excludes fork pull requests. GitHub returned
   protected=false for main and an empty applicable rules list during review.
   A successful main push does not establish pre-merge enforcement on every
   PR." The fork exclusion is a deliberate, documented job-level fork guard
   (`.github/workflows/ci.yml` header: GitHub evaluates it before any runner
   is assigned, `pull_request_target` is not used). Establishing pre-merge
   enforcement requires GitHub branch-protection state — a maintainer action,
   not a test.
5. DG02-U-061: "The reviewed main-push suite and local rejection show
   detection. Neither supplies a required pre-merge decision for the original
   citation."

Current-behavior contradiction (UNPROVEN — measured, maintainer decision):

6. DG02-U-060: "The default tree scan was not warning-clean and the review
   found no per-warning waiver accounting for that result. The empty-range
   probe covers the regression gate only." Measured at this working head:
   `node scripts/guardrails-scan.mjs` exits 0 with **72 non-blocking
   warnings** and no per-warning waiver accounting anywhere in the tree — the
   `fw-ci-02` clause "the framework's tree SHALL be warning-clean under its
   own default rule set" is therefore **contradicted in current behavior**,
   not merely unproven. Fixing it is a maintainer choice (remediate the 72
   advisory hits or land a tracked per-warning waiver mechanism) and is routed
   to the lead. The "empty-range probe" half is addressed below by citing the
   per-gate zero-input controls that exist at HEAD.

## Red-first — defects reproduced before any change

### zig-engine-01 — unrecognized engines were passed through raw (1 failed, 23 passed)

The four new selectors against the unmodified gates:

```text
python3 -m pytest tests/test_scene_inventory.py -p no:cacheprovider -q
[17 passed] F [6 passed]                                                    [100%]
FAILED tests/test_scene_inventory.py::TestZigEngineDetection::test_an_unrecognized_engine_is_unknown_not_a_guess_in_both_gates
E   AssertionError: 'Flax Engine 9' != 'unknown'
1 failed, 23 passed in 0.26s
```

Both `scene_inventory.detect_engine` and `game_regression.detect_engine`
returned the manifest's raw `engine` string. zig-engine-01 says an
unrecognized engine SHALL be treated as `unknown` rather than guessed, "so
both game gates agree on which pattern set applies" — a name neither gate has
a pattern set for is neither `unknown` nor agreement. Fix: both copies now
normalize unrecognized names to `unknown` (`KNOWN_ENGINES` in
`scripts/scene_inventory.py`, `ENGINE_PATTERNS` keys in
`scripts/game_regression.py`, parity comment in both). Registry
`FAIL-27e0a712`, `fix_commit: "pending"` (lead stamps).

### gate-allwindow-01 — the reviewed tree's two windows (reproduced at 666cbed7)

The sealed review recorded "The prevention-rule and registry scans used
different windows. The specified post-tag critical pattern was missed by the
prevention-rule scan." Reproduced against the reviewed tree (probe: fixture
repo, tag `v0.1.0`, then a clean-tree commit adding `password = "hunter2"`, <!-- guardrails-allow PREVENT-003: quoted probe value in the recorded reproduction; not a credential -->
the shipped PREVENT-003 critical rule loaded):

```text
# at the reviewed tree 666cbed7caa59d315fb1ecde780a7661eb4828ac
changed (reviewed-head get_changed_files): []
PATTERN ARM (666cbed7) -> []            # the post-tag critical pattern: MISSED
REGISTRY ARM added lines (666cbed7) -> [('src/app.py', 1, 'password = "hunter2"')] <!-- guardrails-allow PREVENT-003: quoted probe value in the recorded reproduction; not a credential -->
```

`get_changed_files` had no `--all` channel at that head, so on a clean tree the
per-file pattern arm evaluated NOTHING while the registry arm scanned the tag
window — one run, two windows. At the working head the same probe reports
`PREVENT-003 (critical)` in the pattern arm and the added line in the registry
arm: the window unification landed in `74731bf` (registry `FAIL-f0185b62`,
already recorded by that lane). The two CLI selectors in
`TestAllWindowCliContract` lock the requirement's own scenario end to end.

## New behavioral controls — exact nodes

All extend existing test files (no new suite ⇒ no `tests/expected-counts.json`
row is needed; suite inventory unchanged).

| Requirement | File | Node IDs |
|---|---|---|
| zig-engine-01 (U-179) | `tests/test_scene_inventory.py` | `TestZigEngineDetection::test_a_zig_project_without_a_manifest_is_zig_opengl_in_both_gates`, `::test_the_manifest_engine_field_wins_over_project_markers`, `::test_an_unrecognized_engine_is_unknown_not_a_guess_in_both_gates`, `::test_the_zig_pattern_set_is_what_a_build_zig_project_gets` |
| zig-ui-inv-01 (U-180) | `tests/test_scene_inventory.py` | `TestZigUiInventory::test_discovery_is_confined_to_src_ui_and_honors_non_screen_files`, `::test_label_buttons_bind_their_adjacent_handlers`, `::test_a_handler_with_no_connecting_button_fails_naming_screen_and_handler`, `::test_internal_functions_alone_never_fail_the_gate` |
| zig-regress-01 (U-182) | `tests/test_game_regression.py` | `test_every_named_zig_pattern_class_fires_on_its_own_shape`, `test_a_staged_zig_change_matching_a_zig_pattern_exits_nonzero_and_cites_the_match` |
| gate-vacuous-01 (U-071) | `tests/test_run_tests_runner.mjs` | `run-tests fails closed naming the searched root when discovery loses an eligible documented test file present in the root`, `the same documented test file placed at a searched path directly is discovered and run` |
| gate-allwindow-01 (U-072) | `tests/test_regression_scope.py` | `TestAllWindowCliContract::test_a_post_tag_critical_pattern_on_a_clean_tree_fails_pre_commit`, `::test_every_scan_arm_evaluates_the_same_window` |
| ci-match-01 (U-024) | `tests/test_template_supply_chain.py` | `TestCiMatchForbiddenFilesBehavior::test_environment_yml_is_not_env_and_does_not_fire`, `::test_a_tracked_env_file_fails_the_job`, `::test_the_documented_exception_files_are_allowed`, `::test_the_real_name_in_a_nested_directory_still_fires` |
| ci-run-01 (U-023) | `tests/test_template_supply_chain.py` | `TestCiRunGateSuiteBehavior::test_every_named_gate_reports_in_the_summary_and_a_failure_fails_the_job`, `::test_the_scan_job_fetches_full_history_and_installs_the_parser_before_the_gates` |

Every control calls the real surface: the real `scene_inventory` /
`game_regression` functions and CLI (`--root` / `DEVGATE_PROJECT_ROOT`
explicit, `LD_LIBRARY_PATH` preserved for restricted interpreters), the real
`scripts/run-tests.mjs` (staged copy, as the sibling fixtures stage it), the
real `scripts/regression_check.py` CLI over a real fixture git repo, and the
SHIPPED template step bodies extracted verbatim from
`templates/github-workflows/{guardrails-compliance,drift-scan}.yml`.

## Per-row dispositions — what each conjunct needed and what happened

### DG02-U-015/016/017 — base-own-01 / base-write-01 / base-specs-01

Conjuncts: (a) "the aggregate focused test run is not an isolated row-specific
behavior result" → isolated row-bound runs, landed; (b) "no row-specific
canonical evidence bundle and accepted expected digest discovered…" → the
lead's ceremony. Node sets were READ before citation: the hygiene fixtures
assert the foreign entry fails naming the entry AND `base-own-01`; the
log-failure fixtures assert the default append lands the project overlay and
the output names the path (`registry: <overlay>`) and `--upstream` lands the
baseline; the traceability node runs the real gate over the real bundled specs
and asserts no `(0/0)` capability and no external game-framework pointer.
Isolated runs: **8 passed** (U-015), **6 passed** (U-016), **4 passed**
(U-017). The U-017 selection's `test_bundled_specs_have_traceable_ids_and_no_external_game_framework_pointer`
also enforces "every active change package carries proposal.md + tasks.md" —
see "Boundaries" for its one red cause.

### DG02-U-023/024 — ci-run-01 / ci-match-01

Conjuncts: (a)+(b) the two citation conjuncts → preserved verbatim above
(UNPROVABLE permanently); (c) "aggregate test result is not isolated
row-specific behavior proof" → isolated row-bound runs + the new executed
controls; (d) the bundle conjunct → the ceremony. The shared test file's
earlier nodes are presence checks (weak evidence, retained but not relied on):
the row's clauses now rest on the executed step bodies (ci-match-01's two
scenarios + exception files + nested-name; ci-run-01's summary/exit contract),
the genuine `tests/test_github_workflow_bootstrap.py` executions (pinned
tooling provisioning, required-file/root preflight, fail-before-gate on
malformed pin / incomplete checkout / missing required file — all run the real
bootstrap shell against real fixture git repos), and the parsed-YAML
structural control. Isolated runs: **13 passed** (U-023), **4 passed, 3
subtests passed** (U-024). Named residual: `ci-run-01`'s scenario wording says
"PASS, FAIL, or SKIPPED" while the shipped summary names the third state
`NOT_RUN`; the control asserts every named gate reports one of
PASS/FAIL/NOT_RUN and none can silently vanish. The wording difference is
routed to the lead (template/spec wording decision), not silently "fixed".

### DG02-U-059/060/061 — fw-ci-01/02/03

Local clauses are cited at node level: `TestCiTemplateAndFrameworkContracts::test_framework_ci_runs_suite_and_gates`
(ci.yml carries pytest, run-tests.mjs, guardrails-scan.mjs, semantic-scan.mjs,
failure_registry_check.py, regression_check.py, `--fail-if-empty`),
`tests/test_check_manifest_join.py::ManifestJoin::{test_filename_source_join,test_wired_but_undeclared_fails}`
and `PositiveSuiteFloors::test_suite_floor_above_collected_count_fails` (the
floor-inventory divergence contract of fw-ci-01's third scenario),
`TestCiRunGateSuiteBehavior::*` (the suite arms really run and report), and
`TestActionPinning::test_every_uses_is_sha_pinned` (fw-ci-03's detection).
The zero-input ("vacuous gate run") half of fw-ci-02 is pinned per gate at
HEAD: `test_gate_common.py::{test_pre_commit_fails_loud_on_empty_scope,test_fail_if_empty_still_fails_loud_on_empty_scope}`,
`test_regression_check.py::test_rules_registry_empty_is_fatal_not_vacuous_green`,
`test_run_tests_runner.mjs` (`isEmptyRun` + the `1..0` fail-closed selector),
`test_scene_inventory.py::TestNoVacuousGreen::*` and
`test_game_regression.py::test_zero_files_is_nothing_scanned_not_pass` — the
sealed observation "The empty-range probe covers the regression gate only" is
therefore superseded by named per-gate selectors (cited). The three rows'
named conjuncts (pre-merge enforcement, fork-PR exclusion, warning-clean +
waiver accounting) are preserved verbatim above; the warning-clean clause is
measured and contradicted at HEAD (72 advisory warnings). Isolated runs:
**6 passed** (U-059), **4 passed** (U-060), **1 passed** (U-061).

### DG02-U-070 — gate-root-01

The named conjunct is historical ("They do not establish historical execution
of every gate") — preserved verbatim; UNPROVEN permanently. The current
layout-contract behavior is cited in isolation: `test_gate_common.py::{test_project_root_layout_submodule,test_project_root_layout_standalone,test_project_root_never_walks_parents}`
+ `test_python_root_anchor.py::{test_standalone_under_marker_parent,test_submodule_layout_resolves_to_consumer,test_root_is_independent_of_cwd,test_no_ancestor_walkup_survives}`
— **7 passed**.

### DG02-U-071 — gate-vacuous-01

The named gap is the missing losing-file demonstration — landed as the two
`test_run_tests_runner.mjs` selectors described above (**2 passed** in the JS
selection run; 7 passed in the Python-side vacuous selection). Honest note on
the loss mechanism: with the current walker the demonstrated loss is the scope
contract's documented prune (`vendor/` in `.guardrails/scope.json`); the
historical loss (root-anchor escape) is pinned separately in
`tests/test_scanner_root_anchor.mjs`. Observation routed (not fixed): the
zero-discovery message still says "(checked dist/, test/, tests/, src/)" while
the walk covers the whole project root minus skip dirs — the searched ROOT is
named correctly, the parenthetical is stale.

### DG02-U-072 — gate-allwindow-01

The named gap is reproduced against the reviewed tree and green at HEAD (fix
`74731bf`, registry `FAIL-f0185b62` — recorded by that lane, not re-logged).
The CLI control now locks the scenario and the one-window contract:
**6 passed** isolated (2 new + 4 window nodes).

### DG02-U-161..164 — fleet-006-01..04

Conjuncts: the acceptance-bundle conjunct and "No candidate lifecycle
transition is proposed" — the lead's ceremony. The batch-named node sets were
verified node-by-node against the requirement clauses and extended where the
batch selection left a clause unbound (noted per row above). Isolated runs at
this SHA: U-161 **22 passed, 28 subtests**, U-162 **3 passed**, U-163 **11
passed, 6 subtests**, U-164 **7 passed, 32 subtests**. Full suites:
`fleet-manager/tests` **504 passed, 622 subtests**.

### DG02-U-171/172 — screen-inv-01/02

Conjuncts: bundle + lifecycle ceremony. Named selections run isolated (U-171
**9 passed**, U-172 **3 passed**), including
`TestTscnParsing::test_scenes_outside_src_are_discovered` — batch-016 recorded
this selector as a Windows platform exclusion (and a recorded failure there);
it **runs and passes on this Linux host**. The Windows-side result stands as
recorded; this receipt adds the platform-named passing run.

### DG02-U-179/180 — zig-engine-01 / zig-ui-inv-01

Conjuncts: "No named behavioral selector for this requirement was established
in the reviewed source" → **the real behavioral hole this lane wrote controls
for** (8 selectors, one red-first fix); "The original Zig commit citation is
unresolved." → preserved verbatim (UNPROVABLE permanently); bundle + lifecycle
→ ceremony. Isolated runs: U-179 **4 passed**, U-180 **4 passed**.

### DG02-U-181/182 — zig-scope-01 / zig-regress-01

U-181's named selections genuinely cover the scope clauses (manifest read,
malformed-scope fail-closed, whole-component matching, defaults union,
vendored exclusion) — isolated **6 passed**. U-182's batch selection
exercised scan machinery but not the requirement's own scenario ("WHEN a
staged `.zig` change matches a `ZIG_COMPILE` pattern THEN the scanner exits
nonzero and cites the match") — the two new selectors bind it (isolated
**6 passed** including the new pair). Both rows' "The original Zig commit
citation is unresolved." conjuncts preserved verbatim; bundle + lifecycle →
ceremony.

## Files written or modified (SHA-256 at the recorded delta)

| File | Change | SHA-256 |
|---|---|---|
| `scripts/scene_inventory.py` | red-first fix: unrecognized engine → `unknown` (+ `KNOWN_ENGINES`) | `0d108dde12791b63cb3e3efbd451e0960dd3891a432a19f079536026c5ccb0fc` |
| `scripts/game_regression.py` | red-first fix: same normalization, parity | `702965fc502b1c12892abdd2d87698763060541ec6f5a766ff5f62c54ede43d3` |
| `tests/test_scene_inventory.py` | + `TestZigEngineDetection`, `TestZigUiInventory`, module marker | `0417e636b08801ff429e7257470ead7399f9dadd655ee66e9b4af820817b0c74` |
| `tests/test_game_regression.py` | + zig-regress-01 CLI + pattern-table selectors | `6e42c9d09a2e0457d2874b4bd25acfd73461777bab6a6a7c7fd3c5d1d9a4606b` |
| `tests/test_run_tests_runner.mjs` | + gate-vacuous-01 losing-file selectors | `77f928df997375db551fb07562312a4275f633de032bc7aded8aeaa4f36cc9cf` |
| `tests/test_regression_scope.py` | + `TestAllWindowCliContract` | `360999393b857fb85340fb7e6c2980fada434c9a621601ddc6fd96e69adc3ee2` |
| `tests/test_template_supply_chain.py` | + `TestCiMatchForbiddenFilesBehavior`, `TestCiRunGateSuiteBehavior` | `5f6a3b318d872bed800e3fa6a4a2cf29151e361fa15d5cdc51ffc8fa31fcdfea` |
| `.guardrails/failure-registry.jsonl` | appended `FAIL-27e0a712` (`fix_commit: "pending"`) | `e9f74239b5cb19a3861811656da50fa082773c47a2514d8318cf4db99d2a090d` |
| `openspec/changes/qualify-dg02-zig-base-fw-screen-gaps/` | this package (proposal, tasks, sprint-plan, evidence, evidence-nodes) | — |

File sizes: every touched test file stays under the 600-line test hard limit
(`test_scene_inventory.py` 446, `test_game_regression.py` 411,
`test_run_tests_runner.mjs` 478, `test_regression_scope.py` 417,
`test_template_supply_chain.py` 361). The two touched source files
(`scene_inventory.py` 448, `game_regression.py` 460) were already over the
300-line soft limit before this delta (pre-existing, warning-class) and stay
under the 500 hard limit.

## Verification receipts

```text
# cited-node selection run (evidence-nodes.txt, 129 node IDs)
PYTHONPATH=.:fleet-manager xargs -d '\n' python3 -m pytest -q -p no:cacheprovider \
  < openspec/changes/qualify-dg02-zig-base-fw-screen-gaps/evidence-nodes.txt
129 passed, 69 subtests passed in 4.22s

# per-row isolated runs: every row group green (see per-row sections above)

# JS selection for the run-tests selectors
node --test-name-pattern="discovery loses an eligible documented test file|placed at a searched path directly" \
  tests/test_run_tests_runner.mjs
2 tests, 2 pass

# full suites at the working head (shared tree — see Boundaries)
PYTHONPATH=.:tests python3 -m pytest tests -p no:cacheprovider -q
1 failed, 2553 passed, 5 skipped, 249 subtests passed in 256.41s
#   the one failure is the pre-existing registry-hygiene finding below,
#   committed at HEAD in docs/runner-monitor-monitor-hub.md (d357c7c), owned
#   outside this package — this delta touches no docs.
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
504 passed, 622 subtests passed
```

Mutation sensitivity of the new controls (each kills the defect class it
pins): the ci-match control reddens under the historical `grep -E ".env"`
step (the `config/environment.yml` fixture fires); the allwindow control
reddens against `666cbed7`'s collectors (empty pattern arm); the zig-engine
control reds on raw engine passthrough (reproduced above); the vacuous
control reds if the fail-closed branch is removed (exit 0 on zero discovery);
the gate-suite control reds if any named gate drops out of the summary loop.

## Gates (at the working head)

```text
node scripts/guardrails-scan.mjs        exit 0 — pattern scan clean;
                                        72 non-blocking warnings (fw-ci-02 conjunct, measured)
node scripts/semantic-scan.mjs          initially exit 1: "cannot load the typescript
                                        compiler API … evaluated NOTHING" (typescript
                                        absent in this environment)
npm install --no-save typescript@5      parser provisioned
node scripts/semantic-scan.mjs          exit 0 — semantic scan clean (SEMANTIC-001, SEMANTIC-005)
bash scripts/silent-success-scan.sh     exit 0 — 4 enabled families, 0 findings
node scripts/schema-health-check.mjs    SKIPPED (no database configured) — not a pass
python3 scripts/regression_check.py --all --no-audit
                                        exit 0 — 0 over hard limit, 8 pre-existing oversize
                                        (warning), 70 over soft (warning), 0 scope gaps
```

Gate honesty: the semantic gate was tooling-blocked on first attempt and is
reported with its real history (fails closed when it can evaluate nothing),
never as a green that did not happen. The run above is a shared working tree
(the concurrent lane's in-flight files are inside every scan).

## Boundaries made explicit (NOT_RUN, ownership, observations)

- **NOT_RUN / external:** GitHub branch-protection state and required-check
  decisions (U-059/061) — no GitHub-side authority from this host; the
  review's `protected=false` measurement stands. A hosted CI-log capture is
  deployment evidence and was not attempted.
- **Platform note:** `tests/test_scene_inventory.py::TestTscnParsing::test_scenes_outside_src_are_discovered`
  — batch-016's Windows run excluded/failed it (symlink privileges); it runs
  and passes on this Linux host. The dispatch's "Windows privilege" named gap
  belongs to DG02-U-173 (`mon-tc-01`), outside this package.
- **Transient reds in shared-tree runs, owned elsewhere / remediated:**
  `tests/test_spec_traceability.py::test_bundled_specs_have_traceable_ids_and_no_external_game_framework_pointer`
  went red mid-run while the concurrent lane's
  `qualify-dg02-coh-policy-assert-identity-gaps` package lacked its
  `proposal.md`/`tasks.md` (the assertion named exactly that directory); that
  lane landed them and the cited selection is fully green. Separately, this
  lane's `npm install --no-save typescript@5` (needed to run the semantic
  gate) pruned the ad-hoc `tsx` binary and reds
  `tests/test_pi_extension_adapter.py::test_pi_extension_carrier_accepts_and_refuses`
  ("pinned tsx is missing"); discovered, disclosed and remediated with
  `npm install --no-save typescript@5 tsx@4.23.15` (both green again).
- **Pre-existing failure, owned elsewhere:**
  `tests/test_registry_hygiene_qualification.py::test_the_complete_committed_tree_carries_only_the_named_historical_host_data`
  — `docs/runner-monitor-monitor-hub.md` carries `10.0.2.100`, committed at
  HEAD by `d357c7c` (verified with `git grep HEAD`); this delta touches no
  docs. Monitor/hub domain — routed to the lead.
- **Shared-tree noise:** the full-suite totals include the concurrent lane's
  in-flight writes (their untracked `tests/test_coh_*`/`tests/test_*_qualification.py`
  files and `hub/coherence/*` edits). Standalone re-runs of the failing files
  attribute every failure to the two bullets above or to transient mid-write
  reads (e.g. `tests/test_spec_platform_qualification.py` is green standalone).
- **Observations routed, not silently changed:** the run-tests zero-discovery
  message's stale "(checked dist/, test/, tests/, src/)" parenthetical; the
  `ci-run-01` "SKIPPED" wording vs the template's `NOT_RUN` summary state.
- **CHECKSUMS.sha256:** the working-tree manifest (regenerated by the
  concurrent lane) hash-matches this lane's two script edits (verified). The
  lead re-runs `python3 scripts/gen-checksums.py generate` at the commit head.

## Failure-registry entry (lead action: stamp fix commit)

`FAIL-27e0a712` (runtime/medium) — `detect_engine` returned the raw
game-manifest engine name in both game gates; unrecognized engines were not
treated as `unknown` (zig-engine-01). `fix_commit: "pending"`;
`regression_pattern` = `return json\.loads\(manifest_path\.read_text\(\)\)\.get\("engine"`
scoped to `scripts/*.py` so the one-line passthrough cannot return.

## Routed to the lead (outside this package's write scope)

1. The acceptance/ledger ceremony for all 21 rows (sealed requirement-specific
   bundle + expected digest + independent acceptance + ledger row + spec state
   edit) — nothing here claims any of it, and no lifecycle transition is
   proposed.
2. Maintainer decision on `fw-ci-02`'s warning-clean clause (72 advisory
   warnings at HEAD, no per-warning waiver accounting) and on the
   `fw-ci-01`/`fw-ci-03` pre-merge/fork-PR conjuncts (branch protection +
   policy).
3. The two wording observations above and the pre-existing registry-hygiene
   failure.
4. `python3 scripts/gen-checksums.py generate` at the commit head (this lane's
   two script files are already reflected in the working-tree manifest).

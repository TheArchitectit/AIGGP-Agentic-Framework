# Tasks

Behavioral work is complete; see [evidence.md](evidence.md) for exact
commands, node IDs, red-first outputs, digests, gate results and per-row
conjuncts, and [evidence-nodes.txt](evidence-nodes.txt) for the cited-node
selection run (129 node IDs). No ledger rows, no spec `Status:` edits, no
`tests/expected-counts.json` edits, no commits.

## 1. Row-bound receipts for the isolated-run gap class

- [x] 1.1 `base-own-01` / `base-write-01` / `base-specs-01` (DG02-U-015..017).
  The sealed gap was "the aggregate focused test run is not an isolated
  row-specific behavior result". Each requirement's own nodes were read,
  verified to assert the requirement's clauses (hygiene gate names the foreign
  entry and cites `base-own-01`; default append lands the project overlay and
  NAMES it; `--upstream` lands the baseline; spec traceability over the real
  bundled specs shows no 0/0 capability and no external game-framework
  pointer), then run in isolation. Nodes: 8 + 6 + 4.
- [x] 1.2 `fleet-006-01..04` (DG02-U-161..164). Sealed gaps are the acceptance
  bundle + "No candidate lifecycle transition is proposed" (the lead's
  ceremony). The named behavioral selections were verified node-by-node and
  extended to cover the clauses the batch selection missed (`fleet-006-02`'s
  "names exactly one audience" envelope node; `fleet-006-01`'s signer/verifier
  provider-refusal nodes and `TestTheModule`'s no-command/no-wall-clock nodes;
  `fleet-006-03`'s purity node). Isolated runs: 22 + 3 + 11 + 7 passed.
- [x] 1.3 `screen-inv-01..02` (DG02-U-171..172). Sealed gaps are the acceptance
  bundle + lifecycle ceremony. Named selections run isolated (9 + 3 passed),
  including `TestTscnParsing::test_scenes_outside_src_are_discovered` — the
  selector batch-016 recorded as a Windows platform exclusion; it **runs and
  passes on this Linux host** (recorded with the platform note).
- [x] 1.4 `zig-scope-01` (DG02-U-181). The five batch-named selections plus the
  built-in-defaults node run isolated (6 passed). The row's remaining named
  conjunct is the historical citation — preserved below.
- [x] 1.5 `gate-root-01` (DG02-U-070). The layout-contract nodes
  (`test_gate_common.py` root nodes + `test_python_root_anchor.py`) run
  isolated (7 passed). The row's named conjunct — "They do not establish
  historical execution of every gate" — is historical evidence and is
  preserved UNPROVEN verbatim.

## 2. New behavioral controls (the referenced tests did not cover the clause)

- [x] 2.1 `zig-engine-01` (DG02-U-179): the sealed review found "No named
  behavioral selector for this requirement was established in the reviewed
  source". Four selectors land in `tests/test_scene_inventory.py`
  (`TestZigEngineDetection`): build.zig-without-manifest detection in BOTH
  gates with the Zig scanner actually dispatched; manifest-wins-over-markers;
  unrecognized engine is `unknown` in both gates; the Zig pattern set fires.
  **Red-first fix landed** (`FAIL-27e0a712`): both `detect_engine` copies passed
  the raw manifest engine name through (`'Flax Engine 9' != 'unknown'`, 1
  failed / 23 passed before the fix); unrecognized names now normalize to
  `unknown` in `scripts/scene_inventory.py` and `scripts/game_regression.py`
  (parity preserved).
- [x] 2.2 `zig-ui-inv-01` (DG02-U-180): same sealed gap. Four selectors land
  (`TestZigUiInventory`): discovery confined to `src/ui/` with the
  `scan.non_screen_files` exemption; `.label`/`.handler` pairing with internal
  functions never orphaned; the orphan scenario through the REAL CLI
  (`--root`, explicit) failing with exit 1 naming screen and handler; internals
  alone never fail the gate.
- [x] 2.3 `zig-regress-01` (DG02-U-182): the batch-named selections exercised
  scan machinery but none asserted the requirement's own scenario. Two
  selectors land in `tests/test_game_regression.py`: every named Zig class
  (`ZIG_COMPILE`, `ZIG_MEMORY`, `OPENGL_CTX`, `SHADER_FAIL`, `INPUT_CAPTURE`)
  fires on its own shape through the SHIPPED `ZIG_PATTERNS` table, and the real
  CLI (`--staged --pre-commit`, `DEVGATE_PROJECT_ROOT` fixture root,
  `LD_LIBRARY_PATH` preserved) exits 1 citing the pattern and the file.
- [x] 2.4 `gate-vacuous-01` (DG02-U-071): the sealed gap named the missing
  demonstration exactly — "No run in this receipt demonstrates discovery losing
  an eligible, documented test file already present in that root." Two
  selectors land in `tests/test_run_tests_runner.mjs` against the REAL
  runner: a documented-pattern file present in the root but lost to the
  scope-contract prune makes discovery report zero and the gate fails closed
  naming the searched root; the same file at a searched path is discovered and
  run. No fix was forced — the fail-closed behavior existed; it was
  undemonstrated.
- [x] 2.5 `gate-allwindow-01` (DG02-U-072): the sealed gap — "The
  prevention-rule and registry scans used different windows. The specified
  post-tag critical pattern was missed by the prevention-rule scan" — is
  reproduced against the reviewed tree `666cbed7` (the pattern arm's changed
  scope is empty on a clean tree under `--all` while the registry arm scans the
  tag window) and green at HEAD: the window unification already landed in
  `74731bf` (registry `FAIL-f0185b62`). Two CLI-level selectors land in
  `tests/test_regression_scope.py` (`TestAllWindowCliContract`): a post-tag
  critical pattern (PREVENT-003) on a clean tree fails `--all --pre-commit`
  with exit 1, and every scan arm evaluates the same window (the pre-tag
  violation stays outside it for both arms).
- [x] 2.6 `ci-match-01` (DG02-U-024): the shared test file's node was a
  substring check. Four selectors land in `tests/test_template_supply_chain.py`
  (`TestCiMatchForbiddenFilesBehavior`) executing the SHIPPED
  `guardrails-compliance.yml` step body in fixture git repos:
  `config/environment.yml` does not fire (the historical ERE defect), a tracked
  `.env` fails the job, the documented exception files are allowed, and the
  real name fires from a nested directory.
- [x] 2.7 `ci-run-01` (DG02-U-023): two executed selectors land
  (`TestCiRunGateSuiteBehavior`): the SHIPPED `drift-scan.yml` gate-suite step
  body with stub gates — every named gate reports a state in the summary and a
  failing gate fails the job — plus a parsed-YAML structural control (full
  history fetched; the typescript@5 install precedes the gates). The bootstrap
  provisioning/fail-before-gate clauses rest on the genuine
  `tests/test_github_workflow_bootstrap.py` executions (cited).
- [x] 2.8 `fw-ci-01..03` (DG02-U-059..061): local clauses cited at node level;
  the sealed conjuncts are external/pre-merge and one is contradicted by the
  current tree — all three preserved with their absent conjuncts named
  verbatim (see evidence.md "Per-row dispositions").

## 3. Verification receipts

- [x] 3.1 `evidence-nodes.txt` selection run: 129 cited node IDs, **129 passed**
  at the recorded SHA. (Mid-run history: the concurrent lane's
  `qualify-dg02-coh-policy-assert-identity-gaps` package briefly made
  `test_bundled_specs_have_traceable_ids_and_no_external_game_framework_pointer`
  red while it lacked its own `proposal.md`/`tasks.md`; it landed them and the
  selection is fully green.)
- [x] 3.2 JS selection run for the run-tests selectors: `node
  --test-name-pattern=… tests/test_run_tests_runner.mjs` — 2 tests, 2 pass.
- [x] 3.3 Full suites and the shipped gates at the working head — see
  evidence.md "Verification receipts" and "Gates" for the exact results and
  the failures owned elsewhere.

## Routed to the lead (outside this package's write scope)

- The acceptance/ledger ceremony for every row (sealed bundle + expected
  digest + ledger row + spec state edit) — nothing here claims it.
- `tests/expected-counts.json`: **no new rows needed** — all controls extend
  existing test files, so the suite inventory is unchanged (floors are
  minimums).
- `CHECKSUMS.sha256`: regenerated content in the working tree already matches
  this lane's two script edits (hash-verified); re-run
  `python3 scripts/gen-checksums.py generate` at the commit head before
  committing.
- Maintainer decision: `framework-ci` `fw-ci-02`'s "warning-clean" clause is
  contradicted at HEAD (72 advisory warnings, no per-warning waiver
  accounting), and `fw-ci-01`/`fw-ci-03`'s pre-merge clauses require GitHub
  branch protection (review recorded `protected=false`) and a fork-PR policy
  decision.
- Pre-existing failures owned elsewhere (see evidence.md).

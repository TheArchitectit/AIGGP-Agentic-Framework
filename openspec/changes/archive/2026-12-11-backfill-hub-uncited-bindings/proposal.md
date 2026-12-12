# The hub's 25 uncited bindings, reviewed

## Why

The 2026-12-12 completion audit measured the hub at **0 TEST-MISSING /
0 SCENARIO-UNBOUND / 21 EVIDENCE-ONLY**, but **25 UNCITED-BINDING**: cells whose
Verification column named a file that collects tests yet never mentions the
requirement id. UNCITED-BINDING is a review signal, not red — which is exactly
why it must be reviewed rather than ignored.

The cause was not missing work. It was the 2026-12-10 binder's weak top-4
selection: a cell could name four files that merely collected tests while the
real control lived elsewhere (or the file that held it carried no marker). Four
shapes appeared (the last is a shape of the first three, not a fourth set):

- **rebound** (8 cells) — the correct carrier already named the requirement
  (a marker, or the id in its own report prose); the cell simply named the
  wrong files. `mon-enroll-01` named `fleet-manager/tests/test_channel_v1.py`
  while `tests/test_hub_enroll_heartbeat.py` drives the real enroll → heartbeat
  → revoke cycle; `fleet-app-09` named fleet-manager contract tests while
  `tests/test_fleet_app_enroll.py` asserts the one-repository-failure case.
  (The eight: `mon-enroll-01`, `fleet-app-09`, `rule-fresh-01`,
  `screen-inv-02`, `rel-upload-01`, `rule-marker-01`, `ci-sec-01`,
  `zig-engine-01`.)
- **marked in place** (4 cells) — the cell already named the right file; the
  file exercised the requirement but carried no `spec:` marker, so the binding
  was not machine-followable (`bd-04`, `evc-03`, `evc-06`, `oia-04` →
  `tests/test_open_item_gates.py`).
- **rebound and marked** (13 cells) — the right control lived in a file the
  cell did not name, and that file carried no marker: `srch-03`/`srch-04`
  (`tests/test_open_item_gates.py`), `sr-03` (same file), `game-reg-02`/`-03`
  (`tests/test_game_regression.py`), `fw-ci-04` (`tests/test_fw_guards.py`),
  `trace-03` (the stitcher's `fixture-c-reverse-drift.test.ts`),
  `gate-root-01` (`tests/test_gate_common.py`), `gate-allwindow-01`
  (`tests/test_regression_scope.py`), `gate-size-01`
  (`tests/test_regression_sizes.py`, already marked), `spec-fmt-04`,
  `spec-state-04`, `spec-state-08` (their new controls).
- **written** (6 of the cells above) — the failing direction of the scenario
  was never exercised, so the EXERCISED claim stood on the pass direction
  alone: `evc-03` (STUB with no issue), `sr-03` (a row missing `family`),
  `srch-04` (a one-path group), `spec-state-04` (a landing window that
  touches no marked file), `spec-state-08` (a cited commit that does not
  resolve here), `spec-fmt-04` (a validator that ACCEPTS malformed input).

**No cell was demoted**, and no gate or detector was touched to move a number:
in every one of the 25 something in the tree genuinely covers the requirement,
or the code to cover it was written in this change. The measured before-state
was `UNCITED-BINDING: 25` at `f339bf6`; the after-state is measured, not
asserted, by re-running `scripts/implementation_audit.py`.

## What Changes

- **Six behavioral controls written** where only the pass direction existed:
  `tests/test_open_item_gates.py` (STUB-without-issue, a ledger row missing a
  required field, a one-path surface group), `tests/test_spec_state_gate_controls.py`
  (the no-marker landing window, with its positive control),
  `tests/test_spec_state_backfill_control.py` (a fork-cited commit is recorded
  UNPROVEN; the resolvable window is ACCEPTED; the sweep never writes the
  ledger), `tests/test_specs_negative_control.py` (the specs negative control
  FAILS an accepting validator, passes a rejecting one, and refuses an
  unknown-item probe).
- **Twelve carrier files carry the requirement-id marker** now (never
  bulk-added: each marker was placed by reading the file's test names; two of
  the twelve are the new controls).
- **Twenty-one closure cells rebound or trimmed** to the controls that really
  exercise the requirement; four more already named the right file and only
  needed the marker. No state changed (all 25 remain EXERCISED), so there is no
  ledger row: `spec_state_gate.py` rejects a row whose `from` equals its `to`,
  and fabricating a transition that did not happen is the lie this campaign
  exists to remove.
- The hub's two remaining honest classes are untouched: `EVIDENCE-ONLY` (21,
  the classification work) and the `v1.9.0` release cut (an owner decision).

## Not changed

- No requirement text. No spec deltas, therefore no `specs/` directory in this
  package; the closure table is the only spec edit.
- No detector, gate, or threshold. The audit's `UNCITED-BINDING` rule and the
  CI ratchet (TEST-MISSING + SCENARIO-UNBOUND = 0) are exactly as they were.

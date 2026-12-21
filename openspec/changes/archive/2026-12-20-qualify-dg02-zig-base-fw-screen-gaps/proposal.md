# Qualify the DG-02 zig, baseline, CI-template, framework-CI, gate and screen rows

## Why

The sealed DG-02 disposition
([aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl))
left 21 rows (DG02-U-015..017, 023..024, 059..061, 070..072, 161..164, 171..172,
179..182) UNPROVEN with named missing conjuncts that no previous lane covered.
They span six requirement families — `baseline-ownership`, `ci-template-contract`,
`framework-ci`, `gate-execution-contract`, `fleet-manager-signed-state`,
`per-screen-tracking`, `zig-opengl-engine` — and their conjuncts fall into four
classes: aggregate test runs that are not row-bound behavioral receipts,
unresolved historical citations, the lead's acceptance/transition ceremony, and
real behavioral holes (no named selector for `zig-engine-01`/`zig-ui-inv-01`/
`zig-regress-01`; a vacuous-green fixture that never showed discovery losing an
eligible test file; a forbidden-file check asserted only by substrings).

## What Changes

- Row-bound behavioral receipts: each requirement's own test nodes are read,
  verified to genuinely assert the requirement, and run in isolation at a
  recorded SHA; every cited node appears in `evidence-nodes.txt` with a passing
  selection run.
- New behavioral controls where the referenced tests do not cover the clause:
  engine-detection and Zig-UI-inventory selectors (`zig-engine-01`,
  `zig-ui-inv-01`), the Zig pattern classes through the real staged CLI
  (`zig-regress-01`), a discovery-loses-an-eligible-file vacuous-green control
  (`gate-vacuous-01`), an end-to-end `--all` window CLI control
  (`gate-allwindow-01`), and executed forbidden-file / gate-suite step bodies
  (`ci-match-01`, `ci-run-01`).
- One red-first fix: unrecognized manifest engine names are now `unknown` in
  both game gates (registry `FAIL-27e0a712`, `fix_commit: "pending"`).
- Historical and external conjuncts are preserved with their absent conjuncts
  named verbatim; no history is invented and no lifecycle transition is
  proposed.

## Impact

Tests only (plus two one-line normalizations in `scripts/scene_inventory.py`
and `scripts/game_regression.py`). No spec `Status:` line, no
`openspec/state-ledger.jsonl`, no `tests/expected-counts.json`, no other change
package. The lead performs the acceptance/ledger ceremony after independent
audit.

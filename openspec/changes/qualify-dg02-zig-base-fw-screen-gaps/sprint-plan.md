# Sprint plan — DG-02 zig, baseline, CI-template, framework-CI, gate and screen gaps

Use the [sprint dispatch guide](../../SPRINTS.md) with this package's
[tasks](tasks.md), [proposal](proposal.md), and the sealed disposition in
[dg-02-evidence-ledger-reconciliation](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).

`skip_specs: true` — this package lands no spec deltas; the rows it qualifies
are review rows against published specs. No ledger rows and no spec `Status:`
edits come out of this lane; the lead performs that ceremony after independent
acceptance.

## Roles

- Lead: own requirement mapping and review decisions; sign off only after
  evidence reconciliation; perform the acceptance/ledger ceremony.
- Qualification engineer (this lane): read each row's sealed `missing_conjuncts`,
  produce row-bound behavioral receipts (isolated runs + new controls where the
  referenced tests do not cover the clause), and record every absent conjunct
  verbatim.
- Independent auditor: separate session replays every cited node at the
  recorded SHA, re-runs the red-first probes, and verifies no history was
  invented and no forbidden file was touched.
- Accountable owners: DevGate gate owners (regression/run-tests/scanner),
  fleet-manager owner, game-gate owner (scene inventory / game regression),
  template/CI owner.

## S1 — intake and baseline

- Map the 21 rows (DG02-U-015..017, 023..024, 059..061, 070..072, 161..164,
  171..172, 179..182) to their requirements and their sealed conjuncts.
- Classify each conjunct: isolated-run gap / historical-citation gap /
  lead-ceremony gap / real behavioral hole. Verify every referenced test node
  by READING it before citing it.
- Exit when each row has a named plan and every behavioral hole has a planned
  control.

## S2 — behavioral work

- Row-bound isolated runs for the test-covered rows (baseline-ownership,
  fleet-006-*, screen-inv-*, zig-scope-01, the gate rows).
- New controls where the referenced tests do not assert the requirement's own
  clauses: zig engine detection + Zig UI inventory (DG02-U-179/180), Zig
  pattern classes through the real staged CLI (DG02-U-182), the vacuous-green
  losing-file fixture (DG02-U-071), the `--all` window CLI scenario
  (DG02-U-072), and executed forbidden-file / gate-suite template step bodies
  (DG02-U-023/024).
- Red-first discipline: reproduce each defect before fixing; one fix landed
  (unrecognized engine names), logged with `fix_commit: "pending"`.

## S3 — independent qualification

- Auditor replays `evidence-nodes.txt` at the recorded SHA, re-runs the JS
  selection for the run-tests nodes, and re-runs the red-first probe against
  the reviewed tree `666cbed7` for the gate-allwindow window defect.
- Auditor verifies verbatim absent conjuncts against the sealed disposition
  rows and confirms no state-ledger / spec-Status / expected-counts edits.

## S4 — integration and closeout

- Full suites (`tests`, `fleet-manager/tests`) and the shipped gates at the
  working head; gate-honesty: a skipped or tooling-blocked gate is recorded as
  such, never green.
- Handoff: per-row dispositions, node receipts, file digests, the failure
  registry entry, the routed maintainer decisions (framework-CI warning-clean
  conjunct, fork-PR/pre-merge conjuncts), and the pre-existing failures owned
  elsewhere.
- Preserve UNPROVEN wherever the conjunct is historical or external; propose
  no lifecycle transition.

# Qualify mon, session, and rule evidence gaps

## Why

The sealed DG-02 disposition
([aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl))
records 18 rows no previous lane covered: `mon-enroll-01` (DG02-U-044),
`mon-alert-01` (U-045), `mon-monitor-hub-01` (U-046), `session-01..06`
(U-165..170), `mon-tc-01..06` (U-173..178), `rule-config-01` (U-068),
`rule-fresh-01` (U-069), and `fleet-add-01` (U-001). Their missing conjuncts
are exact: row-bound behavioral receipts never sealed where module-level runs
exist, one real doc/code mismatch (the schema scenario's filename activates no
validation), one real fresh-install contract violation (the shipped
silent-success baseline ships families enabled, so the specified skip notice
cannot appear), one real runbook contract with no behavioral control at all,
and one fleet walkthrough whose contract test verifies almost none of the
operational requirements it names.

## What Changes

- Add row-bound behavioral controls in one new module
  (`tests/test_mon_session_rule_qualification.py`) for the real holes:
  the mon-alert-01 dedupe key and affected-repo routing, the
  mon-monitor-hub-01 runbook/off-repo-duties contract, the rule-config-01
  schema-contract activation (red-first), the rule-fresh-01 fresh-install
  skip notice (reproduced red, routed), and an independent fleet-add-01
  walkthrough contract covering every operational requirement.
- Fix the rule-config-01 mismatch red-first: the gate now resolves its project
  config from the scenario's specified `.guardrails/schema-contract.json` and
  the documented `.guardrails/schema-health.json`, failing closed on
  disagreeing dual declarations (registry `FAIL-4c371782`).
- Run every requirement's own test nodes in isolation at recorded SHAs and
  seal the exact node IDs and results as row-bound receipts — including the
  mon-tc-01 selector that a Windows-only privilege skip left unrun.
- Preserve every acceptance/bundle/lifecycle/roster-citation conjunct
  verbatim: those close only through the lead's ceremony and independent
  acceptance; nothing here claims them and no history is invented.

## Impact

One new test module, one gate script's config resolution, one failure-registry
entry, and this package's evidence. No ledger rows, no spec `Status:` edits,
no `tests/expected-counts.json` edit (needed rows reported to the lead), no
other change package touched. The rule-fresh-01 fix is deliberately NOT
landed: it collides with the premise of an existing shared test file
(`tests/test_silent_success_gate.py`), which is routed to the lead with both
resolution options.

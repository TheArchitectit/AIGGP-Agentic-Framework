# Sprint plan — DG-02 mon, session, and rule gaps

Use the [sprint dispatch guide](../../SPRINTS.md) with this package's
[tasks](tasks.md), [proposal](proposal.md), and the sealed rows in
[the DG-02 aggregate disposition](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).

Exercise the native entry point for this change. A change to session startup
or manifest handling also needs a carrier-specific receipt.
[Session adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Roles

- Lead: adjudicate the rule-fresh-01 baseline-vs-canary conflict, reconcile
  evidence, stamp `fix_commit`, own the acceptance ceremony and state gate.
- Qualification engineer (this lane): read each row's named tests, run
  row-bound isolated receipts at recorded SHAs, write the missing controls in
  ONE new module, land only fixes that break no shared test file.
- Independent auditor: separate session re-runs the cited-node selection,
  checks the red-first records against the unmodified shapes, and validates
  that no absent conjunct is claimed.
- Accountable owners: monitor-hub maintainer (runbook), gate-configuration
  owner (schema config filename), silent-success gate owner (fresh-install
  contract), fleet template owner (walkthrough), DG-02 evidence owner.

## S1 — intake and baseline

- Treat the sealed `missing_conjuncts` as the exact scope; classify each as
  isolated-receipt, real behavioral hole, or lead-ceremony/historical.
- Read the named requirement tests before citing them; a module-level green
  is not a row receipt.
- Record the working head, the concurrent lanes' uncommitted delta present in
  the tree, and every cited file's SHA-256.
- Exit when each row's plan is: isolated run, new control, or preserved
  verbatim — no row is left unplanned.

## S2 — implementation and evidence

- Row-bound isolated runs for mon-enroll-01/mon-alert-01/mon-monitor-hub-01,
  session-01..06, mon-tc-01..06 (including the selector the Windows run
  skipped), and fleet-add-01's named walkthrough node.
- New controls in `tests/test_mon_session_rule_qualification.py` for the real
  holes: mon-alert-01 dedupe key, mon-monitor-hub-01 runbook contract,
  rule-config-01 schema-contract activation (red-first fix + registry entry),
  rule-fresh-01 fresh-install skip notice (red reproduction, routed), and the
  fleet-add-01 independent walkthrough contract.
- No fix lands that requires editing an existing shared test file; those
  collisions are routed with exact node IDs.

## S3 — independent qualification

- Auditor re-runs `evidence-nodes.txt` at the reviewed head and checks every
  cited node passes there.
- Auditor verifies the red-first records (rule-config-01 2 failed at the
  unmodified gate; rule-fresh-01 xfailed reproduction) and the fix's
  non-regression (`tests/test_schema_health_config.mjs` green).
- Auditor checks every preserved conjunct appears verbatim and that no
  bundle/transition/citation is claimed.

## S4 — integration and closeout

- Family suites + the cited-node selection + the gates over the delta at the
  final reviewed commit; report honestly what ran where.
- Handoff: per-row conjunct disposition, node IDs + results + SHAs, the
  rule-fresh-01 adjudication options, the expected-counts floor row, and the
  registry stamp request.
- Close nothing here: rows stay UNPROVEN until the lead's ceremony; no
  ledger row, no spec `Status:` edit is made by this package.

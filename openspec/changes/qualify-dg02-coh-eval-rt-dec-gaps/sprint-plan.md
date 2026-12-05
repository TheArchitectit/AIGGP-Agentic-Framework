# Sprint plan — DG-02 coh-eval, coh-rt and coh-dec gaps

Use the [sprint dispatch guide](../../SPRINTS.md) with this package’s
[tasks](tasks.md), [proposal](proposal.md), and the batch 003/004 reviews
([batch-003](../dg-02-evidence-ledger-reconciliation/batches/batch-003/README.md),
[batch-004](../dg-02-evidence-ledger-reconciliation/batches/batch-004/README.md)).

Exercise the native entry point for this change. A change to session startup
or manifest handling also needs a carrier-specific receipt. [Session adapter
assignments](../../SPRINTS.md#session-adapter-matrix).

## Roles

- Lead: own requirement mapping and review decisions; seal bundles and run
  the state gate only after independent acceptance.
- Luna: implement the row-bound controls and collect the isolated receipts.
- Independent auditor: separate session verifies that each cited node
  genuinely asserts its requirement's clauses, replays the controls, and
  checks the per-row receipts against the recorded SHAs.
- Accountable owners: coherence evaluation owner, container runtime owner,
  decision contract owner, and the DG-02 evidence owner.

## S1 — intake and baseline

- Treat the sealed batch-003/004 findings for rows DG02-U-026..043 as
  current evidence leads; they establish no historical closure.
- Map the conjunct classes: cited-diff provenance (preserved verbatim),
  row-bound receipt gaps (isolated node runs), module-level-vs-row-level
  gaps (node-level receipts), and the acceptance conjunct (the lead's
  ceremony).
- Read every named test module first-hand; record which clauses the cited
  suites genuinely assert and which are unasserted.
- Exit when each unasserted clause has an owner and a real-call control
  design; live-deployment and cross-host statements are called out
  separately as NOT_RUN.

## S2 — implementation and evidence

- Write the clause-closing controls in three family-named modules with real
  calls only (no mocks): declared-inputs-only mediation, ledger accounting,
  requirement-reference rejection, outcome preservation under enforcement
  policy, deterministic evidence-manifest digests, non-grantee secret
  absence, network-denial chaining, protocol-envelope naming, exit/decision
  single-valuedness, error-class promotion blocking and inventory-mode
  non-authorization, findings sort stability.
- Run every requirement's own node selection in isolation (one row-bound run
  per row) and record exact node IDs, results and file SHA-256 digests.
- Keep the historical and acceptance conjuncts preserved verbatim; invent
  no history and propose no lifecycle transition.

## S3 — independent qualification

- Auditor reads the cited nodes and confirms each asserts the clauses its
  row claims (a passing test that asserts nothing relevant is not evidence).
- Auditor replays the isolated row runs and the evidence-nodes selection run
  at the recorded SHA and checks the digests.
- Auditor confirms no shared test file, spec `Status:` line, ledger row or
  expected-counts row was modified by this package.

## S4 — integration and closeout

- Run the family suites, the full test suite, the DevGate gates, strict
  OpenSpec, traceability and the evidence validator at the final reviewed
  commit.
- Handoff: per-row conjunct treatment, node receipts, digests, named
  residuals and NOT_RUN items, auditor verdict, and the lead-action list.
- Close only accepted evidence; the sealing/acceptance/state-gate ceremony
  stays with the lead and no row leaves UNPROVEN without its named conjunct.

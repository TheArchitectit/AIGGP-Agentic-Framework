# Sprint plan — DG-02 evaluation-context, evidence and game-regression gaps

Use the [sprint dispatch guide](../../SPRINTS.md) with this package's
[tasks](tasks.md), [proposal](proposal.md), and batches 004–006 review
([batch-004](../dg-02-evidence-ledger-reconciliation/batches/batch-004/README.md),
[batch-005](../dg-02-evidence-ledger-reconciliation/batches/batch-005/README.md),
[batch-006](../dg-02-evidence-ledger-reconciliation/batches/batch-006/README.md)).

Exercise the native entry point for this change. A change to session startup or
manifest handling also needs a carrier-specific receipt. [Session adapter
assignments](../../SPRINTS.md#session-adapter-matrix).

## Roles

- Lead: prioritize the named conjuncts, reconcile evidence, own the acceptance
  ceremony, and sign off on the routed contract questions.
- Luna: implement isolated fixtures and collect row-bound receipts.
- Independent auditor: separate session checks fixture realism, red-first
  output, node selections and per-row conjuncts.
- Accountable owners: spec-coherence service owner (context/evidence
  contracts), game-gate maintainer (scanner/logger), DG-02 evidence owner.

## S1 — intake and baseline

- Treat batch 004–006 findings for rows U-047..051, U-052..058, U-062..067 as
  evidence leads; they do not establish historical closure.
- Map tasks 1.x to the coh-ctx rows, 2.x to the coh-ev rows, 3.x to the
  game-reg rows; task 4 to evidence/state gating.
- Pin the synthetic fixture contract (R9), the child-process environment the
  attestation nodes require, and the seam each scenario admits (service entry
  point, promotion-consumer gate, detached-approval hook, scanner/logger CLIs).
- Exit when every named conjunct is classified: behavioral (control written),
  isolated-receipt (selection run), historical (preserved verbatim), or
  routed (contract question named).

## S2 — implementation and evidence

- Tasks 1.1–1.5: month-old replay admission, fresh policy-granted recapture
  pairing, partial-cache-key reevaluation completion, and the coh-ctx-01
  clock/issuance scenario — through the real service and real consumer seams.
- Tasks 2.1–2.7: promotion-path write failure, replacement-runner
  reproduction, retention-expiry reevaluation with re-supplied bytes, current
  signer authority at the promotion decision, disclosure exclusion in sealed
  evidence, and the detached-approval rejection of an edited package.
- Tasks 3.1–3.4: honest duplicate append (red-first fix in the scanner's
  registry path), registered NULL_DEREF blocking in real staged/unstaged git
  changes, seeded-replay adjudication of a later divergence, and the
  ORPHAN_SIGNAL/pre-commit receipt.
- Task 4: per-row isolated selection runs with exact node IDs, results and
  SHA; every historical or acceptance conjunct preserved verbatim.
- Exit with deterministic outcomes and no external publication.

## S3 — independent qualification

- Auditor replays the red-first toggle for the duplicate-pattern fix and the
  selection run at the recorded SHA.
- Auditor checks every cited node genuinely asserts its requirement's
  behavior; a module pass is not a row receipt.
- Auditor checks the named residuals (remote-durability stage policy,
  unregistered sensitive text inside an excerpt, engine-side replay, foreign
  replacement host) are recorded, not papered over.

## S4 — integration and closeout

- Run the qualification modules, the cited families, strict OpenSpec,
  traceability, evidence validation and the state gate at the final reviewed
  commit (lead).
- Handoff: per-row conjunct map, selection receipt, red-first output, routed
  contract questions, expected-counts rows needed, auditor verdict.
- Close only accepted evidence; no ledger row, no spec `Status:` edit, and no
  history invented in this package.

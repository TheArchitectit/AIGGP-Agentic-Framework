# Tasks — AIGGP business readiness

## 1. Establish the baseline

- [x] 1.1 Read repository instructions, guardrails, generated OpenSpec status,
  active changes, and readiness source documents.
- [x] 1.2 Pin the source to the fetched default-branch revision and preserve
  unrelated work in the original checkout. Baseline: `26ed88af3473b0a3f01e34aae941a3b271bdd133`.
- [x] 1.3 Run the required read-only regression audit and record existing
  findings without claiming they are new or fixed. `python3 scripts/regression_check.py --all` returned existing pattern notices and file-size warnings; zero hard-size blocks and zero scope gaps.

## 2. Map business-operability gaps

- [x] 2.1 Refresh the readiness report from the current generated index and
  evidence ledger; distinguish source, hermetic, operational, and owner
  acceptance evidence.
- [x] 2.2 Route delivery, runtime authority, recovery, release, lifecycle
  evidence, optional integrations, and adopter acceptance to their current
  owning OpenSpec packages.
- [x] 2.3 Record business qualification dependencies, exit tests, and
  writer/auditor/lead/owner handoffs without closing capability tasks.
- [x] 2.4 Add a change-local business-readiness contract for revision-bound
  claims, evidence classes, unknown owner routing, and blockers; keep delivery,
  runtime, recovery, and release behavior in their owning capabilities.

## 3. Validate the planning artifact

- [x] 3.1 Have a separate reviewer verify every status count and linked active
  workstream against the exact baseline revision; verify that no production,
  compliance, customer, or external-owner decision is inferred.
- [x] 3.2 A separate reviewer manually replays the positive and negative
  readiness-record examples in [acceptance-record.md](acceptance-record.md).
  This is a documentation-contract review: no record validator exists or is
  being implemented by this change. The reviewer records whether the report
  and spec disposition each case as required; keep each replay `NOT_RUN`
  until that person records it.
- [x] 3.3 Run `openspec validate audit-aiggp-future-readiness --strict`,
  `openspec validate --all --strict`, `python3 scripts/spec_index.py --check`,
  and `python3 scripts/spec_traceability.py`; report each result distinctly.
- [ ] 3.4 Lead reconciles the independent review and validation results. Keep
  the readiness decision bounded until S0–S4 adopter evidence and accountable
  decisions exist.

## 4. Adopter qualification — downstream and conditional

- [ ] 4.1 S0: the adopter selects a named use case, data class, deployment
  profile, supported runner, effect scope, objectives, and accountable owners.
- [ ] 4.2 S1: consumer CI/release owner demonstrates the complete check set,
  negative controls, protected promotion enforcement, and artifact readback.
- [ ] 4.3 S2: runtime/identity/data/target owners demonstrate trusted context,
  subject binding, deny-before-effect, failure/unavailability behavior,
  revocation, and privacy-safe evidence using synthetic data.
- [ ] 4.4 S3: monitor maintainer and operator demonstrate integrity-checked
  restore, fencing, authenticated reconciliation, alert continuity, and
  owner-defined recovery objectives on the selected environment.
- [ ] 4.5 S4: adopter security, data, platform, business, legal/service and
  release owners record their own decisions; an independent auditor verifies
  exact-revision evidence; the lead signs only the supported scope.

External adopter tasks remain open until their owners produce receipts.

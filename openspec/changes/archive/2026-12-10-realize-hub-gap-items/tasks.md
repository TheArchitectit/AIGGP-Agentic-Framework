# Tasks — realize-hub-gap-items

### 1. The code builds

- [x] **HUBG-01** — mon-local-02 + mon-recovery-01..05: hub/monitor_recovery.py
  (the listener-address gate, the manifest generation, the private backups,
  the staging-verified restore, the heartbeat reconciliation, the exclusive
  lock + writer generation) + tests/test_hub_monitor_recovery.py (12 tests).
- [x] **HUBG-02** — adapter-01/02: hub/adapters.py (the identity-preserving
  ingestion + the AIGGP-02 loop-verdict contract with self-certification
  refusal) + tests/test_hub_adapters.py (8 tests).
- [x] **HUBG-03** — game-matrix-01..03: scripts/game_phase_gate.py (the
  manifest-driven phase gate, the row + prior-rows accumulation, the
  fail-closed unknown type, the release contract) + tests/test_game_phase_gate.py (10 tests).
- [x] **HUBG-04** — reviewer-01..03: hub/reviewer_sarif.py (the SARIF 2.1.0
  emitter + the viewer-shape self-check, the parity classification, the
  evidence-linked comment guard) + tests/test_reviewer_sarif.py (9 tests).
- [x] **HUBG-05** — glf-image-prov-01/02: scripts/runner_image_provenance.py
  (the cryptographic binding + the offline preflight) +
  tests/test_runner_image_provenance.py (8 tests).
- [x] **HUBG-06** — allowlist-review-01: scripts/secret_allowlist_review.py
  (the verification-date review, the overdue report, the exit contract) +
  tests/test_secret_allowlist_review.py (9 tests).

### 2. The phantom

- [x] **HUBG-07** — spec_discovery._mask_code_spans: a code-span-quoted
  marker is not a requirement; game-daily-04 leaves the ledger;
  tests/test_spec_traceability.py gains the code-span case.

### 3. The records

- [x] **HUBG-08** — drift-setup-note-01: docs/drift-workflow-setup-instructions.md.
- [x] **HUBG-09** — glf-oi-001/002/003: docs/gitlab-adoption-reviews.md.
- [x] **HUBG-10** — fleet-app-10/11: dg-05 evidence/enrollment-verification.md.
- [x] **HUBG-11** — doc-readiness-01/02 + gate-readiness-01:
  audit-aiggp-future-readiness evidence/business-readiness-assessment.md.
- [x] **HUBG-12** — ci-consumer-01..04 + coh-01..07 + spec-state-09..14 +
  spec-state-13/14 reconciliation: the qualification, boundary, disposition,
  and reconciliation records (the dg-04/dg-05/qualify-consumer/
  define-consumer evidence + docs/spec-state-dispositions.md + the
  110-task RECON record).

### 4. The release cut

- [x] **HUBG-13** — release-main-coverage-01: the owner-approved version
  (v1.6.0), the CHANGELOG entry, the annotated tag on the reviewed main
  commit — the Release Coverage gate goes green.

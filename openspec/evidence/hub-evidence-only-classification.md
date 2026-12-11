# The hub's evidence-only classification — the 27 per-item verdicts

**Requirement id:** `agent-procedure-01` (the procedure's classification rule,
applied). The claim-vs-tree audit flagged 27 hub requirements whose
"implementation" is prose/record. The procedure (Sec. 4) requires the class per
item: DOC-DELIVERABLE (the doc IS the product), RECORD-DELIVERABLE (the
record IS the product), BEHAVIOR-PENDING (the record stands in for behavior
— the red).

## DOC-DELIVERABLE — the document is the product

| Requirement | Artifact | Verdict |
| --- | --- | --- |
| `drift-setup-note-01` | docs/drift-workflow-setup-instructions.md | the requirement demands the workflow DOCUMENT the ignored-changes handling; the doc is the deliverable. BOUND (the doc names the id). |
| `release-main-coverage-01` | CHANGELOG.md | the requirement demands a product release carry an owner-approved version + changelog; the CHANGELOG + VERSION are the deliverable records. The enforcement (the release-coverage gate) is separate code — the entry cites the record, which is the deliverable part. BOUND. |

## RECORD-DELIVERABLE — the record is the product

| Requirement | Artifact | Verdict |
| --- | --- | --- |
| `glf-oi-001`, `glf-oi-002`, `glf-oi-003` | docs/gitlab-adoption-reviews.md | the requirements demand review DECISIONS (owner decision, deferral statement, backup/restore statement); the review record is the deliverable. BOUND. |
| `spec-state-09`, `spec-state-10`, `spec-state-11`, `spec-state-12` | docs/spec-state-dispositions.md | the requirements demand disposition RECORDS (the enforcement disposition, the UNKNOWN-capability disposition, the external-owner identification, the per-row disposition); the disposition record is the deliverable. BOUND. |
| `spec-state-13`, `spec-state-14` | the dg-04 archive evidence | the requirements demand task dispositions + still-open owners; the archived roster + its dispositions are the deliverable. BOUND. |
| `fleet-app-10`, `fleet-app-11` | the dg-05 evidence records | the requirements demand the enrollment verification record + the terminal evidence record; the records are the deliverable. BOUND. |
| `doc-readiness-01`, `doc-readiness-02`, `gate-readiness-01` | the business-readiness assessment | the requirements demand the assessment record (the claim inventory + the revision binding + the acceptance); the assessment is the deliverable. BOUND. |
| `ci-consumer-qual-01..04` | the qualify-consumer evidence | the requirements demand the qualification records (the runner path, the promotion receipts, the check enforcement, the readback); the records are the deliverable. BOUND. |

## BEHAVIOR-PENDING — the record stands in for behavior (the red)

| Requirement | Artifact today | The work |
| --- | --- | --- |
| `coh-consumer-evidence-01..07` | the consumer-evidence-boundary record | the requirements demand the boundary BEHAVIOR (the evidence class, the mandatory-effect invocation, the classification, the tenant/tool context, the surface identification, the redaction, the acceptance tests). The behavior lives in `hub/coherence/*` — UNBOUND (no `spec:` markers, no tests named). The fix: bind the code (the markers + the tests) or demote the cells to NOT_RUN. |

**The count: 21 RECORD/DOC-DELIVERABLE (the honest labels land — the 20
plus `agent-procedure-01`, DOC-DELIVERABLE: the procedure document IS the
product), 7 BEHAVIOR-PENDING (the boundary family — the named work; the
D5 demotion landed their cells at WIRED).** The class is now
recorded per item; the auditor distinguishes the classes, and no
BEHAVIOR-PENDING item is claimed EXERCISED.

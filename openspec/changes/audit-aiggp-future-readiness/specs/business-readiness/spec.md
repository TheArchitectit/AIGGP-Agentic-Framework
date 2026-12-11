## Purpose

Define the minimum evidence record and handoff needed before an AIGGP
business-use claim is treated as accepted. This change adds an assessment
contract only; delivery, identity, authorization, recovery, and release
behavior remain owned by their existing capabilities and the adopter.

## ADDED Requirements

### Requirement: A business-readiness record identifies its evidence scope
<!-- id: doc-readiness-01 -->
A business-readiness assessment SHALL bind its claims to an immutable source
revision and name the use case, deployment profile, required controls, evidence
class, result state, and accountable accepting role for each claim. A source
contract or hermetic fixture result SHALL NOT be represented as an operational
observation or accountable acceptance.

#### Scenario: Complete evidence is scoped to one use
- **WHEN** an assessment has the source revision, use case, deployment profile,
  control, evidence class, result, and accountable role
- **THEN** it records the bounded scope and links the exact supporting receipt

#### Scenario: Evidence is missing a revision or class
- **WHEN** a readiness claim lacks an immutable source revision or a distinct
  evidence class
- **THEN** the claim remains `NOT_RUN` or `UNPROVEN` and cannot be stated as
  accepted business readiness

### Requirement: Unknown accountable decisions block acceptance
<!-- id: doc-readiness-02 -->
An assessment SHALL keep an external or adopter-owned decision open when its
accountable owner, environment, receipt, or acceptance criteria are unknown.
The handoff SHALL name the missing role or artifact and SHALL NOT infer owner
approval from upstream CI, a synthetic fixture, a source marker, or a checked
planning task.

#### Scenario: Owner or environment is unknown
- **WHEN** a business, security, data, platform, runtime, or service decision
  has no named accountable role or selected environment
- **THEN** the decision is `NOT_RUN`, the missing input is routed to the
  appropriate owner, and the broader readiness claim stays blocked

#### Scenario: An upstream fixture passes
- **WHEN** repository tests pass but the adopter's protected path or runtime
  has no receipt
- **THEN** the fixture result is recorded at its tested scope and adopter
  acceptance remains open

### Requirement: Readiness status is derived from required claims
<!-- id: gate-readiness-01 -->
An assessment SHALL report a use case as accepted only when every required
claim has current, revision-bound evidence and its accountable owner has
accepted that scope. Any required claim that is `NOT_RUN`, `UNPROVEN`, stale,
or rejected SHALL prevent the assessment from reporting the use case as
accepted.

#### Scenario: All required claims are accepted
- **WHEN** every required claim has a current receipt and accountable owner
  acceptance for the selected use case
- **THEN** the assessment may report acceptance limited to that use case and
  deployment profile

#### Scenario: One required claim remains open
- **WHEN** any required claim is missing, stale, unproven, not run, or denied
- **THEN** the assessment identifies that blocker and does not report the
  selected use case as accepted

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `doc-readiness-01` (A business-readiness record identifies its evidence scope) | **EXERCISED** | `openspec/changes/audit-aiggp-future-readiness/evidence/business-readiness-assessment.md` | `openspec/changes/audit-aiggp-future-readiness/evidence/business-readiness-assessment.md` |
| `doc-readiness-02` (Unknown accountable decisions block acceptance) | **EXERCISED** | `openspec/changes/audit-aiggp-future-readiness/evidence/business-readiness-assessment.md` | `openspec/changes/audit-aiggp-future-readiness/evidence/business-readiness-assessment.md` |
| `gate-readiness-01` (Readiness status is derived from required claims) | **EXERCISED** | `openspec/changes/audit-aiggp-future-readiness/evidence/business-readiness-assessment.md` | `openspec/changes/audit-aiggp-future-readiness/evidence/business-readiness-assessment.md` |

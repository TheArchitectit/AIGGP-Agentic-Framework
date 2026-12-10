# consumer-delivery-evidence Specification

## Purpose
A consumer of the gate family is qualified to deliver: the reference
delivery workflow names its supported runner path and pins its tooling
revision, the reference promotion verifier matches the candidate source
revision and immutable artifact digest against the required successful
check receipts and the consumer's approval, the qualification procedure
verifies the protected promotion path rejects a failing candidate before
deployment, and the adopting promotion handoff binds the subject
attestation, the approved artifact, and the runtime readbacks.

## Requirements

### Requirement: Consumer qualification proves its declared runner path
<!-- id: ci-consumer-qual-01 -->

The reference delivery workflow SHALL name its supported runner path, pin the
tooling revision, enumerate required checks, and produce exact-revision check
receipts from a nonempty evaluation. It SHALL distinguish an optional runner
path that has not completed the same qualification.

#### Scenario: Hosted reference candidate is evaluated
- **WHEN** a clean reference consumer runs the declared hosted workflow
- **THEN** it runs the declared required checks using the pinned tooling and
  records the checked source revision and runner class

#### Scenario: A required gate cannot run in the selected environment
- **WHEN** a required check depends on a component absent from a runner path
- **THEN** the candidate is reported incomplete and the path is not represented
  as qualified

### Requirement: Consumer promotion verifies candidate and artifact evidence
<!-- id: ci-consumer-qual-02 -->

The reference promotion verifier SHALL match a candidate source revision and
immutable artifact digest with all required successful check receipts, the
consumer's approval reference, and a recovery reference.

#### Scenario: Approved artifact is accepted
- **WHEN** the protected reference path evaluates the approved candidate and
  all its evidence matches the artifact selected for promotion
- **THEN** the verifier records acceptance for that digest

#### Scenario: Evidence is stale, skipped, or for another artifact
- **WHEN** a required result is skipped, missing, unsuccessful, from another
  source revision, or bound to another artifact
- **THEN** the verifier denies promotion and identifies the missing or
  mismatched evidence

### Requirement: Required checks are enforced before protected promotion
<!-- id: ci-consumer-qual-03 -->

The consumer qualification procedure SHALL verify that the configured
protected promotion path requires its declared checks and rejects a failing
candidate before deployment. Observational findings SHALL be reported with
their enforcement status.

#### Scenario: A failed required check is found
- **WHEN** the reference path receives a candidate with a failed required check
- **THEN** no artifact is promoted and the qualification record identifies the
  enforcement point

#### Scenario: A check runs only after promotion
- **WHEN** a check is configured only to report after promotion
- **THEN** qualification records it as observational and does not count it
  toward the required pre-promotion checks

### Requirement: Deployment readback matches the approved promotion target
<!-- id: ci-consumer-qual-04 -->

The adopting promotion handoff SHALL verify the existing subject attestation
and detached approval. It SHALL match the approved artifact and selected
deployment target to returned runtime readback before reporting verified
deployment.

#### Scenario: The target reports the approved artifact
- **WHEN** existing attestation and approval verify and the selected deployment reports the approved artifact
- **THEN** the handoff records verified deployment with the selected target and observed immutable artifact identity

#### Scenario: Runtime evidence cannot be matched
- **WHEN** reported target or artifact differs from the approved selection or readback is unavailable
- **THEN** the handoff reports the reason and withholds verified deployment evidence

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `ci-consumer-qual-01` (Consumer qualification proves its declared runner path) | **EXERCISED** | `openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/evidence/consumer-delivery-qualification.md` | `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_model_v1.py`, `fleet-manager/tests/test_operations_v1.py`, `tests/test_check_charset.py` |
| `ci-consumer-qual-02` (Consumer promotion verifies candidate and artifact evidence) | **EXERCISED** | `openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/evidence/consumer-delivery-qualification.md` | `tests/test_artifact_hygiene.py`, `tests/test_coh_ctx_ev_qualification.py`, `tests/test_coh_ev_qualification.py`, `tests/test_consumer_policy_qualification.py` |
| `ci-consumer-qual-03` (Required checks are enforced before protected promotion) | **EXERCISED** | `openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/evidence/consumer-delivery-qualification.md` | `actions/stitcher-codereview/test/fixture-c-reverse-drift.test.ts`, `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_contracts_v1.py`, `fleet-manager/tests/test_operations_v1.py` |
| `ci-consumer-qual-04` (Deployment readback matches the approved promotion target) | **EXERCISED** | `openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/evidence/consumer-delivery-qualification.md` | `fleet-manager/tests/test_adapters_qualification_v1.py`, `fleet-manager/tests/test_lifecycle_v1.py`, `fleet-manager/tests/test_model_v1.py`, `fleet-manager/tests/test_operations_v1.py` |

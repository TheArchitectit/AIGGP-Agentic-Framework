# openspec-proof-gate Specification

## ADDED Requirements

### Requirement: The acceptance claim states the bindings it verified
<!-- id: rule-proof-07 -->
The gap-manifest acceptance claim SHALL state the binding facts the seal
re-resolved: each entry's cited artifact exists, its sha256 matches, the
artifact names the requirement id, and no citation is circular. It SHALL NOT
claim the entries are "realized" or that a proof gate ran green, because the
seal neither checks behavior nor runs that gate. It SHALL record its proximate
invoker (`sealed_by`) and that its independence is process-enforced, not
mechanic.

#### Scenario: the regeneration seals the claim
- **WHEN** `regenerate_openspec.py` runs the acceptance seal
- **THEN** the claim records `sealed_by=regenerate_openspec.py`, states that the bindings were verified, and does not assert a gate run it did not perform

#### Scenario: a writer labels itself the verifier
- **WHEN** the seal is invoked with the actor's own role as the verifier
- **THEN** it refuses to seal, and the refusal names the independence requirement

#### Scenario: the procedure records the residual
- **WHEN** the regeneration seals the acceptance inside the writer's session
- **THEN** the agent procedure records that an independent audit role, a different session that re-runs the gates and reads the artifacts, is what makes the claim an acceptance rather than a signature

#### Scenario: the claim is read as proof of behavior
- **WHEN** a reader takes a VERIFIED acceptance claim as evidence that the requirement's behavior exists
- **THEN** the procedure's residual paragraph and the claim's own observation say otherwise: the behavior proof is the completion audit and the named tests, not the seal

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `rule-proof-07` (The acceptance claim states the bindings it verified) | **EXERCISED** | `scripts/seal-gap-acceptance.py`, `docs/OPEN-SPEC-WORK-PROCEDURE.md` | `tests/test_acceptance_seal_claim.py` |

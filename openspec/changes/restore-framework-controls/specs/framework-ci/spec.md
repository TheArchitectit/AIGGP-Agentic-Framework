## ADDED Requirements

### Requirement: Isolated Pi carrier includes registry readers
<!-- id: fw-ci-pi-deps-01 -->
The isolated Pi carrier fixture SHALL stage the complete registry reader dependency set without sharing the live registry.

#### Scenario: Carrier runs without repository imports
- **WHEN** the isolated carrier exercises accepted and refused sessions
- **THEN** it records only the accepted session and the refusal retains its critical outcome

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fw-ci-pi-deps-01` | **WIRED** | `tests/fixtures/pi_session_carrier.ts` | `tests/test_pi_extension_adapter.py` |

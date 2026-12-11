## MODIFIED Requirements

### Requirement: Tokens are not stored or logged in plaintext
<!-- id: mon-sec-02 -->
Token material SHALL remain absent from persistent diagnostics and public
evidence. Refresh/read failures SHALL report only a secret-free state and
reason, and synthetic controls SHALL assert that the token value is absent
from the reported state.

#### Scenario: refresh failure is diagnosed safely
- **WHEN** a synthetic read, expiry, or metadata validation failure occurs
- **THEN** the diagnostic names the failure class without including token data

#### Scenario: registry remains non-secret
- **WHEN** a registry is loaded or persisted
- **THEN** no usable heartbeat token value is present in the stored record

#### Scenario: volume read
- **WHEN** the runner registry volume is inspected
- **THEN** no usable heartbeat token value is present at rest

#### Scenario: enroll output
- **WHEN** enrollment returns its response
- **THEN** the issued token is not written to stdout or CI logs

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `mon-sec-02` (Tokens are not stored or logged in plaintext) | **EXERCISED** | — | `tests/test_hub_registry_schema.py`, `tests/test_hub_security_qualification.py` |

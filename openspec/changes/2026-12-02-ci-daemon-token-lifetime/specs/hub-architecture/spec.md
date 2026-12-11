## ADDED Requirements

### Requirement: Installation-token renewal is atomic and expiry-bound
<!-- id: mon-auth-renewal-01 -->
The optional daemon renewal producer SHALL mint a successor and validate its
expiry from the same mint result before replacing the configured token file.
Replacement SHALL be atomic, mode 600, and preserve existing
enrollment and configuration fields. A one-hour credential SHALL be renewed on a
30-minute cadence. A failed mint, validation, or replacement SHALL leave the
previous complete file intact and expose a secret-free failure.

#### Scenario: same-mint successor is installed
- **WHEN** a synthetic mint returns a token and its future expiry
- **THEN** validation uses that same expiry, the complete file is atomically
  replaced, and unchanged metadata is preserved

#### Scenario: renewal failure preserves the prior file
- **WHEN** minting, validation, or replacement fails
- **THEN** the prior complete file remains byte-for-byte usable, the failure is
  visible without secret material, and no partial successor is consumed

#### Scenario: cadence precedes expiry
- **WHEN** a one-hour credential lifetime is configured
- **THEN** the producer attempts renewal every 30 minutes, before expiry

### Requirement: Monitor authentication refuses stale state and preserves compatibility
<!-- id: mon-auth-expiry-01 -->
When `HUB_GITHUB_TOKEN_FILE` is configured, every authenticated monitor
request SHALL require a token and a verified future expiry from that file.
If a subsequent read fails, the monitor MAY reuse a previously verified token
only until expiry and SHALL report degraded health. Health diagnostics SHALL
exclude credential values.

#### Scenario: fresh read and cached read
- **WHEN** a readable file contains a token and future expiry, or a subsequent
  read fails before that expiry
- **THEN** the first state is healthy and the second may use the cached token
  only with degraded secret-free health

#### Scenario: stale or malformed state fails closed
- **WHEN** a request attempt reaches expiry, or file metadata is missing,
  malformed, or unreadable after expiry
- **THEN** no authenticated request is sent and health is not reported as
  healthy

#### Scenario: legacy static mode remains compatible
- **WHEN** no daemon token file is configured and a static environment token is
  supplied
- **THEN** existing transport callers retain their static-token behavior, with
  no daemon renewal claim inferred

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `mon-auth-renewal-01` (Installation-token renewal is atomic and expiry-bound) | **EXERCISED** | `templates/runner-monitor/hub-token-refresh.sh` | `tests/test_hub_token_refresh.py` |
| `mon-auth-expiry-01` (Monitor authentication refuses stale state and preserves com) | **EXERCISED** | `hub/auth.py`, `hub/github_client.py` | `tests/test_hub_token_lifetime.py`, `tests/test_hub_auth_integration.py` |

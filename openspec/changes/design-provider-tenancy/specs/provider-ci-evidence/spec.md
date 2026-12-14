## ADDED Requirements

### Requirement: Tenant-local CI feed
<!-- id: hub-msp-01 -->
<!-- draft: unreviewed -->
The hub SHALL bind each runner and collector to a verified tenant, project and environment and distinguish registrations, reporting hosts, available workers and completed jobs.

#### Scenario: Authorized path and failure boundary
- **WHEN** a local collector sends a signed and sequenced event
- **THEN** MC can ingest the approved scoped receipt without a GitHub request and missing data ages to unknown

#### Scenario: Isolation control
- **WHEN** a reporter replays an event under another tenant or impersonates a runner
- **THEN** the operation fails closed with no unauthorized disclosure or effect and a redacted, attributable decision is available for review

### Requirement: One owner per upstream feed
<!-- id: hub-msp-02 -->
<!-- draft: unreviewed -->
The hub SHALL share a scoped feed lease and budget accounting with the tenant broker, never a signing key or global credential.

#### Scenario: Authorized path and failure boundary
- **WHEN** MC and the local fleet request the same repository activity
- **THEN** one authorized owner performs bounded upstream work; other consumers read aged cache or explicit unknown and preserve rate headroom

#### Scenario: Isolation control
- **WHEN** another customer attempts to consume or override the first customer’s App grant
- **THEN** the operation fails closed with no unauthorized disclosure or effect and a redacted, attributable decision is available for review

### Requirement: Attributable CI outcomes
<!-- id: hub-msp-03 -->
<!-- draft: unreviewed -->
The hub SHALL emit immutable tenant-scoped job and gate receipts including exact revision, producer, input count, result, evidence digest and blocker.

#### Scenario: Authorized path and failure boundary
- **WHEN** a job is skipped, fails, runs no checks or reports late
- **THEN** the dashboard distinguishes unsupported, stale, skipped and failed from passed and cannot double count replayed attempts

#### Scenario: Isolation control
- **WHEN** a consumer tries to substitute an unrelated revision or replay an accepted record
- **THEN** the operation fails closed with no unauthorized disclosure or effect and a redacted, attributable decision is available for review

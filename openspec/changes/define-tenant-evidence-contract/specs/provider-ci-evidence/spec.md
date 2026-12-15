## ADDED Requirements

### Requirement: Local collector replay boundary
<!-- id: hub-msp-04 -->
<!-- draft: unreviewed -->
Before replay lookup the hub SHALL verify each signed event against independent provider, tenant, environment, site, project, repository, runner and collector bindings. It SHALL atomically commit ID, increasing stream sequence and authorized effects once without polling, enrollment or dispatch. Denials SHALL produce only a redacted attributable decision.

#### Scenario: Invalid envelope
- **WHEN** version, audience, action, time, issuer or workload fails current authorization
- **THEN** deny before consulting replay state

#### Scenario: Advance a local stream
- **WHEN** collector C1 submits a valid fresh sequence 42 after 41 for two registrations, one reporting host and one available worker
- **THEN** the watermark becomes 42 once, the three counts remain distinct and no job credit or upstream request results

#### Scenario: Reject replay or substitution
- **WHEN** a sender repeats an event ID, submits an old sequence, swaps a same-label provider, tenant, environment or runner, or retries after revocation
- **THEN** ingestion denies without disclosure, watermark advancement, freshness refresh or downstream effect

#### Scenario: Cannot verify continuity
- **WHEN** the trusted binding or replay state is unavailable or concurrent delivery loses the atomic claim
- **THEN** ingestion denies rather than resetting the stream or partially applying the event

### Requirement: One immutable outcome per authorized attempt
<!-- id: hub-msp-05 -->
<!-- draft: unreviewed -->
The hub SHALL join signed producer, registration and independent fleet process snapshot to the expected scoped repository, exact revision, run, job, attempt and gate. It SHALL verify evidence bytes against full SHA-256 and bind that digest immutably to the slot with producer, timing, evaluated count, exit, result and blocker. A job SHALL count once across gates.

#### Scenario: Alternative identity for the same slot
- **WHEN** event ID, producer or digest changes for an occupied slot
- **THEN** reject without creating another slot

#### Scenario: Match the live replacement
- **WHEN** the trusted snapshot distinguishes a stale registration from a live replacement for R1 revision A run U7 job J7 attempt 1 and only the replacement matches the signed passing evidence E7
- **THEN** only the replacement earns one attribution and one pass for A with no registration mutation or job dispatch

#### Scenario: Sibling registration target
- **WHEN** only the requested registration target changes from T1 to same-label T2 while the verified owner remains T1
- **THEN** attribution, pass credit and dashboard writes are denied for both customers without revealing the sibling

#### Scenario: Conflicting or replayed evidence
- **WHEN** a previously accepted slot is submitted again even with a fresh sequence, a digest mismatches the bytes, or revision A is offered for B
- **THEN** the hub rejects the submission without overwriting the original, advancing replay state or crediting another attempt

#### Scenario: Authorized rerun
- **WHEN** the expected attempt advances to 2 but only attempt 1 has a passing receipt
- **THEN** attempt 1 remains historical and attempt 2 has no pass until its own qualifying evidence arrives

### Requirement: Fenced customer polling budget
<!-- id: hub-msp-06 -->
<!-- draft: unreviewed -->
The broker SHALL authorize one live owner per scoped feed and epoch, sharing an atomic customer budget across its feeds, callers and retries. It SHALL check the customer installation grant, lease fence, cooldown and reserved headroom before each simulated call and fence cache publication. Followers SHALL receive only authorized age-labelled cache or unknown, never credentials or an independent polling fallback.

#### Scenario: Contention for the last call
- **WHEN** Mission Control and fleet request the same activity with one call above reserve
- **THEN** one owner consumes one reservation for one simulated call and neither a follower nor a competing customer feed can spend that same unit

#### Scenario: Stale or foreign authority
- **WHEN** epoch 7 retries after epoch 8 takes over, a customer tries to override another grant, or stage presents a production installation
- **THEN** deny without owner eviction, call, debit, cache publication or foreign cache disclosure

#### Scenario: Exhaustion and cooldown
- **WHEN** a 429 cooldown is active, available units reach reserve or budget state cannot be verified
- **THEN** no new call or debit occurs and an authorized reader sees age-labelled cached data or unknown, not fresh evidence

### Requirement: Non-vacuous current status
<!-- id: hub-msp-07 -->
<!-- draft: unreviewed -->
The projection SHALL credit only a current, authorized exact attempt with a nonempty expected gate set, complete fresh verified coverage, successful exits, positive evaluated counts and no blockers. It SHALL preserve raw outcomes separately from freshness and report unknown, stale, skipped, unsupported, NOT_RUN and failed distinctly. No non-pass SHALL authorize dispatch or release.

#### Scenario: Expiration and late arrival
- **WHEN** a worker sample expires or an authenticated receipt arrives beyond its freshness window while its envelope and grant remain valid
- **THEN** expired availability becomes unknown rather than zero and late evidence is historical stale only, never replacing current status or extending freshness

#### Scenario: Policy skip versus absent capability
- **WHEN** a policy skip identifies its blocker, owner and decision expiry or a producer identifies a missing platform capability with a blocker
- **THEN** the former is skipped and the latter unsupported; neither receives pass credit even if metadata validation succeeds

#### Scenario: Empty or incomplete evaluation
- **WHEN** OK claims zero evaluated inputs, required evidence is absent, or a skip lacks mandatory metadata
- **THEN** deny pass, retain a zero-input NOT_RUN blocker for empty evaluation and flag missing evidence or invalid metadata without inferring success

#### Scenario: Failure overrides discovery
- **WHEN** a verified job exits 7 despite discovering two files
- **THEN** record failure without pass credit regardless of discovery count

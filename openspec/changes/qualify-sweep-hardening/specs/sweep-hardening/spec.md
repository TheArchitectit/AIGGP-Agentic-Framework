# Sweep hardening

## Purpose

Keep fleet feeds complete and truthful under GitHub primary and secondary rate
limits by classifying responses, backing off with durable resume, reporting
reach separately from scans, and refusing to call partial coverage complete.

## ADDED Requirements

### Requirement: Rate-limit class governs retry and identity selection
<!-- id: sweep-01 -->
The sweep SHALL classify 403/429 responses as PRIMARY, SECONDARY or UNKNOWN
using status plus rate-limit and `Retry-After` headers. Core headroom SHALL NOT
be reported as primary exhaustion. Secondary limiting SHALL back off in place;
the optional primary-only identity selection is not provided by this
wait-only implementation.

#### Scenario: Primary exhaustion waits or changes approved identity
- **WHEN** a response shows the relevant allowance exhausted with reset metadata
- **THEN** the wait-only hub checkpoints the class and deadline while retaining
  its existing identity
- **AND** only the selected App/T1 installation-reach path may change to an
  owner-approved reach-equivalent identity with a mode readback

#### Scenario: Secondary limiting with core headroom throttles in place
- **WHEN** an actions API returns 403 or 429 while core allowance remains
- **THEN** the sweep classifies SECONDARY, reduces request pressure and backs off
- **AND** it does not change identity or assert that more budget would fix it

#### Scenario: Ambiguous limiting remains unknown
- **WHEN** response headers are missing or contradictory
- **THEN** the sweep records UNKNOWN, preserves pending work, and keeps the
  request retryable without automatic identity rotation or a complete-coverage claim

#### Scenario: Ordinary permission denial is not a scan
- **WHEN** a response is a non-rate-limit permission denial
- **THEN** the sweep records a failed read, does not classify it as a scan, and
  does not use it as evidence of clean findings

### Requirement: Backoff uses response headers and resumes durable progress
<!-- id: sweep-02 -->
On 403/429, a sweep SHALL read `Retry-After` from HTTP headers, not a JSON
body, use bounded backoff, and atomically persist credential-free progress after
each repository, including a failed or rate-limited repository. Resume SHALL
skip only successful scans and continue named pending or failed work after the
recorded wait/reset, without silently accepting a changed declaration.

#### Scenario: Header delay controls the next attempt
- **WHEN** a limited response carries a valid `Retry-After` header
- **THEN** a fake-clock test observes no earlier retry
- **AND** a body-only, malformed, or absent hint uses bounded fallback backoff

#### Scenario: An interrupted pass resumes at unfinished work
- **WHEN** earlier repositories scanned successfully before interruption
- **THEN** a new process does not refetch those successful repositories and resumes the first named pending repository

#### Scenario: Retry exhaustion remains resumable
- **WHEN** bounded attempts end while limiting continues
- **THEN** the checkpoint retains the cursor, class and not-before metadata, the repository remains unfinished, and the pass does not report complete coverage

#### Scenario: Declaration change invalidates prior progress
- **WHEN** the declared or reached source set changes between runs
- **THEN** prior results are not silently reused and the report records the invalidation

### Requirement: Every pass reports declared reached and scanned separately
<!-- id: sweep-03 -->
The sweep SHALL emit declared, reached and scanned counts on successful,
partial and failed passes and SHALL name every declared repository outside
installation reach. Cross-owner absence SHALL be
`unreachable_by_construction`, not a transient failure. Scanned SHALL mean
completed scans, not attempts, and historical counts SHALL NOT be reused as
live results.

#### Scenario: A cross-owner declaration stays visible
- **WHEN** a declared repository is absent from installation reach
- **THEN** it is named outside reach and counted in declared but not reached or scanned, with the count difference visible in the summary

#### Scenario: Limiting separates reach from completed work
- **WHEN** reached repositories remain pending after secondary limiting
- **THEN** reached exceeds scanned, the summary still carries all three counts, and every unfinished repository is named

### Requirement: Partial coverage cannot be published as complete
<!-- id: sweep-04 -->
The sweep SHALL set `coverage_complete` only when all declared repositories are
accounted for and no reached repository remains unfinished. A partially
limited pass SHALL return exit 4, name uncovered repositories, and mark reports
and feed entries incomplete. Findings SHALL remain a cleanliness result and
SHALL NOT be conflated with missing coverage: a complete pass with findings
returns exit 1.

#### Scenario: A six-repository blind spot fails coverage
- **WHEN** a fixture reproduces limiting for six declared project entries
- **THEN** the result is exit 4 with `coverage_complete=false`, all six are named unfinished, and no downstream consumer labels the feed complete

#### Scenario: Resume can complete coverage later
- **WHEN** a subsequent pass finishes all reached repositories from the checkpoint
- **THEN** it may set `coverage_complete=true` only after named outside-reach and scan results account for the entire declaration

#### Scenario: Findings do not erase scan coverage
- **WHEN** every reachable repository finishes and at least one has findings
- **THEN** coverage may be complete while the sweep returns exit 1 rather than clean success

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `sweep-01` (Rate-limit class governs retry and identity selection) | **EXERCISED** | `hub/github_client.py` | `tests/test_sweep_transport.py` |
| `sweep-02` (Backoff uses response headers and resumes durable progress) | **EXERCISED** | `hub/github_client.py`, `hub/sweep.py` | `tests/test_sweep_transport.py`, `tests/test_sweep_resume.py` |
| `sweep-03` (Every pass reports declared reached and scanned separately) | **EXERCISED** | `hub/sweep.py`, `scripts/installation_reach.py` | `tests/test_sweep_resume.py` |
| `sweep-04` (Partial coverage cannot be published as complete) | **EXERCISED** | `hub/sweep.py` | `tests/test_sweep_resume.py` |

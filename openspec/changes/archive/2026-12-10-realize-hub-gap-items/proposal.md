# Realize the hub gap items (45)

> **Status:** Realized. The hub's 45 recorded-absence entries land as: 17
> code builds with source markers (the monitor recovery contract, the
> adapters-and-loops contract, the game phase gate, the reviewer surfaces,
> the image provenance, the allowlist review), one phantom resolved (the
> discovery now masks code spans — game-daily-04's scenario-quoted marker),
> 26 records (the implementation entries), and the release cut
> (release-main-coverage-01). Hub 332/332 with zero recorded absences.

## Why

The proof closure bound the hub's 333 requirements: 288 at source, 45 as
recorded absences. The 45 span six natures: code contracts (the monitor
recovery, adapters, reviewer, game matrix, provenance, allowlist), records
(readiness, consumer delivery, consumer boundary, fleet-app enrollment,
gitlab reviews, spec-state dispositions, the drift note), a release cut, and
one phantom (a scenario-quoted code-span marker parsed as a requirement).

## What Changes

- **Code builds (17)** — `hub/monitor_recovery.py` (mon-local-02,
  mon-recovery-01..05), `hub/adapters.py` (adapter-01/02),
  `scripts/game_phase_gate.py` (game-matrix-01..03),
  `hub/reviewer_sarif.py` (reviewer-01..03),
  `scripts/runner_image_provenance.py` (glf-image-prov-01/02),
  `scripts/secret_allowlist_review.py` (allowlist-review-01) — each with a
  behavioral test battery.
- **The phantom** — `spec_discovery._mask_code_spans`: a marker quoted
  inside a code span (a scenario's example) is not a requirement;
  game-daily-04 (the gate-scope-honesty delta's scenario example) leaves the
  ledger; the implementation (rule-denominator-01) was already there.
- **Records (26)** — the drift setup note, the gitlab adoption reviews
  (OI-001/002/003), the fleet-app enrollment verification, the
  business-readiness assessment, the consumer-delivery qualification, the
  consumer-evidence boundary, the spec-state dispositions, and the
  archive-task reconciliation (110 tasks × RECON IDs).
- **The release cut** — release-main-coverage-01: the owner-approved version
  + CHANGELOG entry + the annotated tag on the reviewed main commit.


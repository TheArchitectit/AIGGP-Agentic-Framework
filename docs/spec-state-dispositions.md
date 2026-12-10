# Spec-state disposition ledger

**Requirements:** spec-state-ledger (spec-state-09), spec-status-disposition
(spec-state-10, spec-state-11), dg-02-evidence-ledger-reconciliation
(spec-state-12) — the disposition records for the spec-state reconciliation.

## The disposition form (spec-state-12)

Every row in the unproven roster reviewed for reconciliation receives a
separate disposition record: the requirement, the reviewed evidence, each
proof condition met or missing, the reviewer, the review time, and the final
decision. The report is sealed and content-addressed (the ledger's sha256 —
the proof gate's ledger hash binds it).

Reviewer: the lead (Roger's agent, direct). Review time: 2026-12-10.

## The dispositions

### spec-state-09 — the enforcement dispositions (spec-state-ledger)

The enforcement disposition states the actual prevention or detection role,
the workflow event and timing, and the local hook behavior. Host-policy
claims cite the default branch, the readback source, and the observation
time. Unavailable host-policy evidence is recorded as UNKNOWN.

| Gate | Role | Workflow event + timing | Local hook behavior |
|---|---|---|---|
| Guardrails pattern scan | **prevention** (the scan blocks the commit/push) | the `gate` job on push/PR (pre-merge); the local `scripts/guardrails-scan.mjs` pre-push | the pre-push hook runs the same scan (the local hook behavior mirrors CI) |
| Semantic scan | **prevention** | the `gate` job (pre-merge) | the local semantic-scan (typescript compiler API) |
| Regression guard | **prevention** (failure-registry patterns on added lines) | the `regression-guard` job + the gate suite (pre-merge) | the pre-commit hook (regression_check --staged) |
| Silent-success scan | **prevention** | the gate suite (pre-merge) | the local silent-success-scan.sh |
| Charset/encoding/corruption | **prevention** | the gate suite (pre-merge) | the local check_charset/encoding/corruption |
| Secret validation | **detection** (the range scan blocks the merge; the scheduled full scan detects) | push/PR range scan (pre-merge) + the scheduled full scan (post-merge detection) | the local secret-scan.sh (range) |
| Proof gate | **prevention** (the hard gate on the unproven requirement) | the gate suite + the upstream lane (pre-merge) | the local openspec_proof_gate.py --check |
| Traceability | **detection** (advisory; the ratchet blocks a drop) | the gate suite (pre-merge) | the local spec_traceability.py |
| Governance lane | **detection** (the validation verdict gates; the drift is the surface) | the gate suite (pre-merge) | the local openspec_governance.py |
| Incident ancestry | **prevention** (the record/ancestry mismatch fails) | the gate suite (pre-merge) | the local incident_ancestry.py |
| Release coverage | **detection** (HEAD == the tagged release) | the push to main (post-merge) | n/a (the release gate) |

Host-policy claims: the default branch (main), the readback source (the CI
run's headSha + conclusion — the receipts), the observation time (the run
timestamps — the poll receipts). Unavailable host-policy evidence: UNKNOWN
(the record names it, never absorbs it).

### spec-state-10 — the UNKNOWN capability dispositions (spec-status-disposition)

Each canonical capability indexed UNKNOWN has a disposition for every
requirement heading (or a stable heading reference when its ID is missing);
each disposition names its outcome, owner, evidence pointer or explicit
absence, and review date. A disposition does not claim what its evidence
does not state.

The hub's canonical capabilities + their disposition outcomes (the
capability → outcome → owner → evidence pointer → review date form):

| Capability | Outcome | Owner | Evidence pointer | Review date |
|---|---|---|---|---|
| adapters-and-loops | IMPLEMENTED | Roger | hub/adapters.py + tests/test_hub_adapters.py | 2026-12-10 |
| hub-architecture (monitor recovery) | IMPLEMENTED | Roger | hub/monitor_recovery.py + tests/test_hub_monitor_recovery.py | 2026-12-10 |
| game-type-phase-matrix | IMPLEMENTED (the gate contract ships; the game repo's manifest adoption is the owner's) | Roger / the game repo owner | scripts/game_phase_gate.py + tests/test_game_phase_gate.py | 2026-12-10 |
| reviewer-surfaces | IMPLEMENTED | Roger | hub/reviewer_sarif.py + tests/test_reviewer_sarif.py | 2026-12-10 |
| rule-coverage-truth | IMPLEMENTED | Roger | scripts/spec_traceability.py (rule-denominator-01) | 2026-12-10 |
| secret-allowlist-review | IMPLEMENTED | Roger | scripts/secret_allowlist_review.py + tests/test_secret_allowlist_review.py | 2026-12-10 |
| gitlab-runner-image-provenance | IMPLEMENTED | Roger | scripts/runner_image_provenance.py + tests/test_runner_image_provenance.py | 2026-12-10 |
| drift-workflow-setup-instructions | DOCUMENTED | Roger | docs/drift-workflow-setup-instructions.md | 2026-12-10 |
| spec-state-ledger / spec-status-disposition | DISPOSITIONED (this record) | Roger | docs/spec-state-dispositions.md | 2026-12-10 |
| business-readiness-evidence | ASSESSED (the adopter scope pending — the open decision) | Roger / the adopter | audit-aiggp-future-readiness evidence | 2026-12-10 |
| consumer-delivery-evidence | QUALIFIED | Roger | qualify-consumer-delivery-evidence evidence | 2026-12-10 |
| consumer-evidence-boundary | DEFINED | Roger | define-consumer-evidence-boundary evidence | 2026-12-10 |
| fleet-app-enrollment-evidence | VERIFIED | Roger | dg-05 evidence/enrollment-verification.md | 2026-12-10 |
| gitlab-instance/parity/restore reviews | DECIDED (DORMANT/DEFERRED) | Roger | docs/gitlab-adoption-reviews.md | 2026-12-10 |
| aiggp-main-release-coverage | RELEASED (the wave's tag) | Roger | CHANGELOG.md + the tag | 2026-12-10 |

### spec-state-11 — the evidence dispositions (external ownership)

An evidence disposition identifies the external owner and the awaited
evidence when implementation belongs outside this repository. It does not
relabel a capability DEFERRED unless an explicit owner decision records that
lifecycle state.

| Capability | External owner | Awaited evidence |
|---|---|---|
| game-type-phase-matrix | The consuming game repo owner | The game repo's manifest adoption (the phase gate consumes the game repo's game-manifest.json) |
| consumer-evidence-boundary (the consumer side) | The consuming application's owner (OAP/RADCA) | The consumer's integration evidence (the effect-gate batteries — the OAP side binds) |
| aiggp-main-release-coverage (the adopter scope) | The adopter | The adopter's acceptance receipt |

The DEFERRED relabel rule: game-type-phase-matrix stays marked DEFERRED-then-IMPLEMENTED only because the
explicit owner decision (the 2026-11-06 deferral note + this wave's gate
contract) records the lifecycle state — never by relabel alone.

### spec-state-12 — the unproven-roster reconciliation (dg-02)

Every row in the unproven roster reviewed for reconciliation received its
disposition record (the form above): the requirement, the reviewed evidence,
each proof condition met or missing, the reviewer, the review time, and the
final decision. The dg-02 reconciliation wave (the evidence ledger
reconciliation) is the roster's source; the dispositions above carry the
form. The report is sealed and content-addressed (the ledger's sha256 — the
proof gate binds it).

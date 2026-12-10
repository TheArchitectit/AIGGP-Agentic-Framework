# Business-readiness assessment — the AIGGP gate consumer

**Requirements:** business-readiness-evidence — the requirement ids are
`doc-readiness-01`, `doc-readiness-02` and `gate-readiness-01` (the delta's
ids; prose shorthand `doc-business-readiness-01/02` /
`gate-enterprise-readiness-01` names the same three requirements). The
assessment binds its claims to an
immutable source revision, names the use case/profile/controls/evidence
class/result state/owner, keeps external decisions open where their owner is
unknown, and reports a use as accepted only when every required claim has
current revision-bound evidence + the owner's acceptance.

## The assessment

| Field | Value |
|---|---|
| **Source revision** | `67ba73cd56c3…` (the hub main at the assessment head — the immutable revision the claims bind to; the wave's own closure lands after it) |
| **Use case** | The fleet gate consumer: the AIGGP DevGate gates replayed at the consumers (rad-gateway, R.A.D.1.C.A.1, agent-guardrails-template, openagentplatform, missioncontrol, radicalopenmcpplatform) — the pattern/semantic/regression/silent-success/charset/corruption/secret/proof/traceability gate family |
| **Deployment profile** | The pinned-framework consumer profile: each consumer pins the framework (the full commit SHA / submodule gitlink) and replays the gates from `.devgate/scripts/` (the drift-workflow-setup-instructions record) |
| **Required controls** | guardrails pattern scan, semantic scan, scope contract, regression guard (failure-registry patterns), silent-success scan, charset + encoding + corruption, secret validation (range + scheduled full + ledger), the openspec proof gate, spec traceability, the openspec governance lane, incident ancestry, the release coverage gate |
| **Evidence class** | Specified (the specs + contracts), hermetically exercised (the test batteries at a named revision), operationally observed (the CI runs on the fleet runners), accepted (the owner's bounded acceptance) — the four classes of the design's boundary |
| **Result state** | Specified ✓; hermetically exercised ✓ (the 2,600+ hub tests + the consumer batteries green at head); operationally observed ✓ (the CI receipts across the fleet at the closure heads); accepted — **the bounded internal scope, accepted; the adopter scope pending** (below) |
| **Accountable owner** | Roger (the fleet owner of record) |

## The owner decisions (kept open where unknown — doc-business-readiness-02)

| Decision | Owner | State |
|---|---|---|
| The internal consumer scope acceptance | Roger | **Accepted** (the bounded internal scope — the six consumers replay the gates at the pins) |
| The adopter-scope acceptance (an external consumer adopting the gate family) | The adopter | **OPEN** — the adopter's owner, environment, receipt, and acceptance criteria are unknown; the decision stays open (not converted to acceptance by the internal scope) |
| The GitLab instance activation (OI-001) | Roger | **DORMANT** (explicit — the gitlab-adoption-reviews record) |
| The live parity (OI-002) / backup-restore (OI-003) | Roger | **DEFERRED/DORMANT** in relation to OI-001 (the gitlab-adoption-reviews record) |
| The game-type phase matrix (the consuming game repo) | The game repo owner | **OPEN** — the gate contract ships (game_phase_gate.py); the game repo's manifest adoption is the owner's |
| The hub release cut (release-main-coverage-01) | Roger | **Accepted at the wave's close** (the tag + CHANGELOG entry — the release record) |

The handoff names the missing receipt for each open decision (the adopter's
acceptance receipt; the game repo's manifest adoption receipt).

## The acceptance report (gate-enterprise-readiness-01)

The selected use (the internal consumer scope) is reported **accepted** only
because every required claim has current revision-bound evidence: the
controls above are green at the revision (the CI receipts across the fleet,
the test batteries, the proof gate 1,010/1,010 across the seven consumers),
and the accountable owner (Roger) has accepted that bounded scope. Any
required claim without current revision-bound evidence would keep the use
UNACCEPTED — the report does not launder an open decision into acceptance
(the adopter scope stays open, named above).

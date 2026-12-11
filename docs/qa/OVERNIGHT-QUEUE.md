# The overnight queue — the agents' to-do list

> **The dispatch.** The fleet is handed back at `06bfd36a`. This is the work
> queue: the remaining items per repo + the audit-round items, each with its
> acceptance criterion. The agents pick items top-down; a repo's items are
> done when its completion audit reports zero new red. The rules every agent
> follows: [docs/OPEN-SPEC-WORK-PROCEDURE.md](../OPEN-SPEC-WORK-PROCEDURE.md)
> + the state table in [HANDOFF-2026-12-10.md](HANDOFF-2026-12-10.md).

## How an agent works an item

1. `python3 scripts/implementation_audit.py --root . --report --json red.json`
   — the red.
2. The item's scope (the requirements named).
3. Bind or write: `bind_verifications.py --report`, then the tests.
4. The closure cells + the ledger rows + the sealed bundles — **ONE diff**
   (rule 3).
5. `python3 scripts/regenerate_openspec.py --root .` — the ONE command.
6. `python3 scripts/spec_state_gate.py --repo .` + the audit again — the
   red shrank.
7. Commit. The registry record if a bug was fixed (rule 8).

---

## Unit 1 — the hub (`AIGGP-Agentic-Framework`)

### 1.1 The boundary family (7 requirements — the real code work)

`coh-consumer-evidence-01..07` — the consumer-evidence boundary BEHAVIOR.
The `hub/coherence` code implements it; the gap entries cite the evidence
record (class=evidence-record); the cells are WIRED (the D5 demotion).

- **The work:** per requirement — the `spec: coh-consumer-evidence-0N`
  marker on the implementing module, the behavioral control exercising the
  scenario (the real code path, the outcome asserted), the closure cell +
  the ledger row + the sealed bundle in one diff.
- **Acceptance:** the audit reports the 7 WIRED→EXERCISED; the cells'
  Verification names the new tests; `spec_state_gate` reconciled.

### 1.2 The 50 unbound

The requirements naming no verification (the audit's TEST-MISSING 50).

- **The work:** `bind_verifications.py --report`; per requirement — the
  test exists (bind) or it doesn't (write it).
- **Acceptance:** TEST-MISSING 0.

### 1.3 The 378 unbound scenarios

The SCENARIO-UNBOUND 378 — one behavioral control per scenario (the
campaign's standard: the real code path, the scenario's WHEN/THEN asserted).

- **Acceptance:** SCENARIO-UNBOUND 0; the ratchet baseline recalibrated.

---

## Unit 2 — the fleet (per repo)

Each repo: the WIRED requirements — bind the tests (the test-of-module
signal) or write them (the behavioral controls); the evidence-only
classifications (the Sec. 4 judgment per item, the hub's exemplar:
`openspec/evidence/hub-evidence-only-classification.md`).

| Repo | WIRED | Evidence-only | The bulk |
| --- | --- | --- | --- |
| `radicalopenmcpplatform` | 147 | 74 | the r41/r42/r43 families |
| `R.A.D.1.C.A.1` | 120 | 16 | the dec02/crl families |
| `missioncontrol` | 66 | 8 | the osgov/releasei/secretsv families |
| `openagentplatform` | 23 | 0 | — |
| `rad-gateway` | 12 | 3 | — |
| `agent-guardrails-template` | 6 | 8 | the tpl families |

- **Acceptance:** the repo's completion audit reports zero new red; the
  ratchet baseline calibrated; `regenerate_openspec.py` green.

---

## Unit 3 — the audit-round items (the G1-G8 + the C-list)

| # | Item | The work |
| --- | --- | --- |
| G1 | The spec-state gate is range-local | The statement "reconciled per push" (never "reconciled") lands in the procedure + the master record; the 82 full-range violations are triaged (pair-cancellation + stale digests under re-sealed bundles) |
| G2 | The seal's hard-coded observation | The observation says what the audit actually verified (the bindings), not "the proof gate ran green" (which only holds via regenerate_openspec.py's ordering) |
| G3 | The audit-role independence is a CLI label | The handoff states it (the writer running `--verifier audit-agent` satisfies it mechanically); the procedure names the residual |
| G4 | The lane tails | 28 lane scripts `exit $?` after the reporter — the reporter's exit code IS the lane's verdict at top level; the Node gates degrade gracefully, the lanes need the same guard |
| G5 | Unit 1's demote leg | The boundary family's repair is a pair (the cells demote with rows) — recorded |
| G6 | Three requirement totals (349/343/311) | The reconciliation note (the scopes differ — published-only vs deltas) |
| G7 | The bundle `passed` records | Typed JSON, never execution receipts — the records cite the run (the command + the base) |
| G8 | 5 census gates bind no sha256 | The gap-scan + id-inventory crashes on the hub (exit 2) fixed; the 5 gates' report lines carry the digests |

| # | Item | The work |
| --- | --- | --- |
| C-list | **The binder-vs-audit seam** | 19 requirements the binder counts EXERCISED (doc-shaped) and the audit counts TEST-MISSING — the reconciliation note + the audit recognizing the doc-shaped binding |
| C-list | **The 90 broken links** | rule 6 at scale — the archive re-base across 52 files (the links to the moved packages) |
| C-list | **The hub red 51/378/28** | the re-measured red (the cachyos review) is the calibration baseline for the hub's ratchet |

---

## The receipts

- The reviews: `docs/qa/review-handoff-workstation-a.md` (462 lines) +
  `docs/qa/review-handoff-workstation-b.md` (603 lines).
- The master record: `infra-info/openspec-proof-realization-program.md`.
- The census baseline: the 24-gate census (the empty-tree probe) —
  re-run after each unit: `gate-census.py`.

**Done looks like:** every requirement's state earned (EXERCISED with bound
tests, or the honest DOC/RECORD label, or NOT_RUN with the reason), the
completion audit reports zero BEHAVIOR-PENDING and zero unbound scenarios
across the fleet, and the acceptance claims are current at every head — the
completion certificate.

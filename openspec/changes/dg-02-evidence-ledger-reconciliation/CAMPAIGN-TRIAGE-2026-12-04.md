# DG-02 row-closure campaign — triage and scope (2026-12-04)

Mechanical triage of the 182-row sealed disposition
([aggregate/dg02-row-disposition.jsonl](aggregate/dg02-row-disposition.jsonl))
against each row's recorded `missing_conjuncts`. This document scopes the
closure campaign; it claims nothing that the sealed aggregate does not.

## The three classes

| Class | Rows | What the conjuncts say | Outcome |
|---|---|---|---|
| **Closed** | 4 (DG02-U-157..160) | Qualification gaps + missing accepted bundle | **EXERCISED** — independently accepted bundles, ledger rows landed 2026-12-04 (`openspec/state-ledger.jsonl`, seal `sha256:b508fbf4…`) |
| **Historical-provenance absent** | 43 | "citation is empty" / "provenance remains rejected" / "historical record cites no implementation path or commit range" / "Zig commit citation is unresolved" | **UNPROVEN, permanently** — by the DG-02 design's explicit rule ("Historical evidence is absent → preserve UNPROVEN and name the absent conjunct"). No test can create history. These rows are the sealed record's preserved unprovable claims |
| **Qualification-type** | 135 (114 pure + 21 mixed) | "X requires qualification" / "needs row-bound evidence" / "needs proof" / "no row-bound passing test result is sealed" + the acceptance conjunct | **Closable** through the proven pipeline: behavioral controls → sealed bundle → independent acceptance → ledger row + spec state edit → state gate |

## What "closable" costs

Each closable row needs: a named behavioral control demonstrating the
requirement's behavior at a recorded SHA, a sealed requirement-specific
bundle with per-test passed records (the `tests.json` contract
`scripts/spec_state_gate.py` enforces), independent acceptance of the
bundle + digest, and a ledger row accompanied by its spec's state edit in
the same commit. The pipeline is proven end-to-end by DG02-U-157..160 —
the worked example lives in `qualify-dg02-reconciliation-proof-gaps` and
`openspec/evidence/fleet-manager-reconciliation/`.

Rows group by requirement family (coh-*, fleet-*, mon-*, gate-*, rel-*,
rule-*, repo-*, spec-fmt-*, ci-sec) across 7 active `qualify-dg02-*`
packages. A family shares implementation and test suites, so the evidence
work batches by package, not by row.

## Non-goals (the design's own)

- No bulk promotion: a passing test suite is not closure for rows whose
  historical provenance is absent.
- No invented history: 43 rows end the campaign UNPROVEN and the record
  says exactly why.
- No terminal status without rows: a spec's `Status:` line may only stand
  terminal when every one of its requirements has a terminal ledger row
  (the state gate's rule 5/6).

## Queue

1. `qualify-dg02-extraction-lifecycle-plan-gaps` (2/16) — in progress.
   Note: its fleet-003-01/03 scope is follow-up evidence only (those rows
   are already EXERCISED; no new transition is possible).
2. `qualify-dg02-boundary-contract-domain-gaps` (0/9).
3. `qualify-dg02-agent-operations-boundary-gaps` (0/11).
4. `qualify-dg02-spec-3d-fleet-gaps` (0/11).
5. `qualify-dg02-monitor-scanner-security-gaps` (0/10).
6. `qualify-dg02-package-release-rule-gaps` (0/13).
7. `qualify-dg02-hub-integration-gaps` (0/12).
8. `qualify-dg02-duplicate-partition-gaps` — the durable follow-up tracker
   (task-1.5 class), separate from row closure.

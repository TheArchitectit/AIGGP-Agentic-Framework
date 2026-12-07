# DG-02 sealing ceremony — lead record (2026-12-05)

How the 182-row sealed disposition closes, mechanically and honestly. The
classification, per-row bounds and cited nodes live beside this file
(`classification.jsonl`, `rowtable.json`, `row-nodes.jsonl`); the builder
(`build_ceremony.py`) emits the two phases' edits and the sealed bundles.

## What closes and what never can

A row closes only when EVERY conjunct in its sealed disposition row is closed
by named passing receipts at HEAD, by an on-platform answer, or by this
ceremony (accepted bundle + trusted digest + proposed lifecycle transition).
Conjuncts that assert absent historical provenance ("provenance remains
rejected", "the original citation is empty", "the Zig citation is unresolved",
"the roster supplies no commit citation", "the cited diff does not change a
named behavioral test module"), out-of-repo enforcement (fork-PR decisions,
host-enforcement inspection, cross-architecture `GIVEN`s this single-arch host
cannot meet), or a normative contract change (the frozen policy-bundle schema's
S6 question; unregistered-text redaction vs the pinned `test_no_redact_values_unchanged`)
are UNPROVEN permanently: no test creates history and this campaign invents
nothing. `classify_rows.py` carries the ruling and reason for every one of the
disposition's distinct conjuncts; `classification.jsonl` is the result:
**107 rows close (4 already closed by the fleet-003 exemplar), 75 stay
UNPROVEN with their absent conjuncts named verbatim.**

Two requirement-text adjudications moved rows against their package verdicts:
`coh-id-04` stays UNPROVEN because its `cross-architecture replay` scenario's
`GIVEN` (two supported architectures) cannot be met on this host; and
`mon-registry-01` stays UNPROVEN because its body demands no committed file
carry host IPs while routed live-fleet findings remain in historical
append-only content. Conversely `coh-ev-03`, `mon-sec-02`, `spec-fmt-03` and
`mon-deadman-01` close: their scenarios run here, with the named NOT_RUN
residuals (genuinely foreign host, hosted CI capture, Windows spoke) preserved
verbatim in the bundles.

## Why two commits, and why the demotion exists

The ledger schema `v1` is frozen: `from` must equal the closure cell's value at
the range's base, `to` the cell's value at its head, `from == to` is rejected,
and a row must accompany a real state edit (the gate's own positive control is
`WIRED -> EXERCISED`). The published closure cells, however, were typed
`**EXERCISED**` BEFORE the ledger existed: they are unbacked claims — exactly
what the 182 migration markers record. A claim that already reads `EXERCISED`
therefore cannot become ledger-backed in one row; the only mechanically valid
and honest path is a real two-step transition:

1. **phase 1 (normalize):** in every capability that must close a row, the
   unbacked claims demote `EXERCISED -> WIRED` ("implemented and wired; the
   terminal claim is unproven") with matching rows and a non-terminal `Status:`
   line. This is true at the moment it lands: no accepted bundle exists yet.
2. **phase 2 (close):** the backed rows promote `WIRED -> EXERCISED` (or
   `OPEN -> EXERCISED` for the no-cell capabilities, the fleet-003 exemplar's
   path) with the cited tests, the sealed per-capability bundles and the
   independent acceptance.

Each phase is one commit, pushed separately, because the state gate reconciles
exactly one commit's range at a time (`spec-state-01`: "in the same commit").
`spec_state_gate.py --base <phase1^> --head <phase1>` and `--base <phase1>
--head <phase2>` are the two reconciliations; the pushed range CI sees is the
same single commit per push.

Capabilities with zero closing rows are left completely untouched: their
claims, their markers and their UNPROVEN rollup are preserved verbatim. The 11
preserved rows that share a capability with closing rows demote with their
siblings (the Status sweep cannot be avoided) and stay `WIRED`, with their
absent conjuncts named in the markers, the sealed dispositions and the
capability bundles.

## The index derivation fix (red-first)

`scripts/spec_index.py` OR-ed migration-marker membership into its UNPROVEN
rollup, so a marker outlived its proof and the fleet-manager-reconciliation
exemplar's four CLOSED rows were invisible as CLOSED. Design section 9.1 is explicit
that a later proof is a ledger row and the marker records *why* only; the fix
makes a proving row supersede its marker while the marker keeps unproved claims
visible as UNPROVEN. Red-first: `test_a_proving_ledger_row_supersedes_a_migration_marker`
(failed before, passes after).

## What the ceremony does NOT claim

The sealed dispositions' verdicts stand. Where a row closes, the closure is the
accepted bundle's per-row conjunct accounting plus the cited passing nodes —
never the prose. Where a row does not close, nothing here says anything about
it beyond the named absent conjunct, preserved verbatim.

## Independent acceptance record (2026-12-05)

First seal: **REJECTED** by the independent acceptor — one node sealed
`passed` (`TestSemanticCheckersExecute::test_the_shipped_semantic_checkers_fire_on_fixture_code`)
deterministically skipped without the `typescript@5` compiler API, and the
owning qualification package's own evidence recorded that receipt as
"NOT_RUN without the parser — never claimed green". The writer's run had
inherited a tool install that a later `npm install --no-save` pruned (the
repo's transient-prune behavior) — an environment-dependent receipt,
unreproducible from the sealed tree.

Fix: provision both pinned tools together (`npm install --no-save
@fission-ai/openspec@1.14.3 typescript@5`) with the provisioning documented
in every bundle's closure record. NOTE — the same transient-prune behavior
bit twice today: a later bare `npm install --no-save <pkg>` silently prunes
the previously installed ones, so the complete provisioning for this tree is
the single command `npm install --no-save @fission-ai/openspec@1.14.3
typescript@5 tsx@4.23.15` (the three pinned tools the suites need: the
OpenSpec CLI for the spec-platform controls, the typescript compiler API for
the semantic-checker control, tsx for the pi-adapter control); re-run the node green with
`DEVGATE_TYPESCRIPT_NODE_MODULES` explicitly unset; re-seal all 26 bundles;
clear the acceptor's three non-fatal anomalies (override rows' bare preserved
segments, duplicate classifier keys, `ANSW` label).

Re-verification: **ACCEPTED** — 700/700 cited nodes re-run from scratch green
under the documented provisioning with no environment overrides; all 26
manifest and 52 object digests recomputed against the pinned values; tamper
probes (flipped tests.json byte, flipped manifest byte, rewritten object
digest) each rejected with exit 1 while untampered bundles validated; the
classifier reproduced `classification.jsonl` byte-identically; 103/103 rows
verified ledger-ready. The acceptance paragraph is transcribed verbatim into
the sealing commit `fa64669`.

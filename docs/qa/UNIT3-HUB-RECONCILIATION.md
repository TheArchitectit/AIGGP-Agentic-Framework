# The Unit 3 hub reconciliation — 2026-12-11

> **What this is.** The audit-round items (G1-G8 + the C-list) that land in
> the HUB repo, reconciled after Unit 1's remainder (items 1.1-1.3) and the
> hub-local sweeps. Every number here was measured at the head this record
> lands on; the commands are named so the next agent can re-measure. The
> master record (infra-info) carries the fleet side.

## The red, before and after

| Measure | Before (431802c) | After (this head) |
|---|---|---|
| TEST-MISSING | 38 | **0** |
| SCENARIO-UNBOUND | 353 | **0** |
| EVIDENCE-ONLY | 21 | 21 (unchanged — the classification surface, not the ratchet's metric) |
| ratchet (TM+SU) | 391 (BASELINE=423) | **0** (BASELINE recalibrated to 0) |

`python3 scripts/implementation_audit.py --root .` — the completion check.
The binding certificate (`openspec_proof_gate.py --check`) was never the
completion certificate (procedure Sec. 1); the audit is.

## G1 — the spec-state gate is range-local

`spec_state_gate.py` defaults to `HEAD^..HEAD`: it reconciles **the push**,
not history. The honest statement is "reconciled per push", never
"reconciled" — the procedure now says so (Sec. 7). The full range
(`17ee0d3^..HEAD`) re-checks every row against the range's NET state, and a
row checked that way can never reconcile when its transition pair lives
inside one range. Measured at this head: **162 violations**, classified:

| Class | Count | Why it is the gate's design, not the ledger's debt |
|---|---|---|
| prior-state artifact (no cell at base) | 71 | the base predates the closure tables; the row's `from` was OPEN against a tree with no cell |
| pair-cancellation (demote row vs HEAD cell) | 51 | a demote/re-promote pair inside one range: each row is checked against the NET cell, and a pair can never cancel against a net |
| marker-window artifact (row predates the marker) | 21 | the original promotion rows' window (f4779db..17ee0d3) predates the `spec:` markers landing (ea44e4f); the markers are the work landing, and they landed later |
| stale bundle under re-seal | 14 | a re-seal moved the manifest digest under the row's original pin (the staleness class the review named, e.g. evc-07) |
| row with no net state edit | 5 | a row whose transition's two legs both sit inside the range |

The repair for a genuine drift is the follow-up pair (demote with rows,
re-promote with rows) — never a rewrite of main. A full-range green is not
the contract; the per-push reconciliation is.

## G2 — the seal's observation

`seal-gap-acceptance.py`'s default observation now says what the audit
actually verified — the bindings (the artifact exists, the digest matches,
the artifact names the id) — not "the proof gate ran green" (which only
holds via `regenerate_openspec.py`'s ordering). Landed before this record;
the script's docstring and the `--observation` contract carry it.

## G3 — the audit-role independence is a CLI label

`--verifier` is process-enforced, not mechanic-enforced: the seal refuses a
verifier equal to the actor, and a writer running `--verifier audit-agent`
satisfies it mechanically. The procedure names the residual (Sec. 5: "on a
100%-agent-run platform that claim … is the truth check"). The handoff
states it. This record adds the hub-side measurement: every seal in the
ceremony runs with `--verifier audit-agent` (the regenerate script's own
invocation).

## G4 — the lane tails

28/28 lane scripts carry the reporter guard (missing reporter → the note +
the lane's own verdict stands). Fixed at 47b17f4, registry FAIL-f6f134a7;
measured at this head: `grep -l "gate-report: unavailable" scripts/lane/*.sh`
= 28 of 28. The runner-nonvacuity lane's guard is behaviorally controlled
(`tests/test_runner_nonvacuity_control.py`: the symlink invocation with no
`../gate_report.py` — the verdict stands, both directions).

## G5 — Unit 1's demote leg (recorded)

The boundary family's repair was a PAIR, per rule 1:

1. the cells read EXERCISED via the weak scenario-words signal (the D5
   contradiction the workstation-a review found),
2. the demote legs landed with rows (the ledger's 04:00/05:00
   EXERCISED→WIRED rows — the demote WITH rows),
3. the markers landed (`ea44e4f` — the `spec: coh-consumer-evidence-0N`
   markers on the implementing modules + the 12-control battery),
4. the re-promotion landed (`7bc9b56` — the cells EXERCISED again, the rows
   opened f0e8d1f → landed ea44e4f, the bundles re-sealed),
5. this head: the audit reports the family clean (no finding of any kind)
   and `tests/test_consumer_evidence_boundary.py` runs 12/12 green.

The demote leg is recorded here because the work order's item 1.1 described
only the promotion; the pair is the rule-1 shape.

## G6 — the three requirement totals

349 / 343 / 311 — the scopes differ, by design:

| Tool | Count | Scope |
|---|---|---|
| `implementation_audit.py` | 349 | every requirement BLOCK in published specs AND active change deltas (no dedupe — a delta restating a published id is counted again) |
| `openspec_proof_gate.py` | 343 | the deduped id map (published + deltas, deduped) |
| `bind_verifications.py` | 311 | published specs only — change-package deltas are drafts; a closure table in a delta is not carried into the main spec by archive |

The Unit 1 work resolved the seam that mattered: the 38 delta-only
TEST-MISSING requirements now carry closure tables in their delta specs
(the binder's own contract names the shape), and the 353 unbound scenarios
are bound. The binder reports 311/311 EXERCISED and the audit reports
TEST-MISSING 0 — the two tools agree on every requirement both see.

## G7 — the bundle `passed` records

Typed JSON, never execution receipts — the records cite the run: every
terminal bundle carries `run.json` (the command + the base), and the
spec-state gate's `evidence_problem` rejects a terminal row whose bundle
has no run citation (the gate checks it; the 431802c wave added the
citations). The re-execution key is the citation, not the assertion.

## G8 — the five census gates

| Gate | The crash | The report line |
|---|---|---|
| `spec_gap_scan.py` | fixed (the game-framework layout expectation) | `gate-report: spec-gap-scan OK — … standard sha256:…` (measured) |
| `spec_id_inventory.py` | fixed (`cli_identity`: the pinned CLI's nameless shape no longer KeyErrors the gate) | `gate-report: spec-id-inventory OK — … standard sha256:…` (measured; note: the argv is the openspec CLI path, not `--root`) |
| pattern / semantic / secret scans | — | each reports through `gate_report.py` beside the scanner (the Node gates' reporter guard + the shell lane's) |

## The C-list

### The binder-vs-audit seam — closed

The 19 doc-shaped requirements the binder counted EXERCISED and the audit
counted TEST-MISSING: the audit's F8 recognition (the gap entry's artifact
names the requirement; a class=evidence-record entry DEFERS) was already in
the code; what was missing was the binding surface — the cells naming the
id-referencing controls. Unit 1's 1.2/1.3 landed exactly that: every
requirement the binder counts EXERCISED now names a verification the audit
recognizes. Measured: binder 311/311 EXERCISED (1075 bindings), audit
TEST-MISSING 0.

### The 90 broken links — rebased (rule 6 at scale)

The archive moves (the 2026-12-10 wave and before) left 90 links to moved
packages across the tree. Rebased to the `archive/<date>-<name>/` paths in
35 files: the secret allowlist's fixture entries (16 — the history-scoped
`aggregate/disposition.jsonl` entry KEEPS its bound commit's path, rule 6's
history clause), the evidence-claim allowlist, the READMEs/HANDOFF/onboarding/
runbook links, the fleet-manager package READMEs, the hub/coherence module
provenance docstrings, `spec_state_gate.py`'s design pointer, the audits
record, the qa review documents, the CHANGELOG's navigational links, and
the active qualify-dg02 packages' evidence links. Two within-package path
corrections found while rebasing: the dg-13/dg-16 delta specs live under
`specs/release-checksum-manifest/` (not `specs/framework-ci/`), and the
oap hardening spec under `specs/oap-evidence-hardening/`.

**The kept set** (measured: 17 files, 31 references, each with its reason):
history-scoped allowlist entries (the bound commit's path), the withdrawn
`spec-audit-rollout` and the external `spec-review-cli`, the missioncontrol
repo path in GITHUB-APP-TOKEN, the stitcher's synthetic fixture trees, the
`<YYYY-MM-DD>` template placeholder in the readback handoff, the Python
string-concatenation and line-wrap artifacts the scanners read as paths
(test_record_deliverables, test_registry_hygiene, AIGGP-DISPOSITION,
mon-session-rule evidence, the workstation-a review), and the synthetic trees in
test_spec_catalog/test_spec_traceability/test_regression_check. History-
scoped records keep their bound commit's path — they describe the old tree.

### The hub red calibration

The ratchet (ci.yml `BASELINE`) was 423 — set from a measurement no
committed tree produced (the review: 286 unreproducible, 423 at the next
wave, red 391-429 across heads). Recalibrated to **0** at this head, the
first head where the completion audit's ratchet metric (TEST-MISSING +
SCENARIO-UNBOUND) measures zero. The ratchet's contract is unchanged: the
red may shrink, never grow — at zero, any new unbacked claim fails the push.
The 21 EVIDENCE-ONLY findings are the classification surface (the Sec. 4
judgment per item), not the ratchet's metric; they are recorded, classified
or pending, and they do not launder a behavior claim.

## The commands

```bash
python3 scripts/implementation_audit.py --root . --report --json red.json
python3 scripts/bind_verifications.py --root . --report
python3 scripts/regenerate_openspec.py --root .
python3 scripts/spec_state_gate.py --repo .                       # per push
python3 scripts/spec_state_gate.py --repo . --base 17ee0d3^ --head HEAD   # the G1 range
python3 scripts/spec_gap_scan.py --root .
python3 scripts/spec_id_inventory.py                               # the CLI path, not --root
python3 scripts/allowlist_health.py
python3 scripts/evidence_claim_check.py --root . --allow docs/evidence-claim-allowlist.txt
```
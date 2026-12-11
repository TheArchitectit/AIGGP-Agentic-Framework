# Review — HANDOFF-2026-12-10 (independent audit role)

**Role:** AUDIT (independent session; not the writer).
**Reviewed at:** `1cbe4d5` (main), VERSION 1.8.1, tag `v1.8.1` at `c3d5fe8`.
The handoff itself was committed by `1cbe4d5`; its Sec. 2 state table names head
`1611f695` — the head at the moment of writing, one commit before the
handoff's own commit.
**Method:** every claim re-measured first-hand. The fleet was read-only; the
hub carries the audit's write-mode runs (bind `--write`, the seal refusal
probe, `regenerate_openspec.py`) — those leave the tree dirty in 5 files,
listed at the end. All commands, outputs, and probes below are the ones
actually run on 2026-12-10/11.

**Verdicts:** VERIFIED / DISAGREES / CANNOT-VERIFY, per claim.

---

## 1. The claims (Sec. 2 — the fleet at handoff)

### 1.1 The heads and releases

| Claim | Measured | Verdict |
|---|---|---|
| hub head `1611f695` | HEAD is `1cbe4d5` (the handoff commit); `1611f69` is its parent — the head at writing time | **VERIFIED-with-note** (stale by the handoff's own commit; the table cannot name its own commit) |
| hub release **v1.8.1** | `VERSION` = 1.8.1; tag `v1.8.1` → `c3d5fe8`; `check_version_truth.py` OK ("VERSION 1.8.1 == newest tag") | **VERIFIED** |
| rad-gateway `2e8b20c6` | `git rev-parse --short=8 HEAD` → `2e8b20c6` | **VERIFIED** |
| R.A.D.1.C.A.1 `8af45cd7` | → `8af45cd7` | **VERIFIED** |
| agent-guardrails-template `333bb35`, **v3.8.27** | → `333bb35c`; `git describe` → `v3.8.27` | **VERIFIED** |
| openagentplatform `cb6ddd9` | → `cb6ddd90` | **VERIFIED** |
| missioncontrol `b6180143` | → `b6180143` | **VERIFIED** |
| radicalopenmcpplatform `ad17fa4` | → `ad17fa4a` | **VERIFIED** |
| infra-info `bb2b56e` | → `bb2b56e0` | **VERIFIED** |

### 1.2 The proof counts

**Hub — claimed 324 EXERCISED / 28 WIRED. Measured 299 / 12. DISAGREES.**

- `python3 scripts/bind_verifications.py --root . --report`:
  `311 requirement(s) — 299 EXERCISED (tests bound), 12 WIRED, 0 NOT_RUN;
  1086 test binding(s)`.
- Independent grep of the closure cells (`**STATE**` in `openspec/specs/*/spec.md`):
  299 EXERCISED / 12 WIRED — the binder and the tree agree.
- Provenance of the wrong number, traced through history:
  - `51344d2` (the bind+demote pass) cells: **285 EXERCISED / 25 WIRED**
    (`git grep -o` at that commit).
  - `1611f69` (the claimed head) cells: **299 / 12** (same method).
  - `cc9781e`'s commit message: "the hub's WIRED set 28 -> 12" — so 28 was
    the pre-split-repair WIRED count; the split repairs (f9c42ac, cc9781e,
    73892e1, 3e4d3e1) landed **under** the CHANGELOG's number.
  - "324 EXERCISED / 28 WIRED" appears verbatim in CHANGELOG 1.8.0 ("1,075
    hub + 331 fleet bindings: hub 324 EXERCISED / 28 WIRED") — a mid-wave
    measurement (pass B, before the demotion pass committed) that matches
    **no committed tree** (51344d2 = 285/25; 1611f69 = 299/12; totals 352 vs
    311 never reconcile). The handoff transcribed the CHANGELOG prose instead
    of re-measuring. Note the fleet numbers in the same table **were**
    re-measured (they all match) — so this is one stale row, not a stale
    method.
  - The CHANGELOG's sibling numbers are likewise stale ("1,075 hub bindings"
    vs the binder's 1086 today; fleet "gateway 84/15; RADCA 2/147; AGT 6/5;
    OAP 4/35; mc 12/97; openmcp 6/265" vs today's 84/12, 15/120, 5/6, 13/23,
    43/66, 124/147).

**Fleet — all six EXERCISED/WIRED pairs VERIFIED** (hub's own
`bind_verifications.py --root <fleet-repo> --report`, read-only):

| Repo | Claimed | Measured | Verdict |
|---|---|---|---|
| rad-gateway | 84 / 12 | 84 / 12 (+ **3 NOT_RUN**) | **VERIFIED** (NOT_RUN omitted) |
| R.A.D.1.C.A.1 | 15 / 120 | 15 / 120 (+ **14 NOT_RUN**) | **VERIFIED** (NOT_RUN omitted) |
| agent-guardrails-template | 5 / 6 | 5 / 6 | **VERIFIED** |
| openagentplatform | 13 / 23 | 13 / 23 (+ **3 NOT_RUN**) | **VERIFIED** (NOT_RUN omitted) |
| missioncontrol | 43 / 66 | 43 / 66 | **VERIFIED** |
| radicalopenmcpplatform | 124 / 147 | 124 / 147 | **VERIFIED** |

The red column says "N WIRED" per repo; gateway/RADCA/OAP also carry NOT_RUN
cells (3/14/3) that belong in the work list (Sec. 3 Unit 3 says "bind or write"
for everything, so nothing is lost — but the red column under-reports).

### 1.3 The hub's red — "7 BEHAVIOR-PENDING + 50 unbound + 378 scenarios"

`python3 scripts/implementation_audit.py --root . --report --json red.json`
(Sec. 4's exact command; exit 1, as the red demands):

```
implementation-audit: 349 requirement(s), 767 scenario(s) — 23140 named test(s), 28 evidence-only implementation(s)
  TEST-MISSING: 51        (50 "names no verification" + 1 "collects no tests")
  SCENARIO-UNBOUND: 378
  EVIDENCE-ONLY: 28
```

| Claim | Measured | Verdict |
|---|---|---|
| 378 scenarios | 378 exactly | **VERIFIED** |
| 50 unbound | 50 "names no verification" (the 51st TEST-MISSING is agent-procedure-01, "collects no tests") | **VERIFIED** (with the 51st noted) |
| 7 BEHAVIOR-PENDING | the audit reports 28 EVIDENCE-ONLY (no class split); the class split lives in the classification doc: 20 DOC/RECORD + 7 BEHAVIOR-PENDING (the boundary family) | **VERIFIED** against the classification doc; the audit's raw count is 28 (see Sec. 4.1 — the doc predates agent-procedure-01's publication as evidence-only) |

### 1.4 "The fleet's 136 EVIDENCE-ONLY classifications pending"

Per-repo `implementation_audit.py --json` runs (current code):
gateway 3, RADCA 16, AGT 8, OAP 0, mc 8, openmcp 74 → **fleet 109**.
Plus the hub's 27 at measurement time = **136**. This matches the `1e5ef06`
commit message's per-repo table exactly (hub 27; RADCA 16; AGT 8; mc 8;
OAP 0; gateway 3; openmcp 74). **VERIFIED** — with the note that the hub is
now 28 (agent-procedure-01), so the pending total is 137 today.

---

## 2. The commands (Sec. 4) — all run, all work

| # | Command | Result | Verdict |
|---|---|---|---|
| 1 | `implementation_audit.py --root . --report --json red.json` | runs; exit 1 (red present — correct); 349/767/51/378/28 as above | **WORKS** |
| 2 | `bind_verifications.py --root . --report` | 311 — 299/12/0; 1086 bindings | **WORKS** |
| 2b | `bind_verifications.py --root . --write` | rewrites **one** cell: `agent-procedure-01` (see 2.1) | **WORKS** (with a finding) |
| 3 | `regenerate_openspec.py --root .` | exit 0: 28 entries re-pinned, acceptance re-sealed (28 verified), proof ledger rebuilt, index written, checksums generated; trailing gates OK; names the manual steps | **WORKS** |
| 4 | `seal-gap-acceptance.py --root . --verifier audit-agent` | standalone: **REFUSED** — `agent-procedure-01: sha256 drift (docs/OPEN-SPEC-WORK-PROCEDURE.md)`, exit 1, nothing written. After the ceremony's re-pin: ACCEPTED — 28 entries | **WORKS** (the refusal is the staleness anchor, verified in production) |
| 5 | `openspec_proof_gate.py --root . --check` | OK — "316/343 requirements proven … 316 source-marked, 27 gap-manifest-bound … OK — every requirement is BOUND … NOTE: this is a binding certificate, not a completion certificate" | **WORKS** |
| 5b | `openspec_proof_gate.py --root . --gaps --report` | **pre-ceremony: 27 implemented + 1 DRIFT** (agent-procedure-01 — the manifest entry pins pre-`1611f69` bytes of the procedure doc). Post-ceremony: 28/28 | **WORKS** (the pre-ceremony DRIFT is a head finding, Sec. 5.2) |
| 6 | `spec_state_gate.py --repo .` | OK — "HEAD^..HEAD reconciled (1 commit)" | **WORKS** (range caveat, Sec. 5.4) |
| 7 | `spec_index.py --check` | OK — INDEX.md matches the generator | **WORKS** |
| 8 | `gen-checksums.py verify` | **FAILS at the head**: "scripts/regenerate_openspec.py: shipped script missing from manifest" (exit 1). Green only after running command 3 | **WORKS — but RED at the claimed head** (Sec. 5.1) |

### 2.1 The binder's `--write` overwrites a hand-crafted cell

The one cell the binder rewrites is `agent-procedure-01`
(`openspec/specs/gate-execution-contract/spec.md`):

- committed (hand-crafted at c3d5fe8): impl `docs/OPEN-SPEC-WORK-PROCEDURE.md`,
  `AGENTS.md`; verification `docs/OPEN-SPEC-WORK-PROCEDURE.md` — the
  DOC-DELIVERABLE cell the CHANGELOG describes.
- binder output: impl `scripts/regenerate_openspec.py` (the marker-carrying
  source), verification = 4 `fleet-manager/tests/test_*.py` files bound by
  the weak scenario-words signal.

Two facts: (a) the committed cell was never the binder's output — the binder
was not re-run with `--write` after the procedure was published (procedure
Sec. 9b: "the surface is either regenerated as one or left honest about what was
not"); (b) the binder's replacement claims EXERCISED via weak word-matching
for a requirement the audit says "collects no tests". Both states are
defensible readings of Sec. 2's binding rule; the drift between committed cell
and binder output is not.

### 2.2 The receipt (Sec. 6)

- `infra-info/openspec-proof-realization-program.md` exists; its "receipt
  round (2026-12-10) — final heads" table records the **v1.6.x wave** heads
  (hub `546f6215`/v1.6.2, gateway `1db36678`, …). The receipts are real but
  they are the *previous* wave's — there is no receipt round recorded for
  the honesty wave / v1.8.x / the handoff head. **VERIFIED (exists) /
  CANNOT-VERIFY (receipts at the current heads)** — and CI says why that
  matters (Sec. 5.5).
- `python3 /home/user001/.cache/tmp/opencode/gate-census.py` exists and runs
  (24 gates, real tree + empty tree). Result in Sec. 5.3.

---

## 3. The ten rules (procedure Sec. 1–Sec. 10 + handoff Sec. 5) — mechanics verified

| Rule | Mechanism found | Verdict |
|---|---|---|
| **1. Green = binding certificate** | `openspec_proof_gate.py --check`'s OK line literally says "BOUND … a binding certificate, not a completion certificate — implementation_audit.py checks whether the work is demonstrated" (line 463-467). The gate's three checks: entry binds sha256 (F5), not circular (F3), artifact names the id (F8) — all read in code and exercised | **TRUE** |
| **2. Closure states earned** | `bind_verifications.py::bind()` implements exactly the three signals Sec. 2 names: requirement id in test text (strong), implementation-module stem (test-of-module), ≥3 scenario words (weak); WIRED/NOT_RUN fallbacks match the table. **Caveat:** the weak signal is loose — all 7 boundary EXERCISED cells bind on it (Sec. 4.2) | **TRUE as written; weak in practice** |
| **3. State change + ledger row = ONE diff** | `spec_state_gate.py` enforces: changed-cell ⇄ added-row pairing (either side alone fails), commit-pair resolution + ancestry, marker/gap-artifact window, sealed bundle for terminal rows, append-only, terminal-status ratchet. Probed: full-range run produces the pairing violations when rows and cells disagree (Sec. 5.4); default HEAD^..HEAD run is green | **TRUE** (range-local — see Sec. 5.4) |
| **4. Acceptance is the audit role's; staleness anchor** | Read `seal-gap-acceptance.py` + `hub/coherence/verification.py` + `check_acceptance`. **Three probes run:** (1) `transition(claim, VERIFIED)` without `_independent` raises "an actor cannot certify itself" — the ladder refuses self-certification; (2) mutating one manifest feature voids the claim ("acceptance claim is stale"); (3) editing the sealed claim while the manifest keeps the old digest → "acceptance claim digest drift". Plus the live refusal (Sec. 2 #4). **Caveats:** the seal script's independence is a closure it supplies itself (`audit_verifier` returns `True`); the audit-role boundary is the `--verifier` CLI label — conventional, not enforced (the procedure admits this: "on a 100%-agent-run platform that claim … is the truth check"). And the default observation hard-codes "the proof gate --check was run green against this manifest" — the script never runs it (true only when invoked via `regenerate_openspec.py`, whose order seals → builds → checks) | **TRUE mechanically; independence is conventional** |
| **5. Zero inputs never green; enforcement never depends on the reporter** | `gate_report.report()`: `checked <= 0` → forced NOT_RUN, exit 3 — probed live (`--result OK --checked 0` → NOT_RUN/3). Census: **all 24 gates refuse green on an empty tree** (zero vacuous greens). The Node gates degrade gracefully ("gate-report: unavailable … the verdict stands" — observed live in the census). **Caveat:** all 28 `scripts/lane/*.sh` end `python3 gate_report.py …; exit $?` — the lane's exit code *is* the reporter's; a missing/crashing top-level reporter replaces the gate's verdict at lane level (the 1.7.1 fix covered the fixture-internal reporter, not the lane tail) | **TRUE for the report + the vacuity rule; the lane tail still lets the reporter's exit stand in** |
| **6. Registry is per-repo** | `failure_registry_check.py` resolves every 7–40-hex `fix_commit` via `git cat-file -t` **in the owning repo** (rel-fixcommit-01); registry = 131 lines, gate green (census) | **TRUE** |
| **7. Green = binding cert; completion = implementation_audit** | Same as rule 1; the audit's four levels (L1–L4) read in code and exercised | **TRUE** |
| **8. The record is part of the fix** | `log_failure.py` (append-entry shape, comma-split normalization, gameplay-crash evidence gate) + `failure_registry_check.py` (fix SHA + affected paths validated against THIS tree) — mechanism present, gate green | **TRUE** |
| **9. Pin bump carries the ledger rebuild** | The pin surfaces carry markers: `.github/workflows/ci.yml`, `release.yml`, `fleet-app-enroll.yml` headers carry `# spec:` markers; templates carry markers too. The rebuild tooling exists (`regenerate_openspec.py` steps 1–5) | **TRUE (markers present; the lesson is historical)** |
| **9b. Regeneration is ONE command** | `regenerate_openspec.py` run end-to-end (Sec. 2 #3): re-pin → re-seal → ledger → index → checksums → gates; exit 0; names the manual judgments. **It would have caught the head's own checksum red** — the writer committed it at `1611f69` without running it (command 8 failed at that very head) | **TRUE as a tool; unexercised by its own author** |
| **10. The four gates** | Process rule; this review is an instance. The procedure's Sec. 10 text matches AGENTS.md's | **TRUE** |

AGENTS.md's pointer section ("The OpenSpec work procedure", line 280) exists
and matches the procedure document's ten rules. **VERIFIED.**

---

## 4. The classification exemplar (`openspec/evidence/hub-evidence-only-classification.md`)

### 4.1 The count: 27 vs 28

The doc claims 27 verdicts (20 DOC/RECORD + 7 BEHAVIOR-PENDING). The audit
flags **28** evidence-only implementations. The 28th is
`gate-execution-contract/agent-procedure-01` — the procedure document itself,
published the same day (CHANGELOG: "DOC-DELIVERABLE — the document IS the
product"). It is absent from the doc's tables. **DISAGREES (off by one — the
doc predates its own subject becoming evidence-only; the class is known from
the CHANGELOG but the exemplar was not updated).**

### 4.2 Spot-checks against the requirements' contracts

- `glf-oi-001..003` — "records a bounded owner decision" / deferral
  statements: the requirement IS the record. RECORD-DELIVERABLE **sound**.
- `spec-state-13/14` — "SHALL receive a stable reconciliation ID and a
  separate disposition record" / still-open carries owner+successor: record
  contract. **Sound.**
- `fleet-app-10/11` — "the enrollment verification record SHALL map…" /
  "terminal evidence record SHALL reference a bundle … and a signed
  attestation": record contracts (11 references sealed bundles — still
  record-shaped). **Sound.**
- `doc-readiness-01/02`, `gate-readiness-01` — assessment records, and they
  live in an **active change package** (`openspec/changes/audit-aiggp-future-
  readiness/specs/business-readiness/`), not published specs — part of why
  the audit sees 349 requirements where the proof gate sees 343. **Sound.**
- `ci-consumer-qual-01..04` — the closest call. 02/03/04 are phrased as
  verifier/enforcement behavior ("SHALL match …", "requires its declared
  checks and rejects a failing candidate"). The cited artifact
  (`consumer-delivery-qualification.md`) is a real qualification record that
  maps each requirement to the enforcing CI mechanism (merge-gate chain,
  promotion gate refusal, pin gates). Defensible as RECORD-DELIVERABLE —
  the qualification procedure's product is the record — but 03 in particular
  is one bad faith reading from BEHAVIOR-PENDING. **Sound-with-note.**
- `release-main-coverage-01` ("owner-approved version and changelog entry")
  and `drift-setup-note-01` ("records the required location and pin") —
  record/doc contracts. **Sound.**
- **The boundary family (coh-consumer-evidence-01..07) — the doc's central
  claim: "The behavior lives in hub/coherence/* — UNBOUND (no `spec:`
  markers, no tests named)."** Verified two ways:
  - `grep -rn "coh-consumer-evidence" hub/ scripts/ tests/ fleet-manager/
    actions/` → **zero hits** (no markers, no test references).
  - The behavior does exist: `hub/coherence/consumer_policy.py` (PASS-only
    promotion, central-policy advisory acceptance, upstream-record rejection
    — req 01/03 territory), `evidence.py` (redaction/minimization — req 06),
    `context.py` (trusted tenant/tool context — req 04), `result.py`
    (subject binding — req 02). The modules carry *other* families' markers
    (coh-int-03/04, coh-ev-02/03/06, coh-ctx-*, coh-rt-*), none of this
    family's. **The doc's scoping claim is TRUE.**
  - **But the closure table disagrees with the doc:** all 7 cells read
    **EXERCISED** with named tests, the ledger carries 7 OPEN→EXERCISED rows
    (landed `17ee0d3`), and sealed bundles exist
    (`openspec/evidence/coh-consumer-evidence-0N/{closure,tests,evidence-manifest}.json`)
    whose `closure.json` asserts "The bound tests ran green at the audit
    base" and whose `tests.json` records `passed` for every named test —
    hand-written JSON with no run receipt behind it. The doc's own closing
    line — "no BEHAVIOR-PENDING item is claimed EXERCISED" — is **false
    against the tree**: they are all claimed EXERCISED.
  - I reproduced the binder's resolution for all 7: every binding is the
    **weak WORDS signal** (≥3 shared scenario words; no id hits, no module
    stems — the impl claim is a .md). Example: `coh-consumer-evidence-01`
    binds `tests/test_bundle_size_check.mjs` (a bundle-size test) on the
    words {check, consumer, effect}. Procedure Sec. 2 technically admits
    scenario-word binding, so the cells are not *rule-breaking* — but the
    writer's own classification says the family has no named tests. **One of
    the two artifacts is wrong, and the audit cannot tell which from the
    tree alone: the cells (EXERCISED via words) or the doc (BEHAVIOR-PENDING,
    no tests). The handoff repeats the doc's side in Sec. 3 Unit 1 while Sec. 2's red
    column and the closure table repeat the cells' side.**

**Exemplar verdict:** 26 of 27 classifications sound (one noted), the count
is off by one, and the BEHAVIOR-PENDING section contradicts the closure table
it sits beside.

---

## 5. The work list (Sec. 3) and what the audit found around it

### 5.1 Unit 1 — the boundary family: really the next unit?

**Yes, with two corrections.** It is the only BEHAVIOR-PENDING family (7
requirements, behavior-shaped, code present, markers/tests absent — all
verified above). But:

1. **The cells already read EXERCISED** (weak-bound, Sec. 4.2). Unit 1's
   instruction — "bind it … land the cell + the ledger row + the sealed
   bundle in ONE diff" — does not mention that the repair must follow the
   handoff's own rule 1/Sec. 5.1: **demote with rows, then re-promote with rows**
   (never rewrite main). The work list omits the demote leg.
2. The named tests in the current cells are word-bindings; writing the real
   behavioral controls (Unit 1's actual work) will change the Verification
   cells — again a state change carrying rows.

### 5.2 The gate state at the claimed head — the handoff never says it

The handoff's Sec. 2 row for the hub says nothing about the gates at `1611f69`/
`1cbe4d5`. Measured (census + individual runs, pre-ceremony):

- **`gen-checksums.py verify` RED** — `scripts/regenerate_openspec.py`
  missing from CHECKSUMS.sha256 (committed at `1611f69` without the checksum
  generate; procedure Sec. 9b's own tool, never run by its author). Confirmed by
  CI (failing step "Release checksums").
- **`openspec_proof_gate --gaps` RED** — agent-procedure-01 entry DRIFT
  (`--check` masks it: the requirement is proven by `regenerate_openspec.py`'s
  own marker, so the drift never surfaces in the main gate).
- **`check_boundary.py` RED** — `scripts/lane/fleet-contract-tests.sh:9`:
  open-core references `fleet-manager/` (direction violation). Same failure
  in CI.
- **`check_charset.py` RED — the handoff artifacts themselves**: 8 non-ASCII
  `Sec.` occurrences in `docs/HANDOFF-2026-12-10.md` (3),
  `docs/OPEN-SPEC-WORK-PROCEDURE.md` (1),
  `openspec/evidence/hub-evidence-only-classification.md` (1),
  `scripts/regenerate_openspec.py` (2). The documents that mandate "never
  report a green you did not measure" fail the charset gate at the head.
- **`check_exec_bits.py` RED** — `scripts/lane/verdict-summary.sh` committed
  `100644` (since `6bc828c`, v1.7.1).
- **`check_manifest_join.py` RED** — `test_gate_report` declared in the
  test-suite-floor join but not wired.
- **secret scan RED** — 3 findings without disposition: the sealed
  `openspec/evidence/gate-report-0{1,2,3}/closure.json` bundles (v1.7.0,
  `fc1bf5e`). Confirmed by CI's range scan.
- **`spec_gap_scan.py` / `spec_id_inventory.py` crash (exit 2)** on the hub —
  the former expects the game-framework layout; the latter dies on
  `ERROR: 'name'`.
- The census (24 gates): **every gate refuses green on an empty tree** (the
  vacuity rule holds fleet-wide); 5 gates' reports bind no sha256 (pattern,
  semantic, secret, gap scan, id inventory).

### 5.3 CI at the handoff head (gh run list — the head was pushed)

At `1cbe4d5`: **CI = failure** (6 failed steps), **Release Coverage =
failure** ("HEAD 1cbe4d5… is not release v1.8.1 (c3d5fe8…)" — the doc push
cut no version), Spec State = success, Open-item gates = success. The failed
steps: Package boundary; Release checksums; Secret scan (range); mutation
batteries (survivors, e.g. "SURVIVED N1: raw compare + a verbatim stub —
they mask each other"); pytest suite; corruption-review inputs.

**8 of the pytest failures reproduce locally** (run here):
`test_auth_selection_readback` ×4 (the gate-script promotion moved the
resolvers into `scripts/lane/*.sh`, but the step-extraction test executes the
workflow step with `cwd=tmp_path` and a bare PATH → `bash:
scripts/lane/credentialed-clone.sh: No such file or directory`, exit 127 —
a real regression from the v1.7.1 promotion wave),
`test_fw_guards::TestExecBitCheck::test_real_tree_passes` (the missing
verdict-summary.sh exec bit), `test_mutation_harness::test_every_battery_runs_
in_the_suite`, `test_mon_session_rule_qualification` (skip-notice),
`test_fleet_app_enroll` (private-key env assertion). The two
`test_coherence_image_identity` failures are CI-environment (image fetch).

**The ratchet never ran.** The completion-audit step (ci.yml:248) was
**skipped** — the Release-checksums failure at ci.yml:144 in the same job
short-circuited it. Had it run it would have failed: red today = 51 + 378 =
**429 > BASELINE=286**. And 286 is not reproducible from any measured state:
at `1e5ef06` (where the baseline was committed, old auditor code) the count
was **927**; at `2d78394` (the auditor fix) **428**; at HEAD **429**. The
baseline was set from a measurement no committed tree produces. The ratchet
is currently both miscalibrated and masked.

### 5.4 The spec-state gate is range-local

Default `HEAD^..HEAD`: OK. Full range `17ee0d3^..HEAD`: **82 violations** —
25 "row says WIRED but the cell reads EXERCISED at HEAD" (the demote/
re-promote pairs cancel across the range), 14 stale-bundle rejections (the
re-seal moved digests under earlier terminal rows, e.g. evc-07: row pins
`86c03a27…`, disk holds `a1212ef9…`), ~38 prior-state artifacts ("no closure
cell at base — must be OPEN"), 5 rows with no net state edit. This is largely
the gate's design (each row is checked against the range's NET state, so a
pair inside one range can never reconcile), but it means the handoff's
"commands that keep you honest" only reconcile **one commit at a time** —
full-range re-audit is red, and nothing in the handoff says so.

### 5.5 Smaller gaps

- Requirement-count disagreement across the three tools, unremarked:
  audit 349 (published + active change packages), proof gate 343 (dict
  dedupe), binder 311 (published, closure-bearing). Three "requirements"
  numbers for one tree.
- The fleet's NOT_RUN cells (3/14/3) omitted from Sec. 2's red column (Sec. 1.2).
- Unit 3's "the fleet's **274** + 136": the fleet WIRED total measured today
  is **374** (12+120+6+23+66+147) — and the handoff's own Sec. 2 table sums to
  374. "274" is the `cc9781e`-era number ("the residual (12 hub + 274
  fleet)"), stale by the fleet demotions. **DISAGREES** (internal: Sec. 3 vs Sec. 2).
- The sealed bundles' `tests.json` `passed` records are typed JSON with no
  execution receipt — "the tests ran green at the recorded base" is asserted
  by the bundle, not demonstrated by it. The spec-state gate validates the
  bundle's digests and the presence of `passed` records, never a run.
- Sec. 5's rule 2 (archive re-basing) and rule 3 (pin bumps) are historical
  lessons; the mechanics they describe exist (`.gitattributes` archive rules,
  marker-carrying pin files) — spot-verified, not re-litigated.

---

## 6. Verdict

### Honesty score

**Good, not clean — roughly 7.5/10.** The handoff's *measured* claims are
honest: all 8 fleet heads, both releases, all six fleet EXERCISED/WIRED
pairs, the 378 scenarios, the 50 unbound, the 136 evidence-only, the
boundary family's marker/test absence — every one reproduces first-hand, and
every Sec. 4 command works. The ten rules are mechanically true of the gates
(probed, not just read). What drags the score:

1. **The headline hub number is transcribed, not measured** (324/28 vs
   299/12 — matching no committed tree; the fleet columns beside it were
   measured). The one number an inheriting agent will plan against.
2. **The gates were not run at the head being handed off** — checksums,
   boundary, charset (by the handoff's own documents), exec-bits,
   manifest-join, secret-scan, and the gap-manifest drift were all red at
   `1cbe4d5`, CI included 6 failed steps + a red Release Coverage, and the
   completion-audit ratchet was skipped *and* miscalibrated (286 vs 429).
3. **The boundary family is described two contradictory ways** in the same
   package of artifacts: EXERCISED cells + ledger rows + sealed bundles on
   one side, "no named tests / BEHAVIOR-PENDING / not claimed EXERCISED" on
   the other — and the handoff ships both without acknowledging the
   contradiction.

### Disagreements (the fix list)

| # | Where | Claim | Measured | Fix |
|---|---|---|---|---|
| D1 | Sec. 2 hub row | 324 EXERCISED / 28 WIRED | 299 / 12 at the claimed head (285/25 at 51344d2) | re-measure; correct Sec. 2 + CHANGELOG 1.8.0 prose |
| D2 | Sec. 3 Unit 3 | "the fleet's 274" | 374 (and Sec. 2's own table sums to 374) | correct to 374 |
| D3 | Sec. 4 cmd 8 | `gen-checksums verify` presented as a working gate | RED at the head (regenerate_openspec.py unmanifested) | run the ceremony / `generate` + commit (done in this audit — see below) |
| D4 | classification doc | "27 verdicts" | 28 evidence-only (agent-procedure-01 missing) | add the 28th row (DOC-DELIVERABLE) |
| D5 | classification doc vs closure table | "no BEHAVIOR-PENDING item is claimed EXERCISED" | all 7 boundary cells ARE EXERCISED (weak-word-bound, rows + bundles landed) | pick one truth: demote the 7 cells with rows (rule 1's pair), or re-state the doc |
| D6 | Sec. 2 red column | "N WIRED" per fleet repo | + 3/14/3 NOT_RUN (gateway/RADCA/OAP) | add the NOT_RUN cells |
| D7 | Sec. 5 ratchet (ci.yml) | "the red may shrink, never grow" | BASELINE=286 unreproducible; red = 429 at head; step skipped in CI | recalibrate from a measured head; fix the skip masking |
| D8 | Sec. 6 receipts | receipts "at the wave heads" | infra-info records the v1.6.x wave heads only | record the honesty-wave heads (or stop implying current receipts) |
| D9 | Sec. 2 hub head | `1611f695` | `1cbe4d5` (its own commit) | cosmetic; name the head or say "at writing" |

### Gaps found (not claimed wrong, but found)

- **G1 — spec-state gate is range-local:** full-range re-run = 82 violations
  (pair-cancellation + stale digests under re-sealed bundles). The honest
  statement is "reconciled per push", never "reconciled".
- **G2 — the seal's observation hard-codes "the proof gate --check was run
  green"** without running it; true only via `regenerate_openspec.py`'s
  ordering. The staleness anchor keys on manifest changes, not artifact
  changes — an artifact drift invisible to the manifest stays "accepted"
  (agent-procedure-01 proved exactly this until re-pinned).
- **G3 — audit-role independence is a CLI label** (`--verifier`), and the
  seal script supplies its own always-true verifier. The ladder refuses
  naive self-certification (probed), but a writer running the tool with
  `--verifier audit-agent` satisfies it mechanically. Acknowledged in
  principle by the procedure; worth stating in the handoff.
- **G4 — lane tails:** 28 lane scripts `exit $?` after the reporter — the
  reporter's exit code *is* the lane's verdict at top level (the Node gates
  degrade gracefully; the lanes have no such guard).
- **G5 — Unit 1 omits the demote leg** (the cells are EXERCISED today; the
  repair is a pair, per the handoff's own rule 1).
- **G6 — three requirement totals** (349/343/311) across the three tools
  with no reconciliation note.
- **G7 — bundle `passed` records are typed JSON**, never execution receipts.
- **G8 — 5 census gates bind no sha256** in their report line; gap-scan and
  id-inventory crash on the hub (exit 2).

### The audit's own footprint (left for the lead)

Write-mode runs left the hub dirty in 5 files (nothing committed — the
commit is the lead's):

```
 M .guardrails/gap-acceptance.claim.json   (re-sealed: 28 entries, fresh digest)
 M .guardrails/gap-features.json           (re-pin: agent-procedure-01 entry)
 M .guardrails/openspec-proof-ledger.json  (rebuilt)
 M CHECKSUMS.sha256                        (regenerate_openspec.py now manifested)
 M openspec/specs/gate-execution-contract/spec.md  (binder --write: the agent-procedure-01 cell)
```

Post-ceremony state: proof gate OK (27→28 gap-bound), `--gaps` 28/28,
checksums OK, spec-state OK (HEAD^..HEAD), index OK. The binder's rewritten
cell (D/Sec. 2.1) is the lead's judgment call: keep the binder's output, or
restore the hand-crafted DOC-DELIVERABLE cell and teach the binder to respect
document-side implementations.

**The handoff's own test — "never report a check as passed when it failed,
was skipped, or was never run"** — is the right lens on this review: the
writer measured the fleet and the red honestly, reported the hub's headline
from the CHANGELOG instead of the tree, and handed off a head whose CI was
red on six steps with the ratchet skipped behind a checksum failure. The
document is honest about the *debt*; it is not honest about the *gates at its
own head* — and the procedure it ships is the very document that says a gate
never reported green is worse than one never run.

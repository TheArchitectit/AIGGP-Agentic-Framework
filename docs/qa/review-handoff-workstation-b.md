# Review -- HANDOFF-2026-12-10 (independent audit role, workstation-b)

**Role:** AUDIT (independent session; not the writer).
**Reviewed at:** `1cbe4d5` (main), VERSION 1.8.1, tag `v1.8.1` at `c3d5fe8`.
**Method:** every claim re-measured first-hand. All eight Sec. 4 commands run;
the ten rules' mechanics probed (one-diff pairing in both directions, the
staleness anchor, zero-input refusal on empty trees); the exemplar checked
against the requirement contracts and the gap-manifest artifacts; a 24-gate
census run on the real tree and on an empty tree; the six fleet repos read
via the hub's own audit/binder tooling. The fleet was read-only.
**Relationship to the workstation-a review:** `docs/qa/review-handoff-workstation-a.md`
(untracked, arrived on this clone at 23:23) is a second independent audit of
the same handoff. This audit's headline findings (the hub proof counts, the
274 typo, the 27-vs-28 gap, the boundary-family contradiction, the checksums
red, the head) converged from first-hand evidence BEFORE that review was
read; the convergence is noted per section and neither review is used as
evidence for the other.
**Closing note:** the lead committed `ecb5b19` ("fix(handoff): the audit's
D1-D9 fix list + the audit footprint") at 23:43, mid-close of this audit.
The post-audit state is measured in Sec. 8. The handoff document itself was
NOT revised by that commit -- the fixes landed tree-side.

Verdicts: **VERIFIED / DISAGREES / CANNOT-VERIFY**, per claim.

---

## 1. The claims (handoff Sec. 2 -- the fleet at handoff)

### 1.1 The heads and releases -- VERIFIED (one cosmetic disagreement)

| Repo | Claimed head | Measured | Verdict |
|---|---|---|---|
| hub | `1611f695` | `1cbe4d5` | DISAGREES (cosmetic) |
| rad-gateway | `2e8b20c6` | `2e8b20c6` | VERIFIED |
| R.A.D.1.C.A.1 | `8af45cd7` | `8af45cd7` | VERIFIED |
| agent-guardrails-template | `333bb35` | `333bb35` | VERIFIED |
| openagentplatform | `cb6ddd9` | `cb6ddd9` | VERIFIED |
| missioncontrol | `b6180143` | `b6180143` | VERIFIED |
| radicalopenmcpplatform | `ad17fa4` | `ad17fa4` | VERIFIED |
| infra-info | `bb2b56e` | `bb2b56e` | VERIFIED |

The hub's claimed head is HEAD~1: `1611f695` is the regenerate commit, and
the handoff naming it is its own commit (`1cbe4d5`). Structurally
unavoidable (a document cannot name its own hash) -- but the handoff never
says "at writing", so the row reads as wrong. Cosmetic.

Releases: `v1.8.1` exists at `c3d5fe8` (three commits behind the head:
`c3d5fe8 -> 351e055 -> 1611f69 -> 1cbe4d5`); the version-truth gate is OK
at the head ("VERSION 1.8.1 == newest tag v1.8.1, 74 tag(s) all documented
in CHANGELOG.md"). AGT's `v3.8.27` tag sits one commit behind `333bb35`.
VERIFIED with the behind-head notes.

### 1.2 The hub proof counts -- DISAGREES (the substantive one)

Claim: **324 EXERCISED / 28 WIRED**. Measured at the head, by the hub's own
binder (Sec. 4 command 2):

```
bind-verifications: 311 requirement(s) -- 299 EXERCISED (tests bound),
12 WIRED (implementation only), 0 NOT_RUN (nothing backs them);
1086 test binding(s)
```

The closure-table cells agree with the binder (299/12, parsed through
`spec_discovery._requirement_blocks` -- the naive table regex over-counts;
numbered tables elsewhere false-match). **299/12, not 324/28.**

Provenance of 324/28 -- a collage, and not reproducible from any recorded
tree state:

- `324/28` is the `51344d2` commit message's figure ("hub 324/28 ...
  1,075 hub + 331 fleet bindings"). Re-measured in a worktree AT `51344d2`:
  the binder reports **284 EXERCISED / 26 WIRED / 0 NOT_RUN, 939 bindings**,
  and the cells at that commit hold **310 rows (285/25)**. Even the source
  message does not reproduce against its own tree.
- The id-markers in published specs never exceeded 314 across the whole
  wave; 352/324 requirement sets never existed in any committed state.
- `cc9781e` took WIRED from 28 down to 12 (the demotion wave), so the "28"
  is pre-`cc9781e` while the "324" rides along with it.

The handoff took its hub headline from the CHANGELOG/commit-message prose
instead of the tree -- the exact failure mode procedure Sec. 1 names ("the
green is a binding certificate": measure the tree, not the record).

### 1.3 The hub's red -- DISAGREES (minor: 50 vs 51)

Claim: "7 BEHAVIOR-PENDING + 50 unbound + 378 scenarios". Measured at the
head (`implementation_audit.py --root .`, 457 findings over 349 requirement
blocks = 343 unique ids + 6 cross-checked dup blocks from active-change
deltas):

| Kind | Claimed | Measured |
|---|---|---|
| BEHAVIOR-PENDING | 7 | 7 (the classification doc's count; the audit's lens is EVIDENCE-ONLY) |
| TEST-MISSING ("unbound") | 50 | **51** |
| SCENARIO-UNBOUND | 378 | 378 ok |
| EVIDENCE-ONLY | (implied 27) | **28** |

The 51st TEST-MISSING and the 28th EVIDENCE-ONLY are the same requirement:
`gate-execution-contract/agent-procedure-01` -- "the named verification
collects no tests: docs/OPEN-SPEC-WORK-PROCEDURE.md" and "the implementation
is prose/record, not code: docs/OPEN-SPEC-WORK-PROCEDURE.md". It entered the
red when the procedure was PUBLISHED at `c3d5fe8` (the delta landed at
`b74194a`; the cell went EXERCISED citing the doc as its verification). The
50/27 figures come from `2d78394`, pre-publication. The classification doc
(351e055) was written AFTER the publication, so its "27" was already off by
one at the moment of writing (Sec. 4.1 below).

### 1.4 The fleet's closure cells -- VERIFIED (six for six; the red column is incomplete)

Cells parsed per repo (requirement blocks x state cells), compared to the
handoff's Proof column:

| Repo | Claimed | Measured cells | Audit (TM/SU/EO) | Verdict |
|---|---|---|---|---|
| rad-gateway | 84 / 12 | 84 / 12 (+3 NOT_RUN) | 15 / 82 / 3 | VERIFIED |
| R.A.D.1.C.A.1 | 15 / 120 | 15 / 120 (+14 NOT_RUN) | 149 / 0 / 16 | VERIFIED |
| agent-guardrails-template | 5 / 6 | 5 / 6 | 6 / 17 / 8 | VERIFIED |
| openagentplatform | 13 / 23 | 13 / 23 (+3 NOT_RUN) | 38 / 19 / 0 | VERIFIED |
| missioncontrol | 43 / 66 | 43 / 66 | 66 / 83 / 8 | VERIFIED |
| radicalopenmcpplatform | 124 / 147 | 124 / 147 | 71 / 17 / 74 | VERIFIED |

Cross-check, RADCA re-bound through the hub's binder at its head: "149
requirement(s) -- 15 EXERCISED (tests bound), 120 WIRED (implementation
only), 14 NOT_RUN (nothing backs them); 15 test binding(s)" -- exact match
to the cells. Note the corpus split: the audit's RADCA corpus held **0 test
files** (hence 149/149 TEST-MISSING) while the binder bound 15 -- the two
tools discover different corpora; the handoff reports neither discrepancy.

The red column ("N WIRED" per repo) omits the **20 NOT_RUN cells**
(3 gateway + 14 RADCA + 3 OAP) -- NOT_RUN is the state the handoff's own
Sec. 1 table defines ("nothing backs it"), and it is absent from the handoff
except implicitly.

### 1.5 "The fleet's 136 EVIDENCE-ONLY classifications pending" -- DISAGREES

Measured at the head, EVIDENCE-ONLY findings: hub 28 + gateway 3 + RADCA 16
+ AGT 8 + OAP 0 + mc 8 + openmcp 74 = **137 fleet-wide, 109 pending** (the
hub's 28 are classified by the exemplar; the fleet's 109 are not).

The 136 is the `1e5ef06` fleet-wide total (hub 27 + non-hub 109) -- correct
at that commit, stale at the handoff (hub grew to 28 with agent-procedure-01,
and 27 of the 136 stopped being "pending" when the exemplar classified them
at `351e055`). Both readings miss: pending is 109, fleet-wide is 137.

---

## 2. The commands (handoff Sec. 4) -- all eight run

| # | Command | Result at `1cbe4d5` | Exit |
|---|---|---|---|
| 1 | `implementation_audit.py --root . --report --json red.json` | 311 reqs; 51 TM / 378 SU / 28 EO | 1 (the red) |
| 2 | `bind_verifications.py --root . --report` | 299/12/0, 1086 bindings | 1 |
| 3 | `regenerate_openspec.py --root .` | `--check` exit 0; full run exit 0 -- re-pin 28, re-seal, ledger, index, checksums; **repairs both reds below**; tree restored | 0 |
| 4 | `seal-gap-acceptance.py --root . --verifier audit-agent` | **REFUSED**: "agent-procedure-01: sha256 drift (docs/OPEN-SPEC-WORK-PROCEDURE.md)" | 1 |
| 5 | `openspec_proof_gate.py --root . --check` | OK -- 316 source-marked + 27 gap-bound = 343; "a binding certificate, not a completion certificate" note present | 0 |
| 6 | `spec_state_gate.py --repo .` | OK | 0 |
| 7 | `spec_index.py --check` | OK | 0 |
| 8 | `gen-checksums.py verify` | **FAIL**: "scripts/regenerate_openspec.py: shipped script missing from manifest" | 1 |

Two head-reds the handoff never records:

- **The checksums red (cmd 8).** `regenerate_openspec.py` first landed at
  `1611f69`, but the manifest was generated while the script was still
  untracked (`git ls-files` missed it); the commit carried the script AND
  the stale manifest. CI (`ci.yml:144`) runs `verify` -- red on every push.
  `1611f69`'s message ("28 entries re-bound, acceptance re-sealed ... gates
  accept") does not hold on its own diff; its CHECKSUMS diff was
  timestamp-only.
- **The seal refusal (cmd 4).** The gap-manifest entry for
  agent-procedure-01 pinned the pre-Sec. 9b bytes of the procedure doc; `1611f69`
  edited the doc (adding Sec. 9b) without re-pinning. The refusal is the
  staleness anchor working AS DESIGNED -- but the handoff presents the seal
  as a working command with no note that it refused at the head.

Both were proven repairable by command 3 (the full regenerate run fixed
both, exit 0) -- the handoff ships the cure in the same section and never
says the patient is sick. (Convergence: workstation-a D3.)

---

## 3. The ten rules -- the mechanics, probed

Procedure Sec. 1-10 + 9b; the handoff's Sec. 5 is a curated seven of them.
Each mechanic was probed, not read.

1. **Binding certificate** -- VERIFIED. The chain (id -> artifact -> sha256
   + the artifact names the id) holds: the proof gate's BOUND language, the
   ledger digests, and the exemplar's artifacts (28/28 name their ids,
   Sec. 4.3). The handoff's Sec. 1 states it; the tools enforce it.
2. **Earned states** -- VERIFIED, with the weakness named. The binder binds
   on the requirement's distinctive scenario words when no marker exists
   (source: "the scenario's distinctive words (the weak signal)"; the test
   is `sum(1 for w in set(words) if w in text) >= 3`). Three shared words
   over a large corpus is how the boundary family got false EXERCISED
   bindings (Sec. 4.4) -- the mechanism behind the D5 contradiction.
3. **One diff** -- VERIFIED both directions. The pairing probe over the wave
   ranges: `51344d2..cc9781e` -> "transition without authority";
   `cc9781e..f9c42ac` -> 13x "row with no state edit" + 13x stale-bundle
   digest; the repair ranges (`73892e1` R1, `3e4d3e1` R2) and the
   publication ranges pair clean. The handoff's "learned in three follow-up
   commits" is consistent with `f9c42ac`/`73892e1`/`3e4d3e1` but not pinned
   exactly -- CANNOT-VERIFY precise (minor).
4. **Classify every implementation claim** -- VERIFIED via the exemplar
   (Sec. 4): 27 verdicts, contracts spot-checked, artifacts checked; the
   self-classification gap (27 vs 28) and the D5 line are the two cracks.
5. **The acceptance is the audit role's** -- VERIFIED. The claim ladder
   (`transition(claim, VERIFIED, _independent=False)` raises "an actor
   cannot certify itself"; only `verify_independently` lifts it) and the
   staleness anchor were probed live: flipping one manifest entry's sha
   produced "acceptance claim is stale" + 27 unproven + exit 1; restored.
   Note: the seal tool hardcodes `actor="writer-agent"` and never compares
   `verifier_role` to `actor` -- independence is process-enforced, not
   mechanic-enforced.
6. **An archive move re-bases every path-pinned record** -- VERIFIED for
   four of six classes; **the fifth learning is in the tree right now**:
   - the gap manifest: 28/28 entries point at archive paths ok
   - `.gitattributes`: archive byte-identity rules present ok
   - the secret allowlist: ok -- the pre-archive rows carry `"scope":
     "history"` with their bound commit (they describe the old tree, by
     design); the current-tree rows use archive paths ok
   - the closure-table cells: ok (no pre-archive `changes/` paths in cells)
   - the test paths: PARTIAL -- `tests/fixtures/oap/oap_vectors.py` uses the
     archive path ok, but `tests/mutation_battery_oap_acceptance.py` and
     `scripts/spec_state_gate.py` still name pre-archive paths in docstrings
     (`changes/harden-oap-evidence-verification`,
     `changes/add-spec-state-ledger/design.md` -- both archived, both GONE)
   - **the sprint-plan links and the routing record: BROKEN.** 90 broken
     relative links across 52 files (sprint capability plans,
     `openspec/sprints/archive.md`, `docs/NEW_REPO_ONBOARDING.md`,
     `docs/AIGGP-FUTURE-READINESS.md`, the handoff docs). The 12-10 archive
     wave (`17ee0d3`) moved the change packages but the capability plans
     (last edited `70c8da8`, 11-27) were never re-based. The procedure's
     "learned four times ... do not learn it a fifth" -- the fifth is
     happening, and the handoff's own Sec. 5.2 lists this very class.
7. **The gate reports the same way** -- VERIFIED. `gate_report.py`'s uniform
   line (result, input count, SUBJECT + STANDARD sha256) rides every gate;
   zero-input refusal probed on an empty tree: the reporter forces NOT_RUN
   exit 3 even when the caller says OK, and proof/audit/binder/regenerate/
   spec-state all exit 3 on the empty tree (spec-state: 1 commit -> exit 2
   usage, 2 commits -> exit 3). BOUND language confirmed. Doc nit: procedure
   Sec. 7 and the `gate_report` docstring say `gate-report.py` (hyphen);
   the file is `gate_report.py`. AGENTS.md spells it right.
8. **The record is part of the fix** -- VERIFIED. `failure_registry_check.py`
   resolves every `fix_commit` against THIS repo (`git cat-file -t`). The
   per-repo rule's cost is on display: FAIL-c83c72c9 (fix `c6eaf843`, an AGT
   commit) relocated hub -> AGT at `9be5a08`, FAIL-8545c959 (fix `64073b58`,
   an OAP commit) relocated hub -> OAP at `4cd5084`; the hub registry no
   longer holds the AGT record.
9. **The pin bump carries the ledger rebuild** -- VERIFIED. rad-gateway's
   literal pin (`DEVGATE_SHA: 92ca02c6...`, ci.yml:62) rides a pin file
   whose line 1 is `# spec: gateway-text-02`; the bump `85b8ac93` ("the
   ledger rebuild -- the pin file carries source markers (the pin-bump
   drift)") rewrites the proof ledger in the same commit; the submodule
   gitlink matches the pin. Three DEVGATE_SHA changes in the file's history
   ("learned three times" -- consistent). AGT's reusable-workflow rotation
   (e9f49cf -> a445b55) carries its own relocated record.
10. **The four gates** -- VERIFIED (process). Writer-never-only-validator is
    structurally present (the seal's audit role, the independent audit, the
    lead's commit) but see rule 5: the tooling records the roles, it does
    not police them.
9b. **The regeneration is ONE command** -- VERIFIED with a tool gap.
    `regenerate_openspec.py` runs the ceremony (re-pin, re-seal, ledger,
    index, checksums) and its full run repaired both head-reds at exit 0.
    But its accept loop runs only proof + index while its docstring (and
    Sec. 9b) name five gates (index, catalog, spec-state, proof, checksums)
    -- the promise overstates the loop. And "never hand-regenerate the
    pieces" is violated by the fix wave itself (Sec. 8: checksums hand-run,
    index left stale).

**The census (24 gates x real + empty tree):** every gate refuses the empty
tree (no vacuous green anywhere -- rule 5 confirmed suite-wide). The real
tree at the head is red on eight: checksums (Sec. 2), charset, secret scan
(3 findings: the gate-report-01/02/03 closure.json files), boundary
(`scripts/lane/fleet-contract-tests.sh:9` references `fleet-manager/`),
exec bits (28 shebang'd files), manifest join (`test_gate_report` declared
but not wired), gap scan (exit 2 -- it assumes the game-repo scope), id
inventory (exit 2 -- `ERROR: 'name'` on the hub's specs). All except charset
predate the honesty wave (the gate-report publication round, same day); the
charset red is caused by **the wave's own artifacts** -- 8 non-ASCII U+00A7 (section-sign)
occurrences in the handoff, the procedure, the classification doc, and the
regenerate script. The handoff says the census "is the measurement
baseline" but records no baseline at its own head.

---

## 4. The classification exemplar

`openspec/evidence/hub-evidence-only-classification.md` (351e055) -- the 27
verdicts: 2 DOC + 18 RECORD + 7 BEHAVIOR-PENDING = 27, internally
consistent. Spot-checked against the contracts and the artifacts.

### 4.1 The count: 27 vs 28

The audit at the head flags **28** EVIDENCE-ONLY. The 28th is
agent-procedure-01 -- the rule-applier's own requirement, unclassified: its
cell cites the procedure doc as verification, the audit calls it prose, and
the doc never mentions it. It was already published (EXERCISED cell citing
the doc) at `c3d5fe8`, one commit BEFORE the classification doc. The "27"
was off by one at the moment of writing. (Convergence: workstation-a D4.)

### 4.2 The contracts -- all nine groups match their class

- `drift-setup-note-01`: "the workflow SHALL DOCUMENT ... and require a
  reviewed full commit" -- a doc requirement. DOC ok
- `release-main-coverage-01`: owner-approved version + changelog entry --
  a record. DOC/RECORD ok (the doc puts it in the DOC table; the record
  reading is equally defensible)
- `glf-oi-001..003`: owner decision / deferral statement / backup-restore
  statement -- decision records ok
- `spec-state-09..12`: enforcement / UNKNOWN-capability / external-owner /
  per-row dispositions -- disposition records ok
- `spec-state-13/14` (archive-task-disposition): reconciliation IDs +
  still-open owners -- task-disposition records ok
- `fleet-app-10/11`: the enrollment verification record + the terminal
  evidence record ok
- `doc-readiness-01/02`, `gate-readiness-01`: the business-readiness
  assessment ok
- `ci-consumer-qual-01..04`: qualification records (runner path, promotion
  receipts, check enforcement, readback) ok
- `coh-consumer-evidence-01..07`: evidence class, mandatory-effect
  invocation, classification, tenant/tool context, surface identification,
  redaction, acceptance tests -- BEHAVIOR. Correctly the red ok

### 4.3 The artifacts -- 28/28

Every gap-manifest `implementation.path` exists and names its requirement
id (checked mechanically, all 28 True), including the five evidence-record
bundles the fix wave would later seal. The "BOUND (the doc names the id)"
claims hold.

### 4.4 The D5 contradiction -- the boundary family

The doc's closing line: "**no BEHAVIOR-PENDING item is claimed
EXERCISED**." The closure table says otherwise -- all seven
`coh-consumer-evidence-01..07` cells are **EXERCISED** with named tests,
and they have been since `17ee0d3` (the v1.6.0 realization wave): the
ledger rows are OPEN -> EXERCISED, digest-bound, landed `17ee0d3e`; the
sealed bundles verify (01/04/07 spot-checked: "evidence-validate: OK --
bundle verified, claims consistent").

The line is true only under the AUDIT's lens (the audit says EVIDENCE-ONLY,
never EXERCISED) -- but the sentence says "claimed", and the table claims it.
The named tests are word-match false positives, verified four-for-four:

| Named test | Its actual markers | Mention of the family id |
|---|---|---|
| `test_contracts_consumer_controls_v1.py` | repo-003-01, repo-004-01, repo-004-04 | 0 |
| `test_coh_ctx_ev_qualification.py` | coh-ctx-*, coh-ev-* | 0 |
| `test_bundle_size_check.mjs` | (bundle-size gate) | 0 -- matched on "consumers never edit the submodule" |
| `stages-wiring.test.ts` | (stitcher stages) | 0 |

Zero `spec: coh-consumer-evidence-*` markers exist anywhere in the tree;
the behavior lives in `hub/coherence/*` (evidence.py, consumer_policy.py,
invoke.py, context.py -- consumer_policy.py carries coh-int-03/04, adjacent
markers, not the family's). So: the cells claim EXERCISED on bindings the
binder's weak signal manufactured, the classification doc calls the family
BEHAVIOR-PENDING with "no tests named" (nominally false -- tests ARE named,
they just don't bind), and rule 4 says a BEHAVIOR-PENDING cell must never
sit at EXERCISED. Three artifacts, three truths, one tree. (Convergence:
workstation-a D5 -- and the fix wave landed mid-close of this audit, Sec. 8.)

---

## 5. The work list (handoff Sec. 3)

**Unit 1 -- the boundary family: really next.** VERIFIED. It is the red with
the most machinery behind it: rule 4's named red, the D5 contradiction, 7
EVIDENCE-ONLY + 7 SCENARIO-UNBOUND audit findings, and the only fleet
requirement family whose implementation modules exist without markers. The
fix path the handoff names (marker + behavioral control + cell/row/bundle
in ONE diff + regenerate) is exactly procedure Sec. 3/4/9b. Two imprecisions:
"no named tests" (Sec. 4.4 -- tests are named, false-positive-bound) and the
implicit "demote or bind" is already half-decided by the doc's own
BEHAVIOR-PENDING verdict. At audit close a concurrent unit was executing it
(Sec. 8) -- the work list's first item was already in flight when the
handoff was written into the record.

**Unit 2 -- "the hub's 50 + 378".** VERIFIED with the correction: 51 (the
50th is agent-procedure-01, Sec. 1.3) + 378 exact. The bind-or-write /
one-control-per-scenario shape matches the audit's kinds.

**Unit 3 -- "the fleet's 274 + 136".** DISAGREES (two numbers):

- **274 is a typo for 374.** The per-repo WIRED sums: 12 + 120 + 6 + 23 +
  66 + 147 = 374 -- and the handoff's OWN Sec. 2 table sums to 374, three
  paragraphs above. The fleet's second-pass messages say "559 to 274"; the
  typo was copied into the handoff and contradicts the table it ships with.
- **136** -> 109 pending / 137 fleet-wide (Sec. 1.5).
- "RADCA (120) and openmcp (147) are the bulk": 267/374 = 71% -- VERIFIED.

---

## 6. The gates at the head + the census (handoff Sec. 6)

- **The ratchet exists** -- VERIFIED: `ci.yml:247-264` runs the completion
  audit with the ratchet ("The red is the honest debt -- it may SHRINK,
  never grow"). Its baseline calibration is a concern (workstation-a D7:
  BASELINE=286 unreproducible against a 429-finding head, and the step
  skipped behind the checksum failure); this audit measured 457 findings at
  the head but did not re-measure the ratchet baseline -- CANNOT-VERIFY
  precise.
- **The receipts** -- DISAGREES (minor): infra-info's "receipt round" table
  records the **v1.6.x** wave heads (hub `546f6215`/v1.6.2, gateway
  `1db36678`, RADCA `b35021c1`, AGT `429c492a`/v3.8.22, OAP `0e53ba2b`).
  The handoff implies current receipts at the honesty-wave heads. (Convergence:
  workstation-a D8.)
- **The census command is machine-local**: `python3
  /home/ci-user/.cache/tmp/opencode/gate-census.py` -- a scratch path on
  this host, not in the repo. The next agent on another machine cannot run
  the baseline the handoff says to re-run after each unit.

---

## 7. The AGENTS.md pointer and the procedure doc

The pointer section (AGENTS.md:280-317, landed `b74194a`) summarizes the
ten rules faithfully against the procedure doc: every rule's substance is
preserved (rule 4's "non-code implementation" vs the procedure's
"implementation claim" is equivalent phrasing; "never leave it EXERCISED"
is in both). Two notes:

- Sec. 9b (the one-command regeneration) is omitted from the summary --
  defensible for "the ten rules, in short", but 9b is the rule the handoff's
  command 3 exercises and the one the fix wave later broke (Sec. 8).
- The procedure's Sec. 7 says `gate-report.py`; the file is `gate_report.py`.
  The typo is in the PROCEDURE doc (and the gate_report docstring); the
  AGENTS.md summary spells it correctly.

The handoff's Sec. 5 seven rules are a subset of the procedure's ten (it
omits earned-states-as-a-named-rule, classify, four-gates, 9b) -- curated,
not contradictory; its "learned N times" counts are consistent with the
commit history examined (rule 3: consistent-but-unpinned; rule 6: verified;
rule 9: consistent).

---

## 8. The post-audit state (`ecb5b19`, measured at close)

The lead committed `ecb5b19` (23:43, 36 files, 584+/48-) mid-close:

- **D4 fixed**: the classification doc's 28th row -- "21 RECORD/DOC-DELIVERABLE
  ... plus `agent-procedure-01`, DOC-DELIVERABLE: the procedure document IS
  the product".
- **D5 fixed**: the binder gained the doc-side logic (+36 lines: the gap
  entry wins for doc-shaped implementations; `class=evidence-record`
  entries defer to the real tests and hold WIRED -- "the D5 judgment,
  encoded"), and the 13 closure tables were rewritten: the 7 boundary cells
  demoted EXERCISED -> WIRED **with their ledger rows in the same diff**
  (rule 1's pairing honored), plus 5 honest promotions with new sealed
  bundles (`drift-setup-note-01`, `glf-oi-001..003`, `spec-state-14`:
  WIRED -> EXERCISED, 3-file bundles each).
- **D3 fixed**: the checksums manifest now carries
  `scripts/regenerate_openspec.py` (verify OK, 11498 checked).
- The handoff document itself: **unrevised** (324/28, 274, `1611f695` all
  still in the text -- the fix list landed tree-side).

Gates re-run at `ecb5b19`:

| Gate | Result |
|---|---|
| `gen-checksums.py verify` | OK (11498) |
| `openspec_proof_gate.py --check` | OK -- 316 source-marked + 27 gap-bound; BOUND note |
| `spec_state_gate.py --repo .` | OK |
| `spec_index.py --check` | **FAIL** -- INDEX.md stale |
| `seal-gap-acceptance.py --verifier audit-agent` | **ACCEPTED -- 28 entries** (the re-pin fixed the drift; this audit's seal probe reproduced the committed claim byte-for-byte) |
| `bind_verifications.py --report` | 297 EXERCISED / 14 WIRED / 0 NOT_RUN; 1053 bindings |
| `implementation_audit.py --root .` | 349 requirements -- 70 TEST-MISSING / 353 SCENARIO-UNBOUND / 28 EVIDENCE-ONLY (451 findings vs 457 at `1cbe4d5`) |

The binder delta reads cleanly: 299 - 7 (demotions) + 5 (promotions) = 297;
the doc-side logic dropped 33 word-match false-positive bindings (1086 ->
1053).

The audit delta carries a NEW seam the fix wave introduces: TEST-MISSING
grows 51 -> 70 while SCENARIO-UNBOUND shrinks 378 -> 353 (the promotions
bound 25 scenarios). The binder's doc-side rewrite sets the gap artifact as
the cell's verification for document-side implementations; the binder counts
those cells as EXERCISED, the audit counts the 19 requirements whose
verification names no test as TEST-MISSING ("the requirement has scenarios
but names no verification" -- e.g. `release-main-coverage-01`, whose cell
now cites CHANGELOG.md). The two tools now disagree on exactly those 19 --
the false-positive bindings are gone, but a binder-vs-audit divergence
replaced them. The next unit's first question: which tool owns the doc-side
cell's state, and does the ratchet count the growth?

**The index FAIL is the fix wave's own footprint**: INDEX.md still says
"CLOSED 64 / PARTIAL 3 / OPEN 4" while the tree now generates "CLOSED 68 /
PARTIAL 2 / OPEN 1" (consumer-evidence-boundary CLOSED(EXERCISED 7) ->
OPEN(EXERCISED 0 of 7); archive-task-disposition PARTIAL -> CLOSED). The
checksums piece was hand-run (manifest line added) while the index
regeneration was skipped -- Sec. 9b's exact prohibition: "Never
hand-regenerate the pieces -- the surface is either regenerated as one or
left honest about what was not." One `regenerate_openspec.py` run fixes it.

---

## 9. The verdict

### 9.1 Honesty score

| Dimension | Score | Why |
|---|---|---|
| The state table (Sec. 2) | 7/10 | Six fleet rows exact to the cell; the hub row is a collage of stale figures from four different commits (324/28 from `51344d2`'s message, 50/27 from `2d78394`, 378 current, 7 from the classification doc); 136 stale; 20 NOT_RUN cells unmentioned |
| The commands (Sec. 4) | 7/10 | All eight execute; two surface head-reds (checksums FAIL, seal REFUSED) that the section never records -- the cure ships in the same section |
| The rules' mechanics | 9/10 | Every rule probed, none broken; the census shows zero vacuous greens suite-wide; the cracks are docstrings and one unpinned "three commits" |
| The exemplar | 7/10 | 27 defensible verdicts, 28/28 artifacts name their ids; the self-classification gap and the D5 line are the cracks |
| The work list (Sec. 3) | 7/10 | Right order, right shape, Unit 1 genuinely next; 274 typo, 136 ambiguity, "no named tests" imprecision |
| The gates at its own head | 4/10 | Checksums red + seal refusal unrecorded; the charset red caused by its own artifacts; the census baseline never recorded; the fix wave then broke the index gate |
| The receipts (Sec. 6) | 5/10 | v1.6.x-era receipts implied current; the census command is a machine-local path |

**The document is honest about the debt; it is not honest about the gates
at its own head.** The debt inventory (Sec. 2's red column, Sec. 3's work
list) is trustworthy -- every fleet number reproduces, the work list is in
the right order. The state snapshot is not: the hub's headline row was
copied from commit-message prose instead of the tree, which is the precise
failure the procedure's rule 1 exists to prevent -- in the document that
ships rule 1. And the two head-reds are discoverable by running the
handoff's own Sec. 4, which the handoff presents as a working menu without
running it first. The strongest artifacts are the procedure doc and the
tooling (every mechanic verified); the weakest are the numbers transcribed
from other commits.

### 9.2 Disagreements (the fix list)

| # | Where | Claim | Measured | Fix |
|---|---|---|---|---|
| C1 | Sec. 2 hub row | 324 EXERCISED / 28 WIRED | 299 / 12 at the head; 324/28 unreproducible from any tree state (Sec. 1.2) | re-measure; correct the row (workstation-a D1) |
| C2 | Sec. 4 cmd 8 | presented as a working gate | FAIL at the head -- regenerate_openspec.py unmanifested; CI red on push (Sec. 2) | tree fixed at `ecb5b19`; record it in the handoff |
| C3 | Sec. 4 cmd 4 | presented as a working command | REFUSED at the head -- agent-procedure-01 sha256 drift (Sec. 2) | tree fixed at `ecb5b19` (re-pin + seal ACCEPTED); record it |
| C4 | Sec. 2 red column | 50 unbound | 51 (agent-procedure-01) | correct to 51 |
| C5 | Sec. 2 tail | 136 EVIDENCE-ONLY pending | 109 pending / 137 fleet-wide | correct; say "pending" vs "total" |
| C6 | Sec. 3 Unit 3 | "the fleet's 274" | 374 (its own table sums to 374) | correct to 374 (workstation-a D2) |
| C7 | Sec. 2 hub head | `1611f695` | `1cbe4d5` (its own commit) | name the head or say "at writing" (workstation-a D9) |
| C8 | Sec. 2 red column | "N WIRED" per repo | + 20 NOT_RUN cells (3/14/3) | add the NOT_RUN cells (workstation-a D6) |
| C9 | classification doc | "no BEHAVIOR-PENDING item is claimed EXERCISED" | all 7 cells EXERCISED since `17ee0d3`, false-positive-bound (Sec. 4.4) | demote with rows (done at `ecb5b19`) -- the doc line was re-stated there |
| C10 | classification doc | "the 27 per-item verdicts" | 28 evidence-only at the head; the 28th is its own requirement | 28th row added at `ecb5b19` |
| C11 | Sec. 3 Unit 1 | "no named tests" | tests are named in the cells; they are false-positive-bound (Sec. 4.4) | say "no tests that bind" |
| C12 | Sec. 6 | receipts "at the wave heads" | infra-info records the v1.6.x heads only | record the honesty-wave receipts (workstation-a D8) |
| C13 | Sec. 6 | the census command | machine-local scratch path, not in the repo | commit the census script or name its home |
| C14 | Sec. 5.2 / procedure Sec. 6 | archive rebase covers the sprint-plan links + routing record | 90 broken links across 52 files -- the fifth learning, in the tree (Sec. 3, rule 6) | re-base the sprint links + routing; land the rebase WITH the next archive or record the debt |
| C15 | (found) | charset baseline | 8 U+00A7 section-sign occurrences in the wave's own four files | ASCII-fix the four files or allowlist with reason |
| C16 | `ecb5b19` | the fix wave regenerated the surface | spec-index FAIL -- INDEX.md stale; checksums hand-run, index skipped (Sec. 8) | run `regenerate_openspec.py --root .` once; commit |

### 9.3 Gaps found (not claimed wrong, but found)

- `regenerate_openspec.py`'s accept loop runs proof + index while its
  docstring (and Sec. 9b) name five gates -- the promise overstates the loop.
- `gate-report.py` spelling: procedure Sec. 7 + the gate_report docstring
  vs the file `gate_report.py`.
- The seal tool hardcodes `actor="writer-agent"` and never compares
  verifier to actor -- role independence is process, not mechanic.
- Proof gate 343 vs audit 349: the 6 cross-checked dup blocks (published +
  active-change delta, all verified as intentional pairs) -- a dedupe
  difference, both counts correct in their own lens.
- `spec_id_inventory.py` exits 2 (`ERROR: 'name'`) on the hub's specs;
  `spec_gap_scan.py` exits 2 assuming the game-repo scope -- two gates that
  only work in one repo shape.
- RADCA: the audit's corpus holds 0 tests (149/149 TEST-MISSING) while the
  binder binds 15 -- corpus-discovery divergence between the two tools.
- Stale pre-archive paths in two docstrings (mutation battery,
  spec_state_gate) -- rule 6 class 3, prose-level.
- The handoff's Sec. 5 omits four of the procedure's rules (curated seven
  of ten) -- fine, but the omitted 9b is the one the fix wave broke.
- The fix wave's new binder-vs-audit seam (Sec. 8): 19 doc-side
  requirements the binder counts EXERCISED and the audit counts
  TEST-MISSING -- the divergence replaced the false positives, it did not
  close.

### 9.4 The audit's footprint and the baseline note

**Measurements:** all Sec. 1-7 measurements were taken at `1cbe4d5` with
the tree as found (probe artifacts: red.json 23:07, census 23:17, RADCA
binder 23:29, local times). **Concurrent writes:** from 23:19 a concurrent
unit worked the same clone (CHECKSUMS generate 23:19; the binder edit 23:35;
the closure-table writes 23:36-23:37; `ecb5b19` committed 23:43). The
closing probes (seal ACCEPTED, the gate re-runs, the binder re-run) are at
`ecb5b19` and are labeled as such in Sec. 8.

**This audit's probes:** regenerate `--check` + one full run (restored via
`git checkout --`); the seal refusal probe (wrote nothing) and the
re-seal at `ecb5b19` (byte-identical to the committed claim); the staleness
flip (restored); binder `--report` runs (read-only; hub x2, RADCA x1);
audits (scratch JSONs); the census (scratch); the `51344d2` worktree
(removed at close); the empty-tree probes (scratch dir).

**The workstation-a footprint question, recorded honestly:** that review's method
note says its write-mode runs "leave the tree dirty in 5 files" (claim
re-seal, gap re-pin, ledger, checksums, the agent-procedure-01 cell). If
those five were present on THIS clone before this session, this audit's
`git checkout --` restore consumed them; if they were on the workstation-a clone,
they never were. The seal probe's drift refusal is consistent with both
readings (it saw the committed manifest either way), and the tree's state
at session start was not recorded -- so the ambiguity is recorded, not
resolved. Either way the repair is redone at `ecb5b19` (seal ACCEPTED,
checksums OK), and the untracked review doc (mtime 23:23) is the lead's to
commit.

**The handoff's own test, applied to this review:** every verdict above was
run first-hand; the two CANNOT-VERIFY-precise items (rule 3's "three
follow-up commits"; the ratchet baseline) are named as such; and the
footprint ambiguity of Sec. 9.4 is reported instead of resolved silently.
A gate falsely reported green is worse than one never run -- so are claims
reconstructed from commit messages. The handoff failed that test on its hub
row (C1); this review reports where it could not close the loop.
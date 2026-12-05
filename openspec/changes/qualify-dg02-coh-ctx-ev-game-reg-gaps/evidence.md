# Evidence — evaluation-context, evidence and game-regression qualification (2026-12-05)

Working head `fd4d4ed6ba6a43ae7a0525677a58830a5dd58ca8` (after the lead's
wave-1 landing `6d65d86`) plus this lane's uncommitted qualification delta.
Python 3.14.10, bash, real git, real `scripts/log_failure.py` and real
`scripts/game_regression.py`. Runs at 2026-12-05T19:0x–19:5xZ. This record
qualifies current behavior for rows DG02-U-047..051, U-052..058 and U-062..067
and **proposes no ledger transition** — the lead performs the ceremony after
independent acceptance. No spec `Status:` line, `openspec/state-ledger.jsonl`,
`tests/expected-counts.json`, or other change package was touched. All
fixtures synthetic (R9).

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
**PROVABLE-and-proven** = every behavioral conjunct the row names is bound to
passing, cited controls at the recorded selection run; what remains is the
acceptance conjunct (lead's ceremony). **PROVABLE-but-gap-remains** = behavior
proven but a named residual the ceremony does not create. **UNPROVEN
(historical)** = the named absent conjunct is history; no test creates it.

| Row | Req | First sealed conjunct (verbatim) | Class |
|---|---|---|---|
| DG02-U-047 | coh-ctx-01 | "module-level success is not an isolated row-specific behavioral receipt" | **PROVABLE-and-proven** (isolated row-bound run of the requirement's own context-issuance nodes + new end-to-end "caller cannot pick the clock" control) |
| DG02-U-048 | coh-ctx-02 | "module-level success is not an isolated row-specific behavioral receipt" | **PROVABLE-and-proven** (isolated run: authoritative stage, weaker-mode refusal, stale-context/set-swap rejection) |
| DG02-U-049 | coh-ctx-03 | "The selected tests did not exercise admission of a month-old replay by a promotion consumer against current authority." | **PROVABLE-and-proven** (new control: month-old replay refused BY NAME at the real promotion-consumer gate under current signer authority; fresh run admitted) |
| DG02-U-050 | coh-ctx-04 | "No reviewed run paired a fresh policy-granted recapture with both context digests and the changed dependent outcome." | **PROVABLE-and-proven** (new control: both context digests + both capture digests recorded; dependent outcome recomputed SATISFIED → VIOLATED on the re-captured value) |
| DG02-U-051 | coh-ctx-05 | "The selected tests end at cache lookup. They do not trace a partial match through full reevaluation by a consumer." | **PROVABLE-and-proven** (new control: partial-key miss at the real cache, then full reevaluation through the real service under its own complete key) |
| DG02-U-052 | coh-ev-01 | "The local tests exercise both named scenarios. No accepted historical requirement bundle binds them to the cited revision." | **PROVABLE-and-proven** for both named scenarios (isolated receipt); the absent conjunct is the historical/acceptance bundle — preserved verbatim |
| DG02-U-053 | coh-ev-02 | "The local write test stops at the sealing exception. The test transport provides no receipt of the applicable stage policy for confirmed remote durability." | **PROVABLE-but-gap-remains** (promotion-path write failure now controlled end to end; the stage-policy conjunct is a deliberately recorded contract question — preserved verbatim, see "Routed") |
| DG02-U-054 | coh-ev-03 | "The verifier checks integrity. No reproduction on a supported replacement runner against the sealed immutable inputs and approved evaluator was observed." | **PROVABLE-and-proven** (new control: exact reproduction in a fresh process over re-supplied immutable bytes pinned to the sealed digests) — named NOT_RUN: a genuinely foreign host |
| DG02-U-055 | coh-ev-04 | "The selected tests establish a cache miss. They do not follow a promotion consumer through full reevaluation with re-supplied input bytes." | **PROVABLE-and-proven** (new control: retention expiry invalidates the entry inside its TTL; full reevaluation with re-supplied bytes completes before promotion) |
| DG02-U-056 | coh-ev-05 | "Current control-plane signer authority at the cited promotion decision is unverified. The first unconfigured attempt also exposed a test-fixture dependency." | **PROVABLE-and-proven** for current authority (new control: valid admits; revoked/expired fail closed at the promotion gate; signature itself verifies) — "at the cited promotion decision" is historical, preserved verbatim; the fixture dependency is gone from the new controls and pinned in the selection run env |
| DG02-U-057 | coh-ev-06 | "The selected tests demonstrate redaction of registered values. They do not demonstrate exclusion of unrelated sensitive text already present in an allowed excerpt." | **PROVABLE-but-gap-remains** (input-resident secret + unrelated source excluded from every sealed artifact; granted secret inside the excerpt redacted; unregistered text inside an excerpt value conflicts with a pinned shared test — routed) |
| DG02-U-058 | coh-ev-07 | "No verified enforced run presented the detached approval for D1 after editing the normative package to D2 and observed rejection under its authority, scope and validity window." | **PROVABLE-and-proven** (new control: enforced stage-3 run over edited D2; the D1 detached approval rejected at the enforcement hook under authority, scope and window) |
| DG02-U-062 | game-reg-04 | "The duplicate-append scenario requires the scanner to treat this as one pattern. The observed default path reported it twice." | **PROVABLE-and-proven** (red-first fix `FAIL-0d1c2a36`: one (line, pattern) reported once, citing the first entry; append-only rows untouched) |
| DG02-U-063 | game-reg-05 | "The exercised registry entry used a synthetic literal. No accepted historical receipt associates the requirement's named NULL_DEREF case with its original Git window." | **PROVABLE-and-proven** for current behavior (new control against the SHIPPED NULL_DEREF table in real staged/unstaged git changes); the named historical case is **UNPROVEN (historical)** — preserved verbatim |
| DG02-U-064 | game-reg-06 | "The logger checks the supplied metadata. No replay of the recorded inputs or comparison of a later divergence was established." | **PROVABLE-and-proven** for the gate contract (new control: recorded inputs replay to the recorded crash; unseeded divergence refused; divergence adjudicated against the seed-logged replay) — named limitation: synthetic replay driver, no engine in repo |
| DG02-U-065 | game-reg-01 | "The tests and CLI controls demonstrate behavior at the reviewed revision. The cited historical claim lacks an accepted closure bundle." | **PROVABLE-and-proven** (isolated family nodes + new ORPHAN_SIGNAL/pre-commit control); the historical closure conjunct is the acceptance ceremony — preserved verbatim |
| DG02-U-066 | game-reg-02 | "The recorded current-tree cases have no independently accepted requirement-specific evidence at the original citation." | **PROVABLE-and-proven** for current behavior (isolated scoping/annotation/ignore nodes); the citation conjunct is acceptance/historical — preserved verbatim |
| DG02-U-067 | game-reg-03 | "Both named outcomes were observed locally. No accepted closure receipt was found for the cited historical requirement." | **PROVABLE-and-proven** (isolated NOTHING-SCANNED node covers both named outcomes); the closure receipt is the acceptance ceremony — preserved verbatim |

Every row also carries verbatim: **"No accepted requirement-specific closure
bundle and expected digest linked to the cited claim in the reviewed tree."**
That conjunct is closed only by the lead's ceremony (sealed requirement
bundle, independent acceptance, ledger row + spec state edit) — nothing here
claims it. Additionally preserved verbatim, per row, as named above:
U-052's "No accepted historical requirement bundle binds them to the cited
revision.", U-053's "The test transport provides no receipt of the applicable
stage policy for confirmed remote durability.", U-056's "at the cited
promotion decision", and U-063's "No accepted historical receipt associates
the requirement's named NULL_DEREF case with its original Git window."

## Red-first — the duplicate-report defect reproduced before the fix

`game-reg-04` was RED at HEAD: the real logger's duplicate append (two
untouched entries, distinct generated ids, identical `regression_pattern`)
made the real scanner's default path report the one matching line twice. The
control `tests/test_game_reg_qualification.py::test_duplicate_append_is_honest_and_the_scanner_reports_one_pattern`
failed exactly so (fix toggled off for a clean re-verification):

```text
[game-regression] 3 issue(s) found:
  NULL_DEREF: …/player.gd:2 — var p = node.get_node("Player").position
  REGISTRY:FAIL-dd32e261: …/player.gd:2 — var p = node.get_node("Player").position
  REGISTRY:FAIL-33fab0fb: …/player.gd:2 — var p = node.get_node("Player").position
assert len(hits) == 1
E  AssertionError: assert 2 == 1
```

(One report per entry — the disposition's "the observed default path reported
it twice". The `NULL_DEREF` hit is the built-in engine family, a genuinely
different pattern, and stays.) Green after the fix in
`scripts/game_regression.py::scan_failure_registry_patterns`: each (line,
pattern) is reported once, citing the first registered entry — the append-only
registry keeps both rows untouched. Logged as `FAIL-0d1c2a36`
(`fix_commit: "pending"` — lead stamps).

## Isolated row-bound selection run

Every cited node is in [evidence-nodes.txt](evidence-nodes.txt) (62 node IDs).
Exact command (repository root passed explicitly; the signer variables are
the fixture environment the three `TestSignAndVerify` nodes need — the
"test-fixture dependency" batch-005 recorded is pinned here, not hidden):

```text
HUB_COHERENCE_SIGNER_KEY=aa…aa HUB_COHERENCE_SIGNER_KEY_ID=signer-1 \
HUB_COHERENCE_SIGNER_IDENTITY=pilot-signer PYTHONPATH=.:tests \
python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q -p no:cacheprovider
62 passed in 4.02s
```

at `fd4d4ed6ba6a43ae7a0525677a58830a5dd58ca8` + the uncommitted delta (the
three new test modules and the scanner fix are uncommitted by design; the
lead reviews and commits).

## Per-row node map (what each conjunct needed; what was done)

New controls live in `tests/test_coh_ctx_ev_qualification.py` (6),
`tests/test_coh_ev_qualification.py` (4) and
`tests/test_game_reg_qualification.py` (4) — family-named, no existing shared
test file edited.

- **U-047 coh-ctx-01** — needed: an isolated row-specific receipt. Read and
  verified genuine: `test_hub_coherence_issue.py::TestIssuance::test_baseline_digest_binds_written_set`,
  `…::test_signer_set_bind_produces_the_context_digest`,
  `TestBoundSetSwap::test_policy_set_swap_after_issuance_detected`. New
  control `test_the_caller_cannot_pick_the_clock_or_supply_an_untrusted_context`
  covers the scenario no node asserted: inline `evaluation_time` → exit 30
  (invalid input, no decision emitted); a `HUB_COHERENCE_EVALUATION_TIME`
  environment attempt is ignored — the result records the TRUSTED context
  digest; an unsigned repository context under a configured control-plane key
  fails policy resolution (exit 31, ERROR envelope `policy-resolution`).
- **U-048 coh-ctx-02** — needed: an isolated receipt. Nodes
  `TestStageRegistry::test_registry_is_authoritative`,
  `…::test_weaker_request_refused`, `TestIssuance::test_issues_stage_from_registry`,
  `TestBoundSetSwap::test_policy_set_swap_after_issuance_detected` — all
  genuinely assert stage authority and stale-context rejection; isolated run.
- **U-049 coh-ctx-03** — needed: admission of a month-old replay by a
  promotion consumer against current authority. New control runs the real
  service at a month-old trusted time (PASS, stage 2, signed), reproduces the
  decision byte-for-byte on replay, presents the replay-labeled result to
  `consumer_policy.promotion_verdict` (refused BY NAME
  `replay-is-not-promotion-authorizing`) and to `attest.verify_promotion`
  under the CURRENT signer set (refused), then admits the fresh
  current-authority run of the same candidate (`(True, "ok")`). Isolated
  support nodes: `TestReplaySemantics::test_replay_byte_identical_and_labeled`,
  `…::test_expired_advisory_cannot_be_dodged_by_claiming_replay`,
  `tests/test_hub_coherence_report.py::TestSummarize::test_replay_results_flagged_non_authorizing`.
- **U-050 coh-ctx-04** — needed: a fresh policy-granted recapture paired with
  both context digests and the changed dependent outcome. New control runs the
  real service twice over the same subject/package with the captured registry
  fact bound in each trusted context: run 1 (capture `widget`) SATISFIED, run
  2 (re-capture `other`) VIOLATED `captured-fact-mismatch` with the NEW value
  in the finding; both context digests and both capture digests recorded and
  distinct. Support nodes: `TestCapturedFactMediation::test_bound_fact_satisfied_on_match`,
  `…::test_mismatched_fact_violates`,
  `TestCapturedFactContent::test_verified_content_is_loaded`.
- **U-051 coh-ctx-05** — needed: the consumer completing reevaluation after
  the partial-key miss. New control caches a real service result under its
  complete key, shows the stored entry is a partial match (four-digest subset
  identical, context different), observes the real lookup MISS, then completes
  full reevaluation through the real service: a newly computed decision bound
  to the requesting context, cached under its own complete key (different from
  the entry it did not reuse). Support nodes: `test_hub_coherence_cache.py::TestKeyCompleteness::test_a_result_bound_to_an_older_context_is_a_miss`,
  `…::test_a_changed_captured_fact_set_is_a_miss`,
  `…::test_the_four_digest_subset_alone_would_collide`.
- **U-052 coh-ev-01** — needed: (behavioral) both named scenarios bound;
  (named) an accepted historical bundle at the cited revision. Isolated
  receipt: `test_hub_coherence_attest.py::TestAttestProduce::test_acyclic_order_re_signing_leaves_decision_unchanged`,
  `test_hub_coherence_attestation.py::TestResigning::test_resign_leaves_decision_unchanged`,
  `…::test_both_attestations_verify`,
  `test_hub_coherence_schema.py::TestErrorEnvelopes::test_canonical_result_has_no_attestation_fields`.
  The historical-bundle conjunct preserved verbatim (acceptance ceremony).
- **U-053 coh-ev-02** — needed: the promotion-path write-failure receipt and
  the applicable stage policy for confirmed remote durability. New control
  drives an ENFORCED stage-3 run with an unwritable outputs location through
  the real service: exit 33, ERROR envelope (`error.class == "evidence"`) read
  from the announced fallback location, no canonical partial in the refused
  location, and the promotion path refuses (`promotion_verdict` on ERROR;
  `verify_promotion` → `missing-artifact`). Isolated support:
  `test_hub_coherence_exitcodes.py::TestExitCodeSweep::test_33_evidence_error`,
  `test_hub_coherence_store.py::TestUploadResendsSealedBytes::test_a_failing_upload_leaves_the_sealed_bundle_recomputable`,
  `…::test_retry_after_a_failure_sends_every_artifact`. **Stage-policy
  conjunct preserved verbatim / routed** (below).
- **U-054 coh-ev-03** — needed: reproduction on a supported replacement
  runner. New control seals a real stage-2 FAIL run, then re-derives the
  finding in a fresh process/root from the SEALED record (assertion id,
  finding key derivation, values, evaluator identity) over re-supplied
  immutable input bytes whose digests are pinned to the sealed result — the
  finding reproduces exactly (key, expected/observed, fingerprint, evaluator
  and input digests identical). Support node:
  `test_hub_coherence_evidence.py::TestEvidencePathEndToEnd::test_two_violation_run_passes_verify_run`.
  **Named NOT_RUN:** a genuinely foreign replacement host (this run is a
  fresh process on the same host).
- **U-055 coh-ev-04** — needed: complete reevaluation with re-supplied inputs
  after expiry. New control retains the real input bytes on the authorized
  channel, caches the result with the retention ref, shows reuse inside the
  window, then after expiry: real cache lookup invalid
  (`retention-invalid:…`), real retained read refused
  (`retention-expired`), and full reevaluation through the real service on
  re-supplied bytes (same subject digest recomputed) before any promotion.
  Support nodes:
  `test_hub_coherence_retention.py::TestExpiry::test_expired_retention_fails_closed_with_a_distinct_reason`,
  `test_hub_coherence_cache.py::TestRetentionValidity::test_lapsed_input_retention_makes_a_matching_entry_a_miss`.
- **U-056 coh-ev-05** — needed: signer authority at the promotion decision.
  New control takes a real signed stage-2 run through `attest.verify_promotion`
  under the CURRENT signer set: valid → admitted; revoked → `signer-revoked`;
  expired → `signer-expired`; and the same attestation verifies
  mathematically against the same key (`verify_attestation` `(True, "ok")`),
  proving the refusal is authority, not signature. Self-contained fixtures.
  Support nodes:
  `test_hub_coherence_attest.py::TestAttestVerifyNegative::test_revoked_signer_rejected_even_with_valid_signature`,
  `test_hub_coherence_verify_cli.py::TestVerificationCLI::test_revoked_signer_fails_verification`,
  `test_hub_coherence_attestation.py::TestSignAndVerify::test_verify_expired_signer_fails`.
- **U-057 coh-ev-06** — needed: exclusion of unrelated sensitive text already
  present in an allowed excerpt. New control runs a real stage-2 evaluation
  whose assertion input carries a credential and unrelated source content:
  no sealed artifact (decision, manifest, evidence object, envelope) contains
  either — the evidence object is exactly the five minimum-disclosure fields;
  and a granted secret inside the excerpt value is redacted at the real seal
  with `evidence.verify` still true. Support node:
  `test_hub_coherence_runtime.py::TestSecretRedactionAtSeal::test_secret_scrubbed_before_sealing`.
  **Residual routed** (below).
- **U-058 coh-ev-07** — needed: enforced rejection of D2 under the scoped,
  time-bound D1 approval. New control resolves D1, mints the detached approval
  (authority + repository scope + validity window), edits a normative file
  (manifest kept consistent) to D2, runs the REAL enforced stage-3 service
  (FAIL blocks) over D2, then presents the D1 approval at the
  detached-approval enforcement hook (`package_rules.verify_detached_approval`)
  with the run's own resolved digest, trusted evaluation time and repository
  scope: rejected (`approval invalid`, both digests named); the same record's
  scope mismatch and out-of-window presentations are rejected independently.
  Support node:
  `test_hub_coherence_normative.py::TestNormativeBoundary::test_reclassification_changes_package_digest`.
- **U-062 game-reg-04** — needed: one pattern for a duplicated append. Red-first
  fix + control (above). Support node:
  `test_log_failure.py::TestLogFailureTargeting::test_append_only_never_rewrites`
  (the two-rows half).
- **U-063 game-reg-05** — needed (behavioral): a registered pattern blocking
  changes citing the entry — new control uses the SHIPPED
  `GAME_PATTERNS["NULL_DEREF"]` rule text as the registered pattern in a real
  git repository and observes BOTH the unstaged and staged `--pre-commit`
  scans exit 1 citing the writer-generated failure id and source line. Needed
  (named): the historical NULL_DEREF case at its original Git window —
  **UNPROVEN (historical)**, preserved verbatim. Support node:
  `test_game_regression.py::test_registry_entry_scoped_by_file_glob`.
- **U-064 game-reg-06** — needed: a replay of the recorded inputs and
  comparison of a later divergence. New control logs a real
  `--gameplay-crash` entry (seed + input trace recorded), replays the
  RECORDED fields to the recorded crash signature, shows a later mutated-input
  run diverges, and shows the real gate REFUSES to register the divergence as
  a regression until a seed-logged replay is supplied (named refusal), after
  which the divergence is registered and the adjudication is the comparison
  against the seed-logged replay. Support nodes:
  `test_log_failure.py::TestBaseWrite01Contract::test_gameplay_crash_entry_records_seed_and_input_trace`,
  `…::test_unseeded_gameplay_crash_is_refused_and_names_what_is_missing`.
  **Named limitation:** the replay driver is synthetic (this repository has no
  game engine); it demonstrates the record's replay sufficiency and the gate's
  adjudication contract. Engine-side determinism: **NOT_RUN**.
- **U-065 game-reg-01** — needed: behavior at the reviewed revision bound to
  nodes. New control covers the previously ad-hoc pair: a pressed-signal
  connection reports `ORPHAN_SIGNAL` with file and line and `--pre-commit`
  exits 1 after the summary. Isolated family nodes:
  `test_preload_constant_is_not_an_unchecked_scene_load`,
  `test_load_without_a_null_check_still_fires`,
  `test_file_open_checked_on_the_next_line_is_not_save_corrupt`,
  `test_file_open_guarded_by_gdscript_truthiness`,
  `test_file_open_without_a_null_check_still_fires`,
  `test_guard_window_is_bounded`, `test_builtin_game_pattern_allow`,
  `test_push_error_and_assert_are_not_defects`,
  `test_comment_describing_a_pattern_is_not_a_hit` (all
  `tests/test_game_regression.py`).
- **U-066 game-reg-02** — isolated nodes (all `tests/test_game_regression.py`):
  `test_allow_is_id_aware_for_registry`, `test_glob_matches_basename_and_relpath`,
  `test_guardrailsignore_scans`, `test_line_has_allow_helper`,
  `test_registry_entry_scoped_by_file_glob`.
- **U-067 game-reg-03** — isolated node (both named outcomes — default exit 0
  and `--fail-if-empty` exit 2 with the NOTHING SCANNED notice):
  `tests/test_game_regression.py::test_zero_files_is_nothing_scanned_not_pass`.

## Routed / preserved (not claimed here)

1. **coh-ev-02 stage policy for confirmed remote durability — UNPROVEN.**
   The scenario's second clause demands the policy state explicitly whether
   confirmed remote durability is a promotion prerequisite per stage. The
   frozen `policy-bundle.schema.json` carries no such field, and the archived
   implementation record deliberately recorded rather than invented one
   (`openspec/changes/archive/2026-10-01-devgate-spec-coherence-service/tasks.md`:
   "Not wired, recorded rather than invented: promotion-gating on remote
   durability … Carried forward as a schema question for S6"). Inventing the
   field in code would be unstated policy and would edit a frozen normative
   contract — a lead/owner decision. The named conjunct is preserved verbatim
   and stays UNPROVEN until that decision lands.
2. **coh-ev-06 unregistered sensitive text inside an excerpt value —
   UNPROVEN (conflict routed).** Excluding it would contradict the pinned
   contract `tests/test_hub_coherence_runtime.py::TestSecretRedactionAtSeal::test_no_redact_values_unchanged`
   ("without a granted-value list nothing is invented to redact") — an
   existing shared test this lane must not edit. The lead decides whether the
   requirement's minimum-disclosure clause tightens that contract (and the
   shared test with it). What the current contract guarantees is proven:
   input-resident secrets and unrelated source never enter sealed artifacts,
   and granted values are redacted or the seal fails closed.
3. **game-reg-05 historical case — UNPROVEN (historical).** "No accepted
   historical receipt associates the requirement's named NULL_DEREF case with
   its original Git window." No test creates history.
4. **game-reg-06 engine-side replay — NOT_RUN.** No engine exists in this
   repository; the deterministic replay driver in the control is labeled
   synthetic.
5. **U-054 foreign replacement host — NOT_RUN.** The reproduction ran in a
   fresh process/root on this host.

## Files written / modified

Written (new):
- `tests/test_coh_ctx_ev_qualification.py` (6 controls, 510 lines)
- `tests/test_coh_ev_qualification.py` (4 controls, 346 lines)
- `tests/test_game_reg_qualification.py` (4 controls, 308 lines)
- `openspec/changes/qualify-dg02-coh-ctx-ev-game-reg-gaps/` (this package)

Modified:
- `scripts/game_regression.py` — the game-reg-04 duplicate-pattern fix (one
  hunk in `scan_failure_registry_patterns`; no other lane's content touched)
- `.guardrails/failure-registry.jsonl` — appended `FAIL-0d1c2a36`
  (`fix_commit: "pending"`)

Nothing else. No existing test file, spec, ledger, expected-counts entry or
other change package was touched.

SHA-256 of the qualification artifacts at this run:

```text
0ade027376b0702de7a22e7d49308893a192bd68204be1b861f8866eb4b48f65  tests/test_coh_ctx_ev_qualification.py
92bb741f564f614f3538da164454d6bec382ce15f7fbdb0ac2978e43ddc29db6  tests/test_coh_ev_qualification.py
f95f7c190d54994023e4b93f25b0550ff02f8a8cdf9c6f0532ea28a022669efa  tests/test_game_reg_qualification.py
8d769545efce4a821d4385f821f47e89c967192caecc8ca9df7164fefa71fad8  scripts/game_regression.py
```

## Lead handoff items

1. Stamp `FAIL-0d1c2a36.fix_commit` at the landing commit. Note its
   `regression_pattern` is deliberately weak: the bug's signature is an
   ABSENCE (no (line, pattern) dedupe), which a line-based regex cannot
   express; the pattern guards the registry-issue append site in the scanner
   (`file_glob` scoped). The behavioral control is the real guard.
2. Regenerate `CHECKSUMS.sha256` at final head
   (`python3 scripts/gen-checksums.py generate && … verify`) — this lane
   changed `scripts/game_regression.py`. (The working tree already carries an
   interim regeneration from a concurrent lane; re-run at the head you push.)
3. `tests/expected-counts.json` — NOT touched per scope. Needed floor rows
   for the three new suites (or `python3 tests/gen_floors.py --update`):
   `test_coh_ctx_ev_qualification` 6 tests, `test_coh_ev_qualification` 4,
   `test_game_reg_qualification` 4.
4. Contract question (item 1 above): remote-durability stage policy
   (`coh-ev-02`) — schema/owners decision.
5. Shared-test conflict (item 2 above): `coh-ev-06` excerpt exclusion vs
   `test_no_redact_values_unchanged` — lead decision.
6. **Observed, not owned:** the full-suite run has one failure in
   `tests/test_registry_hygiene_qualification.py::test_the_complete_committed_tree_carries_only_the_named_historical_host_data`
   — the wave-1 committed docs
   `openspec/changes/qualify-dg02-coh-eval-rt-dec-gaps/evidence.md` and
   `openspec/changes/qualify-dg02-zig-base-fw-screen-gaps/evidence.md` carry a
   host IP literal outside that test's named-findings map. Not this lane's
   files or family; the owning lanes or the test's owner must reconcile.
   (This lane deliberately quotes no IP literals in its own artifacts.)
7. `openspec/INDEX.md`: regenerated by this lane
   (`python3 scripts/spec_index.py --write`, `--check` OK) — it also lists the
   concurrent lanes' new packages as of this run. Re-run at the head you push
   so the last word before commit matches the tree.

# Tasks

All behavioral work is complete; see [evidence.md](evidence.md) for exact
commands, node IDs, red-first outputs, digests, gates and per-row conjuncts,
and [evidence-nodes.txt](evidence-nodes.txt) for the cited-node selection run
(62 node IDs, 62 passed at `fd4d4ed6` + the uncommitted qualification delta).
No ledger rows, no spec `Status:` edits, no commits.

## 1. Qualify evaluation-context behavior

- [x] 1.1 Bind row-bound receipts for the versioned context contract
  (`coh-ctx-01`, DG02-U-047). The row's conjunct named module-level success
  without an isolated receipt: the requirement's own nodes (digest-bound
  context sets, signer-set binding, set-swap detection) were read, verified to
  assert the contract, and run in isolation. The "caller cannot pick the
  clock" scenario had NO node asserting it end to end — new control
  `test_the_caller_cannot_pick_the_clock_or_supply_an_untrusted_context`
  (inline `evaluation_time` → exit 30; environment attempt ignored in favor of
  the trusted context digest; unsigned repository context under a
  control-plane key → exit 31 policy-resolution).
- [x] 1.2 Bind row-bound receipts for trusted context issuance
  (`coh-ctx-02`, DG02-U-048): authoritative stage selection, weaker requested
  mode refused, stale context/set swap rejected — isolated runs of the
  requirement's own nodes.
- [x] 1.3 Close the replay-admission gap (`coh-ctx-03`, DG02-U-049): a
  byte-identical replay of a month-old PASS is presented to the REAL
  promotion-consumer gate (`consumer_policy.promotion_verdict`,
  `attest.verify_promotion`) under CURRENT signer authority and refused BY
  NAME (`replay-is-not-promotion-authorizing`); the fresh current-authority
  run of the same candidate is admitted.
- [x] 1.4 Close the recapture gap (`coh-ctx-04`, DG02-U-050): two real
  service runs pair a fresh policy-granted recapture with BOTH context digests
  and the recomputed dependent outcome (SATISFIED → VIOLATED
  `captured-fact-mismatch`, finding names the NEW captured value).
- [x] 1.5 Close the cache-reevaluation gap (`coh-ctx-05`, DG02-U-051): a
  partial key match (four-digest subset identical, older context) is a MISS at
  the real cache lookup, and the consumer completes FULL reevaluation through
  the real service — a freshly computed, context-bound decision under its own
  complete key, never the cached payload.

## 2. Qualify evidence and attestation behavior

- [x] 2.1 Preserve the `coh-ev-01` conjuncts (DG02-U-052) verbatim and bind
  the two named scenarios to an isolated receipt (re-signing leaves the
  decision unchanged; the canonical decision schema carries no attestation
  field).
- [x] 2.2 Close the promotion-path write-failure gap (`coh-ev-02`,
  DG02-U-053): an ENFORCED finding whose evidence seal cannot write exits 33
  through the real service with an honest ERROR envelope and NO canonical
  partial; the promotion path never advances (decision gate refuses ERROR;
  `verify_promotion` has no sealed run). **Preserved verbatim / UNPROVEN:** the
  applicable stage policy for confirmed remote durability — the frozen v1
  policy contract carries no such statement and the archived implementation
  record (2026-10-01-devgate-spec-coherence-service/tasks.md) recorded rather
  than invented one ("a schema question for S6"). Routed to the owners.
- [x] 2.3 Close the reproduction gap (`coh-ev-03`, DG02-U-054): a sealed
  finding reproduces exactly (finding key, values, fingerprint, evaluator
  identity, input digests) in a fresh process over re-supplied immutable input
  bytes pinned to the SEALED digests. Named NOT_RUN: a genuinely foreign
  replacement host (same machine here).
- [x] 2.4 Close the retention-expiry gap (`coh-ev-04`, DG02-U-055): after
  retention expiry the SAME cached entry is invalid inside its TTL
  (`retention-invalid`), the retained read refuses (`retention-expired`), and
  the consumer completes FULL reevaluation against re-supplied input bytes
  before any promotion.
- [x] 2.5 Close the signer-authority gap (`coh-ev-05`, DG02-U-056): a real
  signed stage-2 run is decided by the promotion gate under the CURRENT signer
  set — valid admits; revoked and expired fail closed BY NAME while the same
  attestation verifies mathematically against the same key. Self-contained
  fixtures (the earlier test-fixture dependency is gone from these controls;
  the selection run records the env the three older nodes need). **Preserved
  verbatim:** "at the cited promotion decision" (historical).
- [x] 2.6 Close the disclosure gap (`coh-ev-06`, DG02-U-057): an assertion
  input carrying a secret and unrelated source content runs through the real
  service and NO sealed artifact discloses either (evidence object = exactly
  the five minimum-disclosure fields); a granted secret inside the allowed
  excerpt is redacted at the seal and an unredacted one is an evidence ERROR.
  **Residual routed:** exclusion of UNREGISTERED sensitive text already inside
  an excerpt value contradicts the pinned contract
  `tests/test_hub_coherence_runtime.py::TestSecretRedactionAtSeal::test_no_redact_values_unchanged`
  ("without a granted-value list nothing is invented to redact") — fixing it
  requires editing an existing shared test, which this lane must not do.
- [x] 2.7 Close the detached-approval gap (`coh-ev-07`, DG02-U-058): an
  ENFORCED stage-3 run over the edited normative package D2; the detached
  approval minted for D1 — presented at the detached-approval enforcement hook
  with the run's own resolved digest, trusted evaluation time and repository
  scope — is rejected (`approval invalid`, both digests named), and the same
  record's scope and validity window are enforced independently.

## 3. Qualify game-regression behavior

- [x] 3.1 Close the duplicate-append gap (`game-reg-04`, DG02-U-062).
  **Red-first fix landed** (`FAIL-0d1c2a36`, `fix_commit: pending`): the real
  logger's duplicate append keeps both entries (append-only), but the
  scanner's default path reported the matching line once per entry; the
  registry scan now reports each (line, pattern) once, citing the first
  registered entry.
- [x] 3.2 Bind `game-reg-05` (DG02-U-063) to a current-tree receipt against
  the SHIPPED NULL_DEREF pattern table in real staged and unstaged git changes
  (nonzero, entry cited with file and line). **Preserved verbatim /
  UNPROVEN:** the requirement's named NULL_DEREF case with its original Git
  window (historical; no accepted historical receipt exists).
- [x] 3.3 Close the replay-adjudication gap (`game-reg-06`, DG02-U-064): the
  recorded `seed` + `input_trace` of a real gameplay-crash registry entry
  REPLAY to the recorded crash; a later divergence is refused by the real gate
  until a seed-logged replay is supplied, and the divergence is adjudicated by
  comparison against that replay. Named limitation: the replay driver is
  synthetic (no engine in this repository) — engine-side determinism NOT_RUN.
- [x] 3.4 Bind `game-reg-01` (DG02-U-065) to a row-bound receipt: the
  ORPHAN_SIGNAL hit is reported with pattern class, file and line and
  `--pre-commit` blocks (new control), plus isolated runs of the guard-window,
  preload, comment and family nodes. **Preserved verbatim:** the historical
  closure conjunct.

## 4. Record row-specific results and hand off

- [x] 4.1 Isolated row-bound selection run: 62 named nodes (existing
  requirement nodes + the 14 new controls), 62 passed at `fd4d4ed6` + the
  uncommitted delta, with the signer environment the attestation nodes
  require recorded in evidence.md.
- [x] 4.2 Every row's acceptance conjunct ("No accepted requirement-specific
  closure bundle and expected digest linked to the cited claim in the reviewed
  tree") and every historical conjunct preserved verbatim — the sealing,
  acceptance and state-gate ceremony is the lead's after independent
  acceptance. **No transition submitted, no history invented.**
- [x] 4.3 Lead handoff items recorded at the end of evidence.md (stamp,
  checksum regeneration, expected-counts rows, the two routed contract
  questions, the shared-test conflict, and a wave-1 hygiene-test breakage this
  lane observed but does not own).

## Verification receipts

```text
PYTHONPATH=.:tests HUB_COHERENCE_SIGNER_KEY=a*64… python3 -m pytest \
  $(tr '\n' ' ' < evidence-nodes.txt) -q                       62 passed

python3 -m pytest tests/test_coh_ctx_ev_qualification.py -q              6 passed
python3 -m pytest tests/test_coh_ev_qualification.py -q                  4 passed
python3 -m pytest tests/test_game_reg_qualification.py -q                4 passed

python3 -m pytest tests/test_game_regression.py tests/test_log_failure.py \
  tests/test_gate_overlay.py tests/test_failure_registry_check.py \
  tests/test_game_session_start.py -q                          101 passed
python3 -m pytest tests/test_regression_check.py tests/test_diff_pattern_allow.py \
  tests/test_scene_inventory.py -q                              66 passed

python3 -m pytest tests -q (full suite)              1945 passed, 1 xfailed,
                                                     1 FAILED (not this lane:
                                                     wave-1 evidence docs — see
                                                     lead items)

python3 scripts/regression_check.py --staged --pre-commit            exit 0
python3 scripts/regression_check.py --unstaged --pre-commit          exit 0
node scripts/guardrails-scan.mjs                                     clean
node scripts/semantic-scan.mjs                                       clean
bash scripts/silent-success-scan.sh                                  OK
node scripts/schema-health-check.mjs                                 SKIPPED
                                                                     (no DB)
```

One failure-registry entry carries `fix_commit: "pending"` (lead stamps).
`CHECKSUMS.sha256` must be regenerated at final head (this lane changed
`scripts/game_regression.py`). `tests/expected-counts.json` was NOT touched;
needed rows are listed in evidence.md for the lead. No commits, no pushes,
no ledger rows, no spec `Status:` edits.

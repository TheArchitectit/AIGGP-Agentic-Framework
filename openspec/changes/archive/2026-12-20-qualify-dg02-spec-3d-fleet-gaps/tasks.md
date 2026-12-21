# Tasks

## 1. Spec-platform evidence

- [x] 1.1 Compare CLI and marker-parser IDs per main capability, and exercise malformed specs and missing markers through the CI gate (`spec-fmt-01`). `python3 scripts/spec_id_inventory.py ./node_modules/.bin/openspec` (pinned 1.14.3) reports `PASS (69 capabilities, 272 requirements)`; `bash scripts/specs-validate-negative-control.sh` passes; disposable-tree probes make `openspec validate --all --strict` exit 1 naming `Spec must have a Purpose section` and the inventory gate exit 1 naming `spec-platform: … missing ID marker immediately below the requirement heading`. Honest nuance: the marker gate alone is advisory (329 → 328 requirements) — the dual-parser inventory is the hard catch. Controls: `tests/test_spec_platform_qualification.py::TestDualParserAgreement` (3 nodes).
- [x] 1.2 Exercise completed-change debt detection and an archive, publication, strict revalidation and traceability cycle in a disposable tree (`spec-fmt-02`). `openspec list` shows three `✓ Complete` lingerers (process debt); archiving `dg-02-evidence-ledger-reconciliation` publishes `+ 1` into `spec-state-ledger`, moves the change to `changes/archive/`, clears the debt entry, and strict revalidation runs `99 passed, 0 failed` with a traceability re-run. The `qualify-dg02-reconciliation-proof-gaps` archive was exercised too and its strict revalidation **refused** the placeholder Purpose and two >500-char requirement texts publication produced — the revalidation is a real gate. A change missing `tasks.md` is not refused by strict validation but is marked `No tasks` by `openspec list` (the scenario's own surface). Control: `TestArchivePublicationLifecycle::test_a_completed_change_lingers_as_debt_then_archives_with_revalidation`.
- [x] 1.3 Verify active-change authority documentation and stacked-change dependency and publication order in both proposals (`spec-fmt-03`). AGENTS.md's authority policy is pinned by `TestChangeLocalAuthorityDocumentation`; a disposable stacked pair whose **both** proposals carry DEP-style entries publishes predecessor-first then successor (each with strict revalidation + traceability re-run) under `TestStackedChangeOrder`. **Named gap:** the real tree has no DEP-style entry in any active proposal while three unarchived changes stack on `hub-architecture` — records in other packages' proposals, outside this package's write scope; routed to the lead.

## 2. 3D subject and consumer evidence

- [x] 2.1 Bind composite part mutation and digest results to the historical requirement evidence (`coh-3d-01`). New controls recompute the composite digest as the canonical-profile digest over the part manifest and show a one-byte scene mutation changes identity and unbinds the prior result at the consumer (`candidate-digest-mismatch` on a valid pre-mutation attestation). The binding to accepted historical evidence is the acceptance conjunct — sealed bundle + independent acceptance is the lead's ceremony. Nodes: `tests/test_hub_coherence_3d_qualification.py::TestCompositePartIdentity` (2) + the three `TestWorldBundleManifest` nodes.
- [x] 2.2 Verify repair invalidation and exact-subject promotion through a consumer, including rejection of the old attestation (`coh-3d-02`). Through `attest.verify_promotion` — the exact entry the downstream delivery consumer calls: the pre-repair attestation is valid for D1 but cannot advance D2; only the exact D2 digest promotes (D1's and a third digest refused). Consumer **policy** qualification remains coordinated with [`qualify-dg02-hub-integration-gaps`](../qualify-dg02-hub-integration-gaps/tasks.md) task 3.2 (coh-int-03/04) and is not duplicated. Node: `TestExactSubjectPromotion::test_the_promotion_consumer_refuses_the_old_attestation_and_promotes_only_the_exact_subject`.
- [x] 2.3 Exercise the common result schema and promotion decision path across code and 3D subjects, including applicable advisory policy (`coh-3d-03`). One module-level consumer decision function advances both a code PASS and a 3D PASS to their exact subject digests over one schema (no subject-kind key anywhere in the result contract or `result.decide`'s signature); advisory acceptance is stage-aware and kind-blind (stage 1 ADVISORY-held, stage 2 FAIL-halt for both kinds; unpinned advisory at stage 4 held). Nodes: `TestOneConsumerDecisionPath` (2) + `test_common_contract_handles_code_and_3d_identically` + `test_unpinned_vision_observation_is_advisory_even_at_stage_4`.
- [x] 2.4 Verify pinned capture configuration identity and no evaluator rendering or simulation (`coh-3d-04`). The capture record's config digest equals the pinned file's real digest, the manifest binds it, and the evaluated run's findings record which capture identity they evaluated; a structural AST control proves `hub/coherence/evaluators.py` imports no renderer, simulator, subprocess or socket. Nodes: `TestCaptureIdentity` (2) + the two `TestDeclaredCapturesNoEvaluatorRender` nodes.

## 3. Fleet adapter and channel evidence

- [x] 3.1 Reject `*args` and `**kwargs` parameter kinds when used to satisfy any required named parameter, including catch-all parameters themselves named `digest`, `registration_ref`, `operation_key`, `policy`, or `instance_id`. Test positive concrete signatures and negative parameter kinds without invoking adapter methods (`fleet-007-01`). **Red-first defect fixed:** `check_contract` accepted `**digest`/`*operation_key`-style catch-alls (reproduced at `d05eb6c`; the new module fails `22 failed, 7 passed` against the `HEAD` checker, `RED_FIRST_EXIT=1`). The checker now rejects `VAR_POSITIONAL`/`VAR_KEYWORD` for all ten (call, required-name) pairs; positive named kinds still pass and nothing is called. Because the fix touched the over-hard `adapters.py`, the contract block moved unchanged into `adapter_contract.py` with full re-exports (the `operation_catalog.py` precedent) — `0 over hard limit` afterwards. Registry: `FAIL-374ada1b`, `fix_commit: pending` (lead stamps).
- [x] 3.2 Qualify typed failure redaction, immutable image pins, warm-stock constraints and ephemeral job commands against all specified scenarios (`fleet-007-02`, `fleet-007-03`, `fleet-007-04`). Every scenario mapped to node IDs in `evidence.md`; the one diagnostic the old suite did not assert (an unknown-kind refusal naming all eight kinds) gained a control. **Named residual:** fleet-007-03's "an instance from another image" request-path refusal has no implementing entry (no constructor binds `EphemeralInstance` to a `Pool`); the implemented image-identity refusals are proven. The runtime lifecycle is qualified separately (`test_lifecycle_v1.py`); a live container runtime is NOT_RUN (none on this host).
- [x] 3.3 Qualify the no-outbound-channel boundary, including import and runtime behavior and the host-initiated call-in path (`fleet-004-01`). New controls feed the REAL structural test a channel source with each of four network imports added (extraction-shape copy; unmutated baseline first) and require the failure to name the import; run a real enroll → report → accept round trip under a `socket.*` audit hook with zero network events; and read the real public API for locator-shaped names. Nodes: `fleet-manager/tests/test_channel_boundary_qualification_v1.py` (3) + `TestTheChannelHasNoTransport` (2) + `TestSignature::test_a_signed_report_is_accepted_and_returns_its_body`.
- [x] 3.4 Establish reviewable source and test provenance for rows 116–120 and independently validate requirement-specific evidence bundles and expected digests before submitting any state transition. Assessed batch-010 (README, disposition, evidence manifest `sha256:b4156064…`, test receipt), the `docs/qa/` narratives and the archived `2026-11-06-add-fleet-manager-*` designs. Every row's citation is empty and provenance is rejected; no accepted requirement-specific historical bundle or expected digest exists. Current source/test markers and exact node IDs are recorded in `evidence.md`. **All five rows (DG02-U-116..120) remain UNPROVEN permanently; no transition is submitted and no history was invented.**

## Verification receipts

See [evidence.md](evidence.md) for exact commands, node IDs, red-first output,
file SHA-256 values, gate results and per-row absent conjuncts. Summary:

```text
PYTHONPATH=.:fleet-manager python3 -m pytest \
  fleet-manager/tests/test_adapters_v1.py \
  fleet-manager/tests/test_adapters_qualification_v1.py -p no:cacheprovider -q
71 passed, 111 subtests passed

PYTHONPATH=.:fleet-manager python3 -m pytest \
  fleet-manager/tests/test_channel_v1.py \
  fleet-manager/tests/test_channel_qualification_v1.py \
  fleet-manager/tests/test_channel_boundary_qualification_v1.py -p no:cacheprovider -q
62 passed, 140 subtests passed

python3 -m pytest tests/test_hub_coherence_3d_slice.py \
  tests/test_hub_coherence_3d_qualification.py -p no:cacheprovider -q
19 passed, 14 subtests passed

python3 -m pytest tests/test_spec_traceability.py \
  tests/test_spec_platform_qualification.py -p no:cacheprovider -q
32 passed, 8 subtests passed

PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
490 passed, 622 subtests passed

PYTHONPATH=.:fleet-manager python3 -m pytest \
  $(tr '\n' ' ' < evidence-nodes.txt) -p no:cacheprovider -q
77 passed, 219 subtests passed
```

Failure-registry entry `FAIL-374ada1b` carries `fix_commit: "pending"`; the
lead must stamp the landing SHA. **Also lead action (pre-existing debt from
`5a8cd35`, outside this package):** `python3 scripts/gen-checksums.py verify`
fails because `CHECKSUMS.sha256` holds a stale digest for
`scripts/runner-enroll.sh`; run `python3 scripts/gen-checksums.py generate` in
the landing commit. No commits, no pushes, no ledger rows, no spec `Status:`
edits.

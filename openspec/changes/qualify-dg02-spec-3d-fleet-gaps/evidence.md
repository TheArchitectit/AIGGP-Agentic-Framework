# Evidence — spec platform, 3D subjects and fleet adapter/channel qualification (2026-12-05)

Working head `d05eb6c1a68c5205eb14908602d4e98c5f2be082` plus the uncommitted
qualification delta. Python 3.14.10. Pinned OpenSpec CLI `@fission-ai/openspec`
1.14.3 (the exact pin `.github/workflows/ci.yml` installs). Runs at
2026-12-05T04:1x–05:2xZ. This record qualifies current behavior for rows
109–120 and **proposes no ledger transition**. The lead performs any ceremony
after independent acceptance.

## Row map and the campaign rule

Five rows carry the sealed historical-provenance conjunct "The historical
record cites no implementation path or commit range; provenance remains
rejected." (their `citation` is empty). Per the campaign triage's
historical-provenance class and the DG-02 design rule ("Historical evidence is
absent → preserve UNPROVEN and name the absent conjunct"), **DG02-U-116..120
remain UNPROVEN permanently** — no test creates history. The other seven rows
are qualification-type: their named behavioral gaps are established at the
recorded SHA below, and their acceptance conjunct ("No accepted
requirement-specific historical bundle and expected digest were discovered.")
closes only through the lead's sealed bundle + independent acceptance + ledger
row, which this package does not perform.

| Row | Req | First sealed conjunct | Disposition of the behavioral part |
|---|---|---|---|
| DG02-U-109 | spec-fmt-01 | "Exercise malformed specs and missing IDs through the CI gate and retain requirement-specific historical proof." | **PROVABLE-and-proven** (gate exercises below); "retain requirement-specific historical proof" is the acceptance/bundle conjunct — lead ceremony |
| DG02-U-110 | spec-fmt-02 | "The reviewed tests do not establish the full archive, publication and revalidation lifecycle." | **PROVABLE-and-proven** — full lifecycle exercised with the real CLI (below) |
| DG02-U-111 | spec-fmt-03 | "The reviewed tests do not establish stacked-change dependencies and publication order in both proposals." | **PROVABLE-but-gap-remains** — exercised end to end on a disposable pair; the real tree records no DEP-style entries (named gap below) |
| DG02-U-112 | coh-3d-01 | "The historical claim lacks an accepted row-specific evidence bundle and digest." | Bundle content **established** (part-mutation/digest controls); the conjunct is the acceptance conjunct — lead ceremony |
| DG02-U-113 | coh-3d-02 | "Bind the requirement to accepted historical evidence and qualify the actual downstream promotion consumer." | Downstream promotion consumer **PROVABLE-and-proven**; "bind to accepted historical evidence" is the acceptance conjunct |
| DG02-U-114 | coh-3d-03 | "Demonstrate one consumer decision path and applicable advisory policy end to end." | **PROVABLE-and-proven** (below) |
| DG02-U-115 | coh-3d-04 | "The cited historical claim lacks an accepted requirement-specific evidence bundle." | Bundle content **established** (capture identity + no-render controls); the conjunct is the acceptance conjunct |
| DG02-U-116 | fleet-007-01 | "Reject catch-all parameter kinds for required names. The historical record has no cited implementation path or accepted bundle." | **PROVABLE-and-proven** — red-first fix + controls; the historical clause stays absent |
| DG02-U-117 | fleet-007-02 | "The historical record has no cited implementation path or accepted bundle; current tests do not repair that provenance." | Typed-failure surface **proven** (new + existing controls); provenance stays absent |
| DG02-U-118 | fleet-007-03 | "The historical record has no cited implementation path or accepted bundle; current tests do not establish a historical run." | **PROVABLE-but-gap-remains** — pins proven; the "instance from another image" request-path refusal has no implementing entry (named below) |
| DG02-U-119 | fleet-007-04 | "The historical record has no cited implementation path or accepted bundle; qualify actual runtime lifecycle separately." | Warm/ephemeral model **proven**; the runtime lifecycle model proven separately (`test_lifecycle_v1.py`); a live container runtime is **NOT_RUN** (none on this host) |
| DG02-U-120 | fleet-004-01 | "The historical record has no cited implementation path or accepted bundle; prove the host-initiated path and runtime boundary." | **PROVABLE-and-proven** — guard mutation, runtime audit-hook round trip, no-locator API (below) |

## Red-first: the fleet-007-01 defect, reproduced before any change

The sealed batch-010 observation (DG02-U-116): "Synthetic adapters using
`**digest` or `**registration_ref` were accepted as satisfying those required
names; an unnamed `**kwargs` adapter was rejected." At `d05eb6c` the real
`check_contract()` tested required names by parameter-dict membership only
(`if wanted not in parameters`), so a catch-all literally named after a
required name passed:

```text
$ PYTHONPATH=.:fleet-manager python3 - <<'EOF'   # probes at the unmodified tree
... def ensure_image(self, operation_key, **digest) ...
DEFECT CONFIRMED: adapter accepted -> AdapterContract(runtime=<Runtime.PODMAN ...>)
... def mark_drain(self, **operation_key) ...
DEFECT CONFIRMED: adapter accepted -> ...
... def ensure_image(self, *digest, operation_key=None) ...
DEFECT CONFIRMED (var-positional): adapter accepted -> ...
EOF
```

The new qualification module, run first against the unmodified tree (identical
to `HEAD`'s `adapters.py`), and re-run after the fix against a throwaway copy
carrying the `HEAD` version:

```text
$ PYTHONPATH=<tmp>/fleet-manager python3 -m pytest \
    <tmp>/fleet-manager/tests/test_adapters_qualification_v1.py \
    -p no:cacheprovider -q
22 failed, 7 passed, 34 subtests passed in 0.11s
RED_FIRST_EXIT=1
```

All twenty `SUBFAILED` rows are the ten (call, required-name) pairs in both
catch-all kinds — e.g.
`SUBFAILED(call='cancel_or_timeout', parameter='policy')` — and the two whole-
adapter controls failed because `check_contract` **accepted** an adapter whose
every required name was a catch-all. (The first red run at the untouched tree
reported `22 failed, 6 passed, 30 subtests passed`; the seventh pass is the
fleet-007-02 diagnostic control added afterwards, which does not depend on the
fix.)

### The fix

`check_contract()` now refuses a required name satisfied only by
`inspect.Parameter.VAR_POSITIONAL` or `VAR_KEYWORD`, naming the call and the
parameter ("`ensure_image`: parameter 'digest' is a catch-all and does not
satisfy the contract"). Concrete named parameters in both named kinds still
satisfy, `**kwargs` still satisfies nothing, and the checker still never
enters a candidate method (the generated methods raise if called).

The fix is small but `adapters.py` was already over the size hard limit
(628 lines) and the diff touched it, which the size gate blocks (measured:
`1 over hard limit (blocks commit)` before the split). Following the
`operation_catalog.py` precedent, the contract block (calls, required
parameters, typed failures, `check_contract`) moved **unchanged** into
`fleet-manager/fleet_manager/adapter_contract.py` (290 lines) and
`adapters.py` (387 lines) re-exports every name, so `fleet_manager.adapters`
keeps its full public surface (`__init__.py`, `lifecycle.py` and every test
import unchanged). The gate then reports `0 over hard limit`.

## Files

| File | Change | sha256 |
|---|---|---|
| `fleet-manager/fleet_manager/adapters.py` | catch-all kind rejection (the fix) + contract block moved out and re-exported unchanged | `2d6313851dbccc16b0e1ccb4f70effb67460290ecddc271ac9a16382fbee2f9f` |
| `fleet-manager/fleet_manager/adapter_contract.py` | new: the moved contract block with the fix | `3c5cf0895c537b9209a24ebe6a30428dcf6ebf4eb46d622f3dfec9f142c4706c` |
| `fleet-manager/tests/test_adapters_qualification_v1.py` | new: 8 controls (catch-all kinds per pair, positive kinds, one-naming refusal, eight-kind diagnostic) | `ac158e1566ac156ad98cb1d23e95f928c1106de12842c261aa27c0a5d1132dca` |
| `fleet-manager/tests/test_channel_boundary_qualification_v1.py` | new: 3 controls (guard mutation naming, runtime audit-hook round trip, no-locator API) | `edceb6127e67492c2fdd7c6e82e290a3548ac23cc77694f02d42886e7544a28a` |
| `tests/test_hub_coherence_3d_qualification.py` | new: 7 controls (composite identity, exact-subject promotion, one decision path + advisory, capture identity, no-render) | `a05dc19232a57b7eca3a1539147939bb53ea5079c4188cb403f8c02cf0982499` |
| `tests/test_spec_platform_qualification.py` | new: 6 controls (dual-parser agreement, malformed/dropped-marker probes, archive lifecycle, stacked order, authority documentation) | `c3ab8eba22ac8e03266e696a12e7037ce4d50f36c610ed73042f7404467ff7b9` |
| `tests/expected-counts.json` | registered `test_hub_coherence_3d_qualification` (6) and `test_spec_platform_qualification` (5); every other floor untouched | `65366cddb8c8a17835e95faf635e6a9379107f775e583b0cabfcb7cd42aee0e5` |
| `.guardrails/failure-registry.jsonl` | append-only: `FAIL-374ada1b` | `df55482fa1d98d5d3744a1825f0bc9be43952d729f3cf4233264158ab436e6e7` |

No spec `Status:` line, `openspec/state-ledger.jsonl`, or other change package
was touched. `test_adapters_v1.py`, `test_channel_v1.py`,
`test_lifecycle_v1.py`, `test_hub_coherence_3d_slice.py` and
`test_spec_traceability.py` are unmodified.

## Behavioral qualification — commands and results

Repo-documented invocations, from the repository root:

```text
$ PYTHONPATH=.:fleet-manager python3 -m pytest \
    fleet-manager/tests/test_adapters_v1.py \
    fleet-manager/tests/test_adapters_qualification_v1.py -p no:cacheprovider -q
71 passed, 111 subtests passed in 0.08s

$ PYTHONPATH=.:fleet-manager python3 -m pytest \
    fleet-manager/tests/test_channel_v1.py \
    fleet-manager/tests/test_channel_qualification_v1.py \
    fleet-manager/tests/test_channel_boundary_qualification_v1.py -p no:cacheprovider -q
62 passed, 140 subtests passed in 1.30s

$ python3 -m pytest tests/test_hub_coherence_3d_slice.py \
    tests/test_hub_coherence_3d_qualification.py -p no:cacheprovider -q
19 passed, 14 subtests passed in 1.74s

$ python3 -m pytest tests/test_spec_traceability.py \
    tests/test_spec_platform_qualification.py -p no:cacheprovider -q
32 passed, 8 subtests passed in 52.49s   (CLI-bound; the pinned binary was present)

$ PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
490 passed, 622 subtests passed in 12.78s   (477 before this delta)

$ PYTHONPATH=.:fleet-manager python3 -m pytest \
    $(tr '\n' ' ' < openspec/changes/qualify-dg02-spec-3d-fleet-gaps/evidence-nodes.txt) \
    -p no:cacheprovider -q
77 passed, 219 subtests passed in 54.89s
```

Every node ID cited below is in
[evidence-nodes.txt](evidence-nodes.txt) and passed in that one selection.

### Exact node IDs by requirement

**fleet-007-01** — catch-all parameter kinds never satisfy a required name;
concrete named kinds still do; checking calls nothing:

```text
fleet-manager/tests/test_adapters_qualification_v1.py::TestCatchAllKindsNeverSatisfyARequiredName::test_the_derived_pairs_are_exactly_the_pinned_contract
fleet-manager/tests/test_adapters_qualification_v1.py::TestCatchAllKindsNeverSatisfyARequiredName::test_a_catch_all_keyword_parameter_never_satisfies_a_required_name
fleet-manager/tests/test_adapters_qualification_v1.py::TestCatchAllKindsNeverSatisfyARequiredName::test_a_var_positional_parameter_never_satisfies_a_required_name
fleet-manager/tests/test_adapters_qualification_v1.py::TestCatchAllKindsNeverSatisfyARequiredName::test_every_required_name_satisfied_only_by_catch_alls_is_one_naming_refusal
fleet-manager/tests/test_adapters_qualification_v1.py::TestCatchAllKindsNeverSatisfyARequiredName::test_an_unnamed_catch_all_satisfies_none_of_the_required_names
fleet-manager/tests/test_adapters_qualification_v1.py::TestCatchAllKindsNeverSatisfyARequiredName::test_the_refusal_of_a_catch_all_shape_reads_shape_and_calls_nothing
fleet-manager/tests/test_adapters_qualification_v1.py::TestConcreteSignaturesStillSatisfy::test_a_named_parameter_satisfies_in_both_named_kinds
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_a_complete_adapter_conforms
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_a_catch_all_signature_does_not_satisfy_a_required_name
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_ensure_image_needs_a_digest_parameter
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_every_mutating_call_needs_an_operation_key
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_cancel_or_timeout_needs_a_policy
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_prove_cleanup_needs_an_instance_id
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_create_runner_asks_for_a_reference_not_the_material
fleet-manager/tests/test_adapters_v1.py::ContractTests::test_checking_does_not_call_the_adapter
```

The catch-all controls cover all ten (call, required-name) pairs —
`ensure_image`/`digest` and `operation_key`, `create_runner`/`registration_ref`
and `operation_key`, `mark_drain`, `destroy_runner` and
`rollback_configuration`/`operation_key`, `cancel_or_timeout`/`policy` and
`operation_key`, `prove_cleanup`/`instance_id` — in `**name`, `*name`, unnamed
`**kwargs`, and both named kinds (positional-or-keyword, keyword-only). The
required pairs are derived from `MUTATING_CALLS`/`REQUIRED_PARAMETERS` and
pinned against a literal list, so contract drift fails visibly.

**fleet-007-02** — typed failures: closed eight-kind enum, refusal names the
eight, credential-shaped detail withheld, type-only classification, empty kind:

```text
fleet-manager/tests/test_adapters_qualification_v1.py::TestTypedFailureDiagnostics::test_an_unknown_kind_refusal_names_every_valid_kind
fleet-manager/tests/test_adapters_v1.py::ErrorTests::test_the_eight_kinds_are_exactly_the_programs
fleet-manager/tests/test_adapters_v1.py::ErrorTests::test_an_unknown_kind_is_refused
fleet-manager/tests/test_adapters_v1.py::ErrorTests::test_a_kind_is_required
fleet-manager/tests/test_adapters_v1.py::ErrorTests::test_the_kind_is_an_enum_not_a_spelling
fleet-manager/tests/test_adapters_v1.py::ErrorTests::test_a_detail_that_looks_like_a_credential_is_withheld
fleet-manager/tests/test_adapters_v1.py::ErrorTests::test_an_unexpected_exception_is_classified_by_type_only
fleet-manager/tests/test_adapters_v1.py::ErrorTests::test_classify_passes_an_adapter_error_through
```

**fleet-007-03** — immutable pins: tag refused as mutable, repository+digest
reference, digest shape, the standard's quadlet binding (runs here; it is
skip-guarded for the extraction shape), and the image-identity refusals that
are implemented:

```text
fleet-manager/tests/test_adapters_v1.py::ImageTests::test_the_standard_digest_is_a_digest
fleet-manager/tests/test_adapters_v1.py::ImageTests::test_the_image_reference_is_repository_plus_digest
fleet-manager/tests/test_adapters_v1.py::ImageTests::test_a_tag_is_refused
fleet-manager/tests/test_adapters_v1.py::ImageTests::test_a_reference_is_not_a_digest
fleet-manager/tests/test_adapters_v1.py::ImageTests::test_a_digest_must_be_lowercase_hex_of_the_right_length
fleet-manager/tests/test_adapters_v1.py::ImageTests::test_the_standard_digest_is_the_digests_the_fleet_runs
fleet-manager/tests/test_adapters_v1.py::WarmPoolTests::test_warm_stock_from_another_image_is_refused
fleet-manager/tests/test_lifecycle_v1.py::CleanupEvidenceTests::test_a_proof_for_another_image_cannot_be_transplanted
```

**Named residual (fleet-007-03's "an instance from another image"):** the
scenario's request-path refusal — "an ephemeral instance is requested for a
pool whose digest is not the one the instance was built from" — has **no
implementing entry** in the package: `EphemeralInstance` carries `pool_id` and
`image_digest` but nothing binds it to a `Pool`, and no request constructor
exists. The implemented image-identity refusals (warm-stock binding naming
both digests; cleanup-proof transplant) are proven above. Adding a
pool-binding request entry is a product decision, not evidence, and is left to
the lead.

**fleet-007-04** — one job per instance, warm means never used, the ephemeral
command; plus the runtime lifecycle model, qualified separately:

```text
fleet-manager/tests/test_adapters_v1.py::WarmPoolTests::test_only_two_states_are_warm
fleet-manager/tests/test_adapters_v1.py::WarmPoolTests::test_a_warm_pool_refuses_used_stock
fleet-manager/tests/test_adapters_v1.py::WarmPoolTests::test_warm_stock_above_the_ceiling_is_refused
fleet-manager/tests/test_adapters_v1.py::WarmPoolTests::test_warm_stock_from_another_pool_is_refused
fleet-manager/tests/test_adapters_v1.py::WarmPoolTests::test_admitting_past_the_ceiling_is_capacity_exhaustion
fleet-manager/tests/test_adapters_v1.py::WarmPoolTests::test_shortfall_and_floor
fleet-manager/tests/test_adapters_v1.py::EphemeralInstanceTests::test_a_job_instance_has_no_work_directory
fleet-manager/tests/test_adapters_v1.py::EphemeralInstanceTests::test_a_job_instance_is_removed_on_exit
fleet-manager/tests/test_adapters_v1.py::EphemeralInstanceTests::test_the_command_mounts_no_durable_volume
fleet-manager/tests/test_adapters_v1.py::EphemeralInstanceTests::test_the_command_never_names_the_registration_material
fleet-manager/tests/test_adapters_v1.py::EphemeralInstanceTests::test_the_command_is_ephemeral_and_named
fleet-manager/tests/test_adapters_v1.py::EphemeralInstanceTests::test_the_command_runs_the_pinned_image
fleet-manager/tests/test_lifecycle_v1.py::OneJobPerInstanceTests::test_an_offered_job_moves_it_to_assigned
fleet-manager/tests/test_lifecycle_v1.py::OneJobPerInstanceTests::test_no_terminal_job_state_is_a_warm_instance_state
```

The actual runtime lifecycle (offer → assigned → running → terminal →
destroyed → proven-clean/quarantined) is the `JobLifecycle` state machine, proven
by `test_lifecycle_v1.py`. A live container runtime (podman/docker) is absent
on this host, so real container start/destroy is **NOT_RUN** — nothing claims
it.

**fleet-004-01** — the manager never initiates: import guard, runtime
boundary, host-initiated call-in:

```text
fleet-manager/tests/test_channel_boundary_qualification_v1.py::TestNetworkImportIsNamedByTheStructuralTest::test_a_network_import_added_to_the_channel_fails_the_guard_naming_it
fleet-manager/tests/test_channel_boundary_qualification_v1.py::TestRuntimeBoundary::test_the_host_initiated_round_trip_touches_no_socket_at_runtime
fleet-manager/tests/test_channel_boundary_qualification_v1.py::TestRuntimeBoundary::test_the_public_api_names_no_network_locator
fleet-manager/tests/test_channel_v1.py::TestTheChannelHasNoTransport::test_the_module_imports_only_what_it_declares
fleet-manager/tests/test_channel_v1.py::TestTheChannelHasNoTransport::test_the_module_never_reads_the_wall_clock
fleet-manager/tests/test_channel_v1.py::TestSignature::test_a_signed_report_is_accepted_and_returns_its_body
```

The mutation control copies the extraction shape (the package plus its
`DECLARED_BUILD_INPUTS`) and feeds the REAL structural test a channel source
with `import socket`, `import urllib.request`, `from http.client import
HTTPConnection` and `import ftplib` added, one at a time; the unmutated copy
passes first, and each mutated run fails **naming the unexpected import**.
The runtime control runs a real enroll → report → accept round trip in a
subprocess under a `socket.*` audit hook: the report is accepted and no
network audit event fires. The API control reads the real public signatures:
no parameter or attribute names a network locator (identity names like
`host_id` are deliberately not locators).

**coh-3d-01** — composite parts individually digestible; identity over the
part manifest; any part change unbinds prior results:

```text
tests/test_hub_coherence_3d_qualification.py::TestCompositePartIdentity::test_the_composite_digest_is_the_canonical_digest_over_the_part_manifest
tests/test_hub_coherence_3d_qualification.py::TestCompositePartIdentity::test_a_part_mutation_changes_identity_and_unbinds_the_prior_result
tests/test_hub_coherence_3d_slice.py::TestWorldBundleManifest::test_composite_manifest_validates_schema_and_binds_all_parts
tests/test_hub_coherence_3d_slice.py::TestWorldBundleManifest::test_one_byte_change_in_any_part_changes_composite_digest
tests/test_hub_coherence_3d_slice.py::TestWorldBundleManifest::test_world_bundle_rejects_missing_descriptor_or_missing_capture_cfg
```

The new controls recompute the composite digest as
`canon.digest_obj("subject-manifest/v1", manifest-minus-digest)` (proving the
canonical-profile computation over the part list), and drive a real PASS run,
mutate the scene by one byte, and show the valid pre-mutation attestation is
refused for the new digest (`candidate-digest-mismatch`) — "prior results no
longer bind".

**coh-3d-02** — repair invalidation and exact-subject promotion through the
actual downstream promotion seam:

```text
tests/test_hub_coherence_3d_qualification.py::TestExactSubjectPromotion::test_the_promotion_consumer_refuses_the_old_attestation_and_promotes_only_the_exact_subject
tests/test_hub_coherence_3d_slice.py::TestBoundedRepairAndCommonContract::test_fixture_g_defective_build_fails_repair_creates_d2_and_old_attestation_refused
```

The downstream consumer entry is `hub.coherence.attest.verify_promotion` —
the exact call the delivery consumer makes (`promotion_rehearsal.evaluate`,
`openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/lab/promotion_rehearsal.py`).
The control runs the real CLI on D1 (defective build, FAIL) and D2 (bounded
repair), then shows: the pre-repair attestation is a *valid* signed record of
D1 (verify_run passes) but cannot advance D2; D2's attestation promotes the
exact subject digest and nothing else (D1's digest and a third digest are both
refused as `candidate-digest-mismatch`). Consumer **policy** qualification
(central advisory policy, changed-candidate invalidation,
signed-but-unevaluated rejection — coh-int-03/04) is
[qualify-dg02-hub-integration-gaps](../archive/2026-12-10-qualify-dg02-hub-integration-gaps/tasks.md)
task 3.2 and is deliberately not duplicated here.

**coh-3d-03** — one consumer decision path and applicable advisory policy end
to end:

```text
tests/test_hub_coherence_3d_qualification.py::TestOneConsumerDecisionPath::test_one_decision_path_advances_a_code_pass_and_a_3d_pass
tests/test_hub_coherence_3d_qualification.py::TestOneConsumerDecisionPath::test_advisory_acceptance_is_stage_aware_and_kind_blind
tests/test_hub_coherence_3d_slice.py::TestBoundedRepairAndCommonContract::test_common_contract_handles_code_and_3d_identically
tests/test_hub_coherence_3d_slice.py::TestVisionObservationPosture::test_unpinned_vision_observation_is_advisory_even_at_stage_4
```

A code subject and a world bundle run through the real CLI and one module-level
consumer decision function (`_consumer_advance`, which reads only the common
result contract): both PASS results advance to their exact subject digest; the
result schemas validate and the key sets are identical, and neither
`result.decide`'s signature nor any result key carries a subject kind. The
advisory run is stage-aware and kind-blind: a BLOCK violation reads ADVISORY
(held, never advanced) at stage 1 and FAIL (halt) at stage 2 **identically**
for code and 3D subjects, and the unpinned-model advisory at stage 4 is held —
never a silent advance and never a halt.

**coh-3d-04** — pinned capture identity in results; evaluators never render or
simulate:

```text
tests/test_hub_coherence_3d_qualification.py::TestCaptureIdentity::test_the_result_records_which_capture_identity_it_evaluated
tests/test_hub_coherence_3d_qualification.py::TestCaptureIdentity::test_no_evaluator_module_imports_a_renderer_or_a_simulator
tests/test_hub_coherence_3d_slice.py::TestDeclaredCapturesNoEvaluatorRender::test_regenerated_capture_under_different_config_changes_identity
tests/test_hub_coherence_3d_slice.py::TestDeclaredCapturesNoEvaluatorRender::test_evaluator_never_invokes_subprocess_or_rendering
```

The capture record's `capture_config_digest` equals the pinned config file's
real digest, the composite manifest binds it in the capture part, and the
evaluated run's findings record that capture configuration identity while the
result binds the exact subject digest. The evaluator module imports no
renderer, simulator, subprocess or socket (structural AST control, on top of
the existing subprocess-refusal control).

**spec-fmt-01** — dual-parser agreement, malformed specs and missing IDs
through the CI gate:

```text
tests/test_spec_platform_qualification.py::TestDualParserAgreement::test_the_cli_and_marker_parsers_agree_on_every_capability
tests/test_spec_platform_qualification.py::TestDualParserAgreement::test_a_malformed_spec_is_refused_by_strict_validation_naming_the_defect
tests/test_spec_platform_qualification.py::TestDualParserAgreement::test_a_dropped_id_marker_fails_the_inventory_gate_naming_the_capability
tests/test_spec_traceability.py::test_specs_without_id_markers_get_honest_diagnostic
tests/test_spec_traceability.py::test_missing_spec_file_is_error
```

Plus the CI gate's own commands run at this head:

```text
$ python3 scripts/spec_id_inventory.py ./node_modules/.bin/openspec
spec ID inventory: PASS (69 capabilities, 272 requirements)

$ bash scripts/specs-validate-negative-control.sh
negative control passed: strict validation refused the malformed fixture,
naming its designed defect (missing ## Purpose), exit 1.
```

Disposable-tree probes (copies of `scripts/` + `openspec/`, the pinned CLI):
a malformed spec staged as `openspec/specs/broken-probe/spec.md` makes
`openspec validate --all --strict` exit 1 naming
`Spec must have a Purpose section` (and not "Unknown item" — the mis-staged-
probe trap); dropping the `<!-- id: spec-fmt-01 -->` marker makes the inventory
gate exit 1 naming `spec-platform: Main specs are CLI-valid and
marker-parseable: missing ID marker immediately below the requirement heading`.
Honest nuance recorded: the marker gate alone is advisory here — the
requirement simply vanishes from its counts (329 → 328) — so the CI step that
hard-catches a dropped marker is the dual-parser inventory, which is exactly
why spec-fmt-01 demands both parsers agree.

**spec-fmt-02** — debt detection and the full archive, publication and
revalidation lifecycle:

```text
tests/test_spec_platform_qualification.py::TestArchivePublicationLifecycle::test_a_completed_change_lingers_as_debt_then_archives_with_revalidation
tests/test_spec_traceability.py::test_change_package_layout_is_discovered
tests/test_spec_traceability.py::test_archived_changes_are_skipped
```

Recorded lifecycle exercise (disposable tree, real CLI):

```text
$ openspec list                      # process debt: complete, unarchived
  qualify-dg02-reconciliation-proof-gaps          ✓ Complete
  qualify-dg02-agent-operations-boundary-gaps     ✓ Complete
  dg-02-evidence-ledger-reconciliation            ✓ Complete

$ openspec archive dg-02-evidence-ledger-reconciliation --yes
Applying changes to openspec/specs/spec-state-ledger/spec.md:
  + 1 added
Specs updated successfully.
Change 'dg-02-evidence-ledger-reconciliation' archived as '2026-12-04-dg-02-evidence-ledger-reconciliation'.

$ openspec validate --all --strict     # main specs re-validated after publication
Totals: 99 passed, 0 failed (99 items)

$ python3 scripts/spec_traceability.py --root .   # traceability re-run
spec-traceability: 141/329 requirements covered
```

Archiving `qualify-dg02-reconciliation-proof-gaps` was exercised too, and its
strict revalidation **refused** what publication produced — two >500-character
requirement texts and the placeholder Purpose of the capability `openspec
archive` creates — which is itself evidence the revalidation step is a real
gate rather than decoration (and that a creating delta must carry a
hand-written `## Purpose`).

The active-change structure clause was probed as well: an active change with
its `tasks.md` removed is **not** refused by `openspec validate --all --strict`
(it reads `✓ change/...`); the visible signal is `openspec list` marking it
`No tasks`. That is the scenario's own surface ("CI's `openspec list` output
makes the state visible"), and it is what the control asserts.

**spec-fmt-03** — active-change authority documentation and stacked-change
dependency/publication order:

```text
tests/test_spec_platform_qualification.py::TestStackedChangeOrder::test_a_stacked_pair_records_its_dependency_and_publication_order_in_both_proposals
tests/test_spec_platform_qualification.py::TestChangeLocalAuthorityDocumentation::test_the_authority_policy_is_documented_in_agents
tests/test_spec_traceability.py::test_id_reused_by_a_delta_is_not_phantom_uncovered
```

`AGENTS.md` carries the change-local authority policy (active deltas are the
authoritative draft; publication at archive time with a traceability re-run;
divergence is not drift). The stacked scenario is exercised end to end on a
disposable pair whose **both** proposals carry DEP-style entries naming the
dependency and the publication order: the predecessor publishes first
(`stack-demo` created with one requirement, strict revalidation green,
traceability re-run), then the successor adds its requirement in the recorded
order (two ids published, revalidation green, traceability re-run), and the
dual-parser inventory agrees on the published capability.

**Named gap (real-tree records):** the real tree contains **no** DEP-style
entry in any active proposal and no declared predecessor dependency, while
three unarchived changes carry deltas for the same capability
(`hub-architecture`: `2026-12-02-ci-daemon-token-lifetime`,
`qualify-monitor-recovery`, `qualify-dg02-hub-integration-gaps`) whose
publication order is therefore undeclared. Recording those entries is a
records change in **other packages' proposals** — outside this package's write
scope — and is left for the lead to route; until then the row's stacked-change
conjunct is gap-remains, not proven.

## Gates

```text
node scripts/guardrails-scan.mjs
  → pattern scan clean; 60 non-blocking warnings (59 pre-existing plus this
    package's `tests.fixtures.coherence` import — the same PREVENT-024
    warning `tests/test_hub_coherence_3d_slice.py` already carries);
    exit 0

python3 scripts/regression_check.py --unstaged --pre-commit
  → no potential regressions; 0 over hard limit; 8 pre-existing oversize
    warnings; 68 soft-limit warnings; exit 0

python3 scripts/failure_registry_check.py
  → 90 merged entries (89 + FAIL-374ada1b); 0 error(s), 0 warning(s); exit 0

python3 scripts/check_manifest_join.py --repo .
  → OK, 1 join agrees in both directions; exit 0

python3 scripts/check_charset.py && python3 scripts/check_encoding.py && \
python3 scripts/check_corruption.py
  → all OK (2098 / 2095 / 2095 text files); exit 0

bash scripts/silent-success-scan.sh
  → OK, 4 enabled families, no unallowlisted markers; exit 0

python3 scripts/spec_traceability.py --root .
  → 281/329 covered; advisory only; exit 0

python3 tests/gen_floors.py
  → OK — 164 suites, 2317 tests (floors hold)

node scripts/semantic-scan.mjs
  → NOT_RUN as evidence: 59 TS/JS files found but the typescript compiler API
    is unavailable, so the gate evaluated nothing (exit 1). Not counted as a
    pass; installing typescript or setting DEVGATE_SEMANTIC_REQUIRED=0 is a
    lead/tooling decision.

node scripts/schema-health-check.mjs
  → skips (no adapter configured); nothing claimed.

python3 scripts/gen-checksums.py verify
  → **FAIL, pre-existing and outside this package's scope:** `CHECKSUMS.sha256`
    records `b1361435…` for `scripts/runner-enroll.sh` while the file as landed
    in `5a8cd35` (the agent-operations change) hashes `2a21a01a…`. None of this
    package's files are in that inventory. **The lead must run
    `python3 scripts/gen-checksums.py generate` in the landing commit** (the
    AGENTS rule for shipped-script changes applies to the change that made
    them).
```

File sizes: `adapter_contract.py` 290 and `adapters.py` 387 (both under the
500 hard limit — the split is why), the new fleet test modules 258/245 and the
new `tests/` modules 328/289 (all under the 600 test hard limit).
`test_adapters_v1.py` (766), `test_lifecycle_v1.py` (761), `channel.py` (754),
`test_operations_v1.py` (714), `model.py` (663), `lifecycle.py` (643) and
`test_channel_v1.py` (635) remain pre-existing oversize warnings and were not
modified.

## Failure-registry entry (lead action required)

One append-only entry was written with `scripts/log_failure.py`:

- `FAIL-374ada1b` (runtime/high) — the adapter contract checker accepted
  catch-all parameters as satisfying required names; regression pattern
  `if wanted not in parameters` scoped to both carrier files
  (`fleet-manager/fleet_manager/adapters.py` and
  `fleet-manager/fleet_manager/adapter_contract.py`, where the checker block
  now lives and contains neither that expression nor any membership-only
  required-name test).

It carries `"fix_commit": "pending"`. **The lead must replace `pending` with
the landing commit SHA** (or stamp it in the landing commit); `pending` is an
allowed placeholder for the gate, not a durable fix reference.

## Historical evidence assessment (task 3.4)

Reviewed for rows 116–120 (DG02-U-116..120, the five fleet-manager rows):

- every row's `citation` is empty and the sealed disposition carries "The
  historical record cites no implementation path or commit range; provenance
  remains rejected.";
- `openspec/changes/archive/2026-12-10-dg-02-evidence-ledger-reconciliation/batches/batch-010/`
  (README, disposition, evidence manifest `sha256:b4156064…`, test receipt) is
  the review record, not an accepted requirement-specific bundle;
- the historical QA narratives under `docs/qa/` and the archived
  `2026-11-06-add-fleet-manager-*` design notes are implementation leads, not
  accepted row-bound evidence with expected digests.

No requirement-specific historical bundle or expected digest was discovered,
recovered, or invented; no citation is filled; no row is proposed for
transition. The acceptance conjunct of rows 109–115 likewise has no accepted
bundle yet: the behavioral content such a bundle needs is what this record and
its node IDs establish, and sealing + independent acceptance is the lead's
ceremony.

## What remains unproven — named absent conjuncts

- **DG02-U-116 / fleet-007-01** — "The historical record cites no
  implementation path or commit range; provenance remains rejected." and "No
  accepted requirement-specific historical bundle and expected digest were
  discovered." (the behavioral conjunct "Reject catch-all parameter kinds for
  required names" is closed behaviorally).
- **DG02-U-117 / fleet-007-02** — the two provenance conjuncts above.
- **DG02-U-118 / fleet-007-03** — the two provenance conjuncts, plus the
  named residual: the "instance from another image" request-path refusal has
  no implementing entry.
- **DG02-U-119 / fleet-007-04** — the two provenance conjuncts; real
  container runtime lifecycle is NOT_RUN (no runtime on this host).
- **DG02-U-120 / fleet-004-01** — the two provenance conjuncts (the
  host-initiated path and runtime boundary are proven behaviorally).
- **DG02-U-109 / spec-fmt-01** — "retain requirement-specific historical
  proof" and the acceptance conjunct.
- **DG02-U-110 / spec-fmt-02** — the acceptance conjunct (the lifecycle
  conjunct is closed behaviorally).
- **DG02-U-111 / spec-fmt-03** — the acceptance conjunct, plus the named
  real-tree records gap: no DEP-style entries exist in any active proposal
  while three unarchived changes stack on `hub-architecture`.
- **DG02-U-112 / coh-3d-01** — the acceptance conjunct ("The historical claim
  lacks an accepted row-specific evidence bundle and digest.").
- **DG02-U-113 / coh-3d-02** — "Bind the requirement to accepted historical
  evidence" (the acceptance conjunct); the downstream promotion consumer is
  qualified.
- **DG02-U-114 / coh-3d-03** — the acceptance conjunct (the decision-path
  conjunct is closed behaviorally).
- **DG02-U-115 / coh-3d-04** — the acceptance conjunct.

No ledger rows, no spec `Status:` edits, no commits, no pushes.

# Evidence — boundary, contract and domain qualification (2026-12-04/05)

This record qualifies the current behavior named by tasks 1.1–2.3 and disposes
of rows 133–144 per the DG-02 campaign rule. It claims nothing the sealed
disposition does not: **no ledger transition is proposed here.** All commands
below ran in `/mnt/data/git/AIGGP-Agentic-Framework` at working head
`be2f1ad80804c5e4c5e030c3595a555e88839075` plus the uncommitted qualification
delta (file SHAs under "Files"). Runs 2026-12-05T02:3x–02:5xZ (Python 3.14.10).

## Row map and the campaign rule

Every one of the twelve rows carries the two sealed provenance conjuncts
"No accepted requirement-specific historical bundle and expected digest were
discovered" and "The historical record cites no implementation path or commit
range; provenance remains rejected." Per the campaign triage's
historical-provenance class and the DG-02 design rule ("Historical evidence is
absent → preserve UNPROVEN and name the absent conjunct"), **all twelve rows
are UNPROVEN permanently.** No test creates history. What this package does is
qualify the behavioral surface at a recorded SHA and name, per row, the absent
conjunct that keeps it open.

| Row | Req | Spec | First conjunct | Disposition of the first conjunct |
|---|---|---|---|---|
| DG02-U-133 | repo-002-04 | fleet-manager-boundary | Bind the historical invocation and the push change range to this requirement. | **UNPROVABLE** (historical binding; push receipt cannot predate the lead's push) |
| DG02-U-134 | repo-003-01 | fleet-manager-contracts | Qualify versioned shape changes and recover historical schema and test provenance. | **Mixed** — shape changes qualified (proven below); historical schema/test provenance **UNPROVABLE** |
| DG02-U-135 | repo-003-02 | fleet-manager-contracts | Bind the version-first diagnostics to the historical implementation and accepted evidence. | **UNPROVABLE** (historical binding) |
| DG02-U-136 | repo-004-01 | fleet-manager-contracts | The producer must satisfy every reason code required by the consumer fixture. | **PROVABLE-and-proven** — red-first fix + measured mutation (below) |
| DG02-U-137 | repo-004-02 | fleet-manager-contracts | Recover the historical producer tests and accepted requirement-specific evidence. | **UNPROVABLE** (historical recovery) |
| DG02-U-138 | repo-004-03 | fleet-manager-contracts | Bind the closed reason enum, conditional evidence rule and schema inventory to historical evidence. | **UNPROVABLE** (historical binding) |
| DG02-U-139 | repo-004-04 | fleet-manager-contracts | Retain a measured rejection of an added undeclared dependency with the historical qualification. | **Mixed** — measured rejection **PROVABLE-and-proven**; "with the historical qualification" **UNPROVABLE** |
| DG02-U-140 | fleet-001-01 | fleet-manager-domain | Bind the historical implementation and behavioral results to the immutable-state claim. | **UNPROVABLE** (historical binding) |
| DG02-U-141 | fleet-001-02 | fleet-manager-domain | Measure the complete required-field inventory and recover accepted historical evidence. | **Mixed** — inventory measured (**proven**); "recover accepted historical evidence" **UNPROVABLE** |
| DG02-U-142 | fleet-001-03 | fleet-manager-domain | Bind these diagnostic and reference checks to the historical claim. | **UNPROVABLE** (historical binding) |
| DG02-U-143 | fleet-001-04 | fleet-manager-domain | Recover the original source and accepted evidence for the eligibility decision. | **UNPROVABLE** (historical recovery) |
| DG02-U-144 | fleet-001-05 | fleet-manager-domain | Bind the historical capacity, drain and rollout transitions to accepted evidence. | **UNPROVABLE** (historical binding) |

The behavioral surface of every row — including the eight whose first conjunct
is purely historical — is qualified at the recorded SHA by the node IDs below
("Behavioral qualification"), so no row's *current* behavior is asserted from
markers or prose.

## Red-first: the repo-004-01 defect, reproduced at HEAD before any change

The sealed batch-012 sensitivity script
(`fleet-manager/scripts/dg02-batch-012-contract-controls.py`, sealed digest
`sha256:cf0035ae…`) ran unmodified at `be2f1ad` **before** the fix:

```text
$ python3 fleet-manager/scripts/dg02-batch-012-contract-controls.py
{
  "baseline":            {"exit_code": 0, "tests_run": 27},
  "extra_required_path": {"exit_code": 1, "tests_run": 27,
                          "diagnostic_checked": "batch_probe_field"},
  "extra_unsupported_reason": {"exit_code": 0, "tests_run": 27,
                          "code": "batch_probe_reason",
                          "declared_in_producer_enum": false}
}
```

Defect confirmed: a consumer fixture requiring a reason code outside the
producer's closed enum left the contract suite **green** (27 passed). This is
the gap the [contracts README](../../../fleet-manager/contracts/v1/README.md)
itself names ("The outstanding test must check every required reason").

## Files

| File | Change | sha256 |
|---|---|---|
| `fleet-manager/tests/test_contracts_v1.py` | producer-satisfies-every-required-reason control (the fix); frozen-v1-surface pin; import-surface diagnostic now names added imports; suite floor made real (count 24 → 30) | `5ee74db04b1cfc751d0b724d326659c9330e4c35ca50d8ca32e494dccb8f4d2b` |
| `fleet-manager/tests/test_model_v1.py` | fleet-001-02 complete pool-field inventory measurement (5 controls) | `16660b64a562cc49e5b2cbb0c2ecf96a7edd2be6429f972f31e980430cbd37c0` |
| `fleet-manager/tests/test_contracts_consumer_controls_v1.py` | new: extracted-copy mutation battery, one measured rejection per control (5 controls) | `a50a1248a9776deac84b28889dad4a870ef1d1d00a1ba472991aea96d0aa6082` |

No production module changed. No fixture, schema, spec, or ledger file changed.
The battery copies the package plus the three declared build inputs into a
throwaway workspace and runs the real suite with `python3 -I`; no mocks.

## Behavioral qualification — exact node IDs and results

Family suites (repo-documented invocation, from the repository root):

```text
$ PYTHONPATH=.:fleet-manager python3 -m pytest \
    fleet-manager/tests/test_contracts_v1.py fleet-manager/tests/test_model_v1.py \
    -p no:cacheprovider -q
71 passed, 46 subtests passed in 1.27s
```

(63 collected before this delta; 71 after — 8 named controls added.)

New controls, all passed:

```text
fleet-manager/tests/test_contracts_v1.py::TestFleetProducerAgainstCoreConsumer::test_every_consumer_required_reason_code_is_satisfiable_by_the_producer
fleet-manager/tests/test_contracts_v1.py::TestV1SurfaceIsFrozen::test_the_v1_schemas_are_frozen_at_their_published_bytes
fleet-manager/tests/test_model_v1.py::TestPoolFieldInventoryMeasurement::test_the_named_inventory_is_exactly_the_model_inventory
fleet-manager/tests/test_model_v1.py::TestPoolFieldInventoryMeasurement::test_every_named_field_is_refused_when_absent_and_only_it_is_named
fleet-manager/tests/test_model_v1.py::TestPoolFieldInventoryMeasurement::test_the_scope_or_is_enforced_by_presence
fleet-manager/tests/test_model_v1.py::TestPoolFieldInventoryMeasurement::test_ephemeral_mode_is_declared_or_defaulted_and_always_true
fleet-manager/tests/test_model_v1.py::TestPoolFieldInventoryMeasurement::test_the_disruption_budget_names_its_missing_field
```

Measured mutation battery (each control: one change in its own extracted copy,
failure asserted for the **intended** reason by output diagnostic):

```text
$ PYTHONPATH=.:fleet-manager python3 -m pytest \
    fleet-manager/tests/test_contracts_consumer_controls_v1.py -p no:cacheprovider -q
5 passed in 6.52s

fleet-manager/tests/test_contracts_consumer_controls_v1.py::ExtractedSuiteControl::test_the_unmutated_extracted_suite_passes
fleet-manager/tests/test_contracts_consumer_controls_v1.py::ExtractedSuiteControl::test_a_consumer_required_path_the_producer_cannot_satisfy_fails_the_suite
fleet-manager/tests/test_contracts_consumer_controls_v1.py::ExtractedSuiteControl::test_a_consumer_reason_code_outside_the_producer_enum_fails_the_suite
fleet-manager/tests/test_contracts_consumer_controls_v1.py::ExtractedSuiteControl::test_an_added_undeclared_core_import_fails_the_suite_naming_the_import
fleet-manager/tests/test_contracts_consumer_controls_v1.py::ExtractedSuiteControl::test_an_in_place_v1_shape_change_fails_the_suite_naming_the_frozen_file
```

Independent post-fix repro of the repo-004-01 mutation (extracted copy, fixture
gains `batch_probe_reason`), captured outside the test runner:

```text
EXIT: 1
Ran 30 tests in 1.189s
FAILED (failures=1)
AssertionError: the core consumer requires reason code 'batch_probe_reason', which
the producer cannot emit: capacity_decision rejected: $.reason.code: 'batch_probe_reason'
not in enum ['capacity', 'policy', 'trust_class', 'unknown_repository',
'invalid_request', 'fleet_unavailable']
```

Red-first sequence for the fix is therefore: defect reproduced at `be2f1ad`
(exit 0 above) → control added → same mutation now fails naming the code.

Existing behavioral surface, re-run and green at this SHA (node IDs are the
rows' named behaviors; classes cited, counts from the run above):

- repo-003-02 version-first diagnostics — `TestVersionDispatch` (6 node IDs,
  incl. `test_a_v2_document_is_refused_as_a_version_problem_only`,
  `test_a_string_version_is_not_coerced`).
- repo-004-02 validated decisions and echoed requests —
  `test_the_producer_refuses_a_request_it_could_not_have_been_given`,
  `test_a_grant_and_an_excuse_in_one_document_is_refused`,
  `test_a_refusal_without_a_reason_is_refused`,
  `test_an_assignment_without_the_assigned_outcome_is_refused`.
- repo-004-03 evidence-bearing receipts, closed reason enum, no commercial
  fields — `test_completed_receipt_meets_the_core_minimum`,
  `test_a_completion_without_evidence_is_not_a_receipt`,
  `test_a_rejected_receipt_needs_no_evidence`,
  `test_a_receipt_digest_that_is_not_sha256_is_refused`,
  `TestEntitlementIsolation::test_no_v1_schema_declares_a_tier_or_entitlement_field`,
  `TestEntitlementIsolation::test_the_schemas_are_closed_so_an_undeclared_field_cannot_cross`.
- repo-004-04 build-input agreement —
  `TestRehearsalDeclaresTheSameBuildInputs::test_the_declared_build_inputs_are_the_pinned_import_surface`
  (plus the new measured rejection above).
- fleet-001-01 immutable transitions, accepted and rejected —
  `TestDesiredStateIsTheManagersAlone` (4 node IDs: new-revision/no-mutation,
  snapshot survival, observation refusal, module-separation source check).
- fleet-001-03 secret-reference diagnostics —
  `test_a_value_shaped_key_is_refused_by_name_without_echoing`,
  `test_a_nested_secret_key_is_refused_by_path`,
  `test_the_secret_profile_must_be_a_reference_not_a_blob` (path named, value
  never echoed).
- fleet-001-04 host eligibility — `TestHostEligibility` (5 node IDs, each
  refusal naming the failing condition).
- fleet-001-05 capacity, drain, rollout — `TestCapacityDrainAndRollout`
  (8 node IDs incl. over-capacity `free 0`, drain-with-work refusal naming the
  outstanding count, rollout-to-current-image refusal).

Regression picture at this delta:

```text
$ PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
457 passed, 420 subtests passed in 10.50s
$ python3 -m pytest tests/test_check_boundary.py -p no:cacheprovider -q
14 passed in 0.57s
```

(The 457 also collects the neighbouring package's in-progress
`test_extraction_phase_controls_v1.py`, which is not this package's work and is
not claimed here.)

## repo-002-04 — boundary gate receipt at this head

```text
$ python3 scripts/check_boundary.py --repo .
[boundary] OK: 46 file(s) under fleet-manager/, all declared; no open-core reference to the boundary
exit 0
```

Clean/violation/unusable-input exits are covered behaviorally by
`tests/test_check_boundary.py` (14 node IDs: `test_clean_tree_exits_zero`,
`test_core_importing_the_boundary_is_a_violation`,
`test_undeclared_file_under_the_boundary_is_a_violation`,
`test_malformed_manifest_exits_two_not_clean`,
`test_separate_license_grant_exits_two`, `test_manifest_path_outside_the_root_exits_two`,
`test_changed_path_in_a_forbidden_root_is_a_violation`, …). The gate runs as a
required CI step ("Package boundary (fleet-manager, REPO-002)",
`.github/workflows/ci.yml`, invoked as `python3 scripts/check_boundary.py --repo .`
then `--changed-base origin/main`). A **push CI receipt covering the intended
change range cannot exist before the lead pushes** — `NOT_RUN`, retained for
the lead's ceremony. The row's named conjunct ("bind the historical invocation
and the push change range") is a historical binding and stays absent.

## Recorded decisions

1. **fleet-001-02 "ephemeral mode".** The requirement body demands "every field
   the program's desired-state model requires", and `Pool.ephemeral` carries a
   model default (`bool = True`), matching `_POOL_OPTIONAL`. The inventory
   measurement therefore records "ephemeral mode" as *declared-or-defaulted,
   const-true enforced* (omitting it yields `ephemeral=True`;
   `ephemeral: false` is refused with the `const true` rule) rather than as a
   key-presence requirement. The measured required-key inventory is exactly the
   22 fields of `documents._POOL_REQUIRED` plus the declared-or
   `allowed_repositories`/`runner_group` and the nested
   `disruption_budget.max_parallel` — bound to the prose inventory by
   `test_the_named_inventory_is_exactly_the_model_inventory`. If the owners
   prefer the strict key-presence reading for `ephemeral`, that is a domain
   behavior change and its own red-first lane, not an evidence edit.
2. **The sealed batch-012 script is immutable and now trips by design.**
   `fleet-manager/scripts/dg02-batch-012-contract-controls.py` encodes the
   pre-fix defect as its expectation (`extra_unsupported_reason` must exit 0).
   After the fix it raises (observed exit 1) instead of measuring the defect.
   Its digest is bound in the sealed batch-012 receipt, so it was **not**
   edited; the permanent battery above supersedes it.
3. **No failure-registry entry.** The defect was an absent contract-suite
   check (a qualification gap), not a runtime regression pattern; the DG-02
   record above is its durable account.

## Gates run at this delta

```text
$ node scripts/guardrails-scan.mjs          → pattern scan clean (59 pre-existing non-blocking warnings)
$ python3 scripts/spec_traceability.py --root . → 281/329 covered (advisory floor, unchanged)
```

File sizes: 527 / 494 / 139 lines — under the 600-line test hard limit.
`regression_check.py --staged` and the remaining pre-commit gates are the
lead's at the head they push; nothing here is staged or committed.

## What remains unproven — named absent conjuncts

Rows 133–144 keep `UNPROVEN` permanently. For each row, the named absent
conjuncts are (1) and (2) verbatim, plus the row's own first conjunct where it
is a historical binding (marked H):

- **DG02-U-133 / repo-002-04** — (H) "Bind the historical invocation and the
  push change range to this requirement."; "No accepted requirement-specific
  historical bundle and expected digest were discovered."; "The historical
  record cites no implementation path or commit range; provenance remains
  rejected."
- **DG02-U-134 / repo-003-01** — "…recover historical schema and test
  provenance" (H, remainder of the first conjunct); (1); (2).
- **DG02-U-135 / repo-003-02** — (H) "Bind the version-first diagnostics to the
  historical implementation and accepted evidence."; (1); (2).
- **DG02-U-136 / repo-004-01** — (1); (2). (First conjunct closed
  behaviorally.)
- **DG02-U-137 / repo-004-02** — (H) "Recover the historical producer tests and
  accepted requirement-specific evidence."; (1); (2).
- **DG02-U-138 / repo-004-03** — (H) "Bind the closed reason enum, conditional
  evidence rule and schema inventory to historical evidence."; (1); (2).
- **DG02-U-139 / repo-004-04** — "…with the historical qualification" (H);
  (1); (2). (Measured rejection closed behaviorally.)
- **DG02-U-140 / fleet-001-01** — (H) "Bind the historical implementation and
  behavioral results to the immutable-state claim."; (1); (2).
- **DG02-U-141 / fleet-001-02** — "…recover accepted historical evidence" (H);
  (1); (2). (Inventory measurement closed behaviorally.)
- **DG02-U-142 / fleet-001-03** — (H) "Bind these diagnostic and reference
  checks to the historical claim."; (1); (2).
- **DG02-U-143 / fleet-001-04** — (H) "Recover the original source and accepted
  evidence for the eligibility decision."; (1); (2).
- **DG02-U-144 / fleet-001-05** — (H) "Bind the historical capacity, drain and
  rollout transitions to accepted evidence."; (1); (2).

where (1) = "No accepted requirement-specific historical bundle and expected
digest were discovered." and (2) = "The historical record cites no
implementation path or commit range; provenance remains rejected."

No requirement-specific historical bundle or expected digest was discovered,
recovered, or invented; no citation is filled; no row is proposed for
transition; the ledger ceremony does not apply to any row in this package.

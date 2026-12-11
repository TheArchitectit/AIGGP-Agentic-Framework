# Evidence — agent channel, operations and boundary qualification (2026-12-05)

Working head `ee148b70e44a046fb762397b7a7bfa7ec579b90e` plus the uncommitted
qualification delta. Python 3.14.10. Runs at 2026-12-05T04:0xZ. This record
qualifies current behavior for rows 121–132 and **proposes no ledger
transition**. The lead performs any ceremony after independent acceptance.

## Row map and the campaign rule

All twelve sealed rows have an empty `citation` and carry both provenance
conjuncts:

1. "No accepted requirement-specific historical bundle and expected digest were discovered."
2. "The historical record cites no implementation path or commit range; provenance remains rejected."

Per the campaign triage's historical-provenance class and the DG-02 design rule
("Historical evidence is absent → preserve UNPROVEN and name the absent
conjunct"), **all twelve rows remain UNPROVEN permanently**. No test creates
history. The table records what the current behavioral surface proves and what
remains absent.

| Row | Req | First sealed conjunct | Disposition of the behavioral part |
|---|---|---|---|
| DG02-U-121 | fleet-004-02 | "The historical citation is empty; accepted row-specific evidence and persistence-boundary proof are missing." | In-memory enrollment/token/key behavior **proven**; durable persistence proof **NOT_RUN** (no store exists) |
| DG02-U-122 | fleet-004-03 | "The historical citation is empty; verifier integration and an accepted row-specific bundle remain unproven." | Canonical-byte/verifier protocol **proven** with the injected verifier; production provider integration **NOT_RUN** (no provider selected) |
| DG02-U-123 | fleet-004-04 | "The historical citation is empty; accepted row evidence and the intended persistence boundary remain unproven." | In-memory replay/freshness ordering **proven**; durable persistence proof **NOT_RUN** |
| DG02-U-124 | fleet-004-05 | "The historical citation is empty; accepted row-specific historical evidence is missing." | Rotation/revocation behavior **proven** |
| DG02-U-125 | fleet-005-01 | "Validate all forbidden names before values and name forbidden parameters even with malformed values." | **PROVABLE-and-proven** — red-first fix; the two historical conjuncts remain |
| DG02-U-126 | fleet-005-02 | "The historical citation is empty and no accepted requirement-specific bundle was found." | Capability/default-deny behavior **proven** |
| DG02-U-127 | fleet-005-03 | "The historical citation is empty and no accepted requirement-specific bundle was found." | Reference/bounds behavior **proven** |
| DG02-U-128 | fleet-005-04 | "The historical citation is empty; accepted historical proof and the intended persistence boundary remain unproven." | In-memory ledger/receipt behavior **proven**; durable persistence proof **NOT_RUN** |
| DG02-U-129 | fleet-005-05 | "The historical citation is empty; accepted requirement-specific historical proof is missing." | Authoritative receipt, mapping and migration behavior **proven** (migration red-first fix) |
| DG02-U-130 | repo-002-01 | "The historical citation is empty and no accepted requirement-specific historical bundle was found." | Boundary coverage/forbidden-root behavior **proven** |
| DG02-U-131 | repo-002-02 | "The historical citation is empty; direct proof of every license and README clause remains unbound." | Manifest/license/README clauses **proven** behaviorally; historical binding remains absent |
| DG02-U-132 | repo-002-03 | "The historical citation is empty; historical CI enforcement and accepted row-specific evidence remain unproven." | Dependency direction and current CI invocation **proven**; historical CI receipt remains absent |

## Red-first: two defects reproduced before any change

### fleet-005-01 — values were inspected before all names

At `ee148b70`, the real `Operation` constructor produced:

```text
(("reason", "x"*513), ("command", None))
  -> operation.parameters[reason]: exceeds 512 characters
(("reason", None), ("command", "y"))
  -> operation.parameters[0]: must be a (name, value) pair of strings
(("command", None),)
  -> operation.parameters[0]: must be a (name, value) pair of strings
```

The forbidden name was not named and the no-remote-shell diagnostic was never
reached. The fix is a two-pass constructor: pass one validates every name
(shape, shell-shaped refusal, kind membership, duplicates) and pass two reads
values. The closed catalogue moved to `operation_catalog.py` and is re-exported
from `operations.py`, so the public import surface is unchanged.

The new qualification module was run against a throwaway copy carrying the
`HEAD` version of `operations.py`:

```text
PYTHONPATH=<tmp>/fleet-manager python3 -m pytest \
  <tmp>/fleet-manager/tests/test_operations_qualification_v1.py \
  -p no:cacheprovider -q
21 failed, 8 passed in 0.09s
RED_FIRST_EXIT=1
```

Failures included all four ordering controls and both migration controls;
representative assertions were `'command' not found in 'operation.parameters[0]:
must be a (name, value) pair of strings'` and the missing `--address`,
`--forge`, `--runner-image`, `--help` table entries.

### fleet-005-05 — the migration test read comments, not accepted options

The old compatibility test parsed only `#   --option` comment lines, so the
six-entry table looked complete while the argument-parsing `case` accepted ten
long options. The table now accounts for all ten (including `--help`; `-h` is
the same option), and `scripts/runner-enroll.sh` documents the four previously
unlisted options in both its option block and `usage()`. The existing
`test_operations_v1.py` was deliberately **not modified**; its documented-set
check now passes because the script documents exactly the table's keys. The
new control reads the `case` labels, asserts exact equality with
`RUNNER_ENROLL_MIGRATION`, and proves a synthetic `--future-option` is named as
uncovered.

## Files

| File | Change | sha256 |
|---|---|---|
| `fleet-manager/fleet_manager/operations.py` | two-pass name/value validation; catalogue re-export | `b06897ffe8c6c52d8678ff29273c54dea4da1d7a31841e3180c193369948ebd1` |
| `fleet-manager/fleet_manager/operation_catalog.py` | new: closed kinds, parameter/subject sets, contract mapping, ten-entry migration table | `f49191d924571f12597907ed074d096e8c4b4d8688bad20d8a86e1a37b3eb245` |
| `fleet-manager/tests/test_channel_qualification_v1.py` | new: 7 channel controls | `b1a70545dbcd63c506e9a3db0a7625c6429aa36e9f69ff5054dd3ce56e4d19e2` |
| `fleet-manager/tests/test_operations_qualification_v1.py` | new: 12 operation/receipt/migration controls | `939cc4bc80c47946f3ab372006438546ccab69ec1c0acc2559484eb361690ad0` |
| `tests/test_check_boundary.py` | 5 new boundary/license/README/CI controls | `b411bd31b16d9eb45e213ef1d8975fb4e6889a930529d164c86ffd06b7e868bf` |
| `scripts/runner-enroll.sh` | documents the four accepted-but-unlisted options | `2a21a01acf16308e11b93794f0fc939cdca5d55b199b2ed6eba79934f4ef9848` |
| `.guardrails/failure-registry.jsonl` | append-only: `FAIL-4e1066fe`, `FAIL-462a7f11` | `2e8d71526f72357273219286c1c8ca62af2e85ba81f5386d81dc82f684f74a2a` |

No spec `Status:` line, `openspec/state-ledger.jsonl`, or other change package
was touched. `test_operations_v1.py` and `test_channel_v1.py` are unmodified.

## Behavioral qualification — commands and results

Repo-documented invocation from the repository root:

```text
$ PYTHONPATH=.:fleet-manager python3 -m pytest \
    fleet-manager/tests/test_channel_v1.py \
    fleet-manager/tests/test_channel_qualification_v1.py \
    -p no:cacheprovider -q
58 passed, 36 subtests passed in 0.07s

$ PYTHONPATH=.:fleet-manager python3 -m pytest \
    fleet-manager/tests/test_operations_v1.py \
    fleet-manager/tests/test_operations_qualification_v1.py \
    -p no:cacheprovider -q
70 passed, 70 subtests passed in 0.08s

$ python3 -m pytest tests/test_check_boundary.py -p no:cacheprovider -q
19 passed in 0.65s

$ PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests \
    -p no:cacheprovider -q
477 passed, 454 subtests passed in 11.21s

$ python3 -m pytest tests/test_check_boundary.py tests/test_runner_enroll.py \
    tests/test_failure_registry_check.py -p no:cacheprovider -q
64 passed in 6.47s

$ python3 scripts/check_boundary.py --repo .
[boundary] OK: 49 file(s) under fleet-manager/, all declared; no open-core reference to the boundary
exit 0
```

Every node ID cited below was also extracted from this file and run as one
selection (98 unique node IDs):

```text
$ PYTHONPATH=.:fleet-manager python3 -m pytest $(tr '\n' ' ' < dg02-evidence-nodes.txt) \
    -p no:cacheprovider -q
98 passed, 78 subtests passed in 0.82s
```

The full fleet run collects neighbouring packages' in-progress qualification
modules; they are not claimed as this package's work.

### Exact node IDs by requirement

Every node below passed in the runs above. Existing suite node IDs are listed
where they are the requirement's behavioral surface; new controls are named
explicitly.

**fleet-004-02** — token binding, expiry, one-time redemption, key uniqueness,
revocation, secret-safe refusal:

```text
fleet-manager/tests/test_channel_qualification_v1.py::TestEnrollmentQualification::test_a_token_binds_its_host_and_pools_and_has_no_document_form
fleet-manager/tests/test_channel_qualification_v1.py::TestEnrollmentQualification::test_a_consumed_token_stays_consumed_after_its_credential_is_revoked
fleet-manager/tests/test_channel_v1.py::TestEnrollment::test_a_token_enrolls_a_host_with_an_active_credential
fleet-manager/tests/test_channel_v1.py::TestEnrollment::test_a_token_cannot_be_redeemed_twice
fleet-manager/tests/test_channel_v1.py::TestEnrollment::test_an_unknown_token_is_refused_without_echoing_it
fleet-manager/tests/test_channel_v1.py::TestEnrollment::test_an_expired_token_is_refused
fleet-manager/tests/test_channel_v1.py::TestEnrollment::test_a_token_cannot_be_redeemed_before_it_was_issued
fleet-manager/tests/test_channel_v1.py::TestEnrollment::test_a_public_key_already_enrolled_is_refused_and_names_the_host
fleet-manager/tests/test_channel_v1.py::TestTokenLifetimes::test_issuing_a_token_refuses_a_lifetime_over_the_maximum
fleet-manager/tests/test_channel_v1.py::TestTokenLifetimes::test_a_generated_token_id_is_random_and_out_of_repr
fleet-manager/tests/test_channel_v1.py::TestRevocation::test_a_revoked_key_cannot_be_enrolled_again_anywhere
```

**fleet-004-03** — canonical signed bytes, malformed/forged reports, exact
verifier result, provider failure:

```text
fleet-manager/tests/test_channel_qualification_v1.py::TestSignatureQualification::test_every_signed_field_changes_the_canonical_bytes
fleet-manager/tests/test_channel_qualification_v1.py::TestSignatureQualification::test_a_report_with_any_signed_field_changed_fails_verification
fleet-manager/tests/test_channel_qualification_v1.py::TestSignatureQualification::test_the_canonical_profile_is_utf8_not_ascii_escaped
fleet-manager/tests/test_channel_v1.py::TestSignature::test_the_signed_bytes_are_the_frozen_canonical_profile
fleet-manager/tests/test_channel_v1.py::TestSignature::test_the_signed_bytes_exclude_the_signature
fleet-manager/tests/test_channel_v1.py::TestSignature::test_a_forged_report_is_refused_and_does_not_consume_its_sequence
fleet-manager/tests/test_channel_v1.py::TestSignature::test_a_verifier_that_raises_is_a_refusal_not_a_crash
fleet-manager/tests/test_channel_v1.py::TestSignature::test_a_verifier_returning_a_truthy_non_bool_is_refused
fleet-manager/tests/test_channel_v1.py::TestDocuments::test_a_body_that_is_not_canonical_text_is_refused
fleet-manager/tests/test_channel_v1.py::TestDocuments::test_a_body_carrying_nan_is_refused
fleet-manager/tests/test_channel_v1.py::TestDocuments::test_an_unknown_field_is_refused
```

**fleet-004-04** — replay, nonce reuse, sequence gaps, freshness,
verification-before-state-update, at the in-memory boundary:

```text
fleet-manager/tests/test_channel_qualification_v1.py::TestReplayBoundaryQualification::test_replay_state_is_scoped_to_one_in_memory_channel
fleet-manager/tests/test_channel_v1.py::TestReplay::test_the_same_report_twice_is_refused_as_a_replay
fleet-manager/tests/test_channel_v1.py::TestReplay::test_a_lower_sequence_is_refused
fleet-manager/tests/test_channel_v1.py::TestReplay::test_a_gap_in_the_sequence_is_accepted
fleet-manager/tests/test_channel_v1.py::TestReplay::test_a_new_sequence_reusing_a_nonce_is_refused
fleet-manager/tests/test_channel_v1.py::TestReplay::test_a_report_older_than_its_lifetime_is_refused
fleet-manager/tests/test_channel_v1.py::TestReplay::test_a_report_issued_beyond_the_clock_skew_is_refused
fleet-manager/tests/test_channel_v1.py::TestReplay::test_a_report_whose_lifetime_exceeds_the_maximum_is_refused
fleet-manager/tests/test_channel_v1.py::TestReplay::test_replay_state_is_per_key_so_rotation_starts_a_fresh_sequence
fleet-manager/tests/test_channel_v1.py::TestSignature::test_a_forged_report_is_refused_and_does_not_consume_its_sequence
```

**fleet-004-05** — rotation overlap, expiration, immediate revocation:

```text
fleet-manager/tests/test_channel_qualification_v1.py::TestRotationRevocationQualification::test_revoking_a_retiring_key_does_not_revoke_the_new_active_key
fleet-manager/tests/test_channel_v1.py::TestRotation::test_rotation_activates_the_new_key_and_retires_the_old_for_a_window
fleet-manager/tests/test_channel_v1.py::TestRotation::test_a_retiring_key_verifies_until_its_window_closes_then_it_does_not
fleet-manager/tests/test_channel_v1.py::TestRotation::test_a_credential_is_not_usable_past_its_absolute_lifetime
fleet-manager/tests/test_channel_v1.py::TestRotation::test_rotation_to_the_same_key_is_refused
fleet-manager/tests/test_channel_v1.py::TestRotation::test_a_revoked_credential_cannot_be_rotated
fleet-manager/tests/test_channel_v1.py::TestRotation::test_rotation_onto_a_key_enrolled_elsewhere_is_refused
fleet-manager/tests/test_channel_v1.py::TestRotation::test_rotation_refuses_a_key_that_is_not_the_active_one
fleet-manager/tests/test_channel_v1.py::TestRevocation::test_revocation_refuses_the_active_key_immediately
fleet-manager/tests/test_channel_v1.py::TestRevocation::test_revocation_refuses_a_retiring_key_immediately
fleet-manager/tests/test_channel_v1.py::TestRevocation::test_revoking_twice_is_refused
```

**fleet-005-01** — every name before any value, forbidden name named with a
malformed value, no value disclosure:

```text
fleet-manager/tests/test_operations_qualification_v1.py::TestForbiddenNamesBeforeValues::test_a_forbidden_name_is_refused_before_an_earlier_value_is_validated
fleet-manager/tests/test_operations_qualification_v1.py::TestForbiddenNamesBeforeValues::test_every_forbidden_name_is_named_with_a_non_string_value
fleet-manager/tests/test_operations_qualification_v1.py::TestForbiddenNamesBeforeValues::test_a_forbidden_name_is_named_even_when_the_pair_is_malformed
fleet-manager/tests/test_operations_qualification_v1.py::TestForbiddenNamesBeforeValues::test_a_permitted_name_with_a_non_string_value_is_still_refused
fleet-manager/tests/test_operations_v1.py::TestOperations::test_a_shell_shaped_parameter_name_is_refused
fleet-manager/tests/test_operations_v1.py::TestOperations::test_a_parameter_that_is_not_of_this_kind_is_refused
fleet-manager/tests/test_operations_v1.py::TestOperations::test_a_missing_required_parameter_is_refused
fleet-manager/tests/test_operations_v1.py::TestOperations::test_an_operation_acts_only_on_the_subjects_it_names
fleet-manager/tests/test_operations_v1.py::TestTheModule::test_the_module_has_no_way_to_execute_anything
```

**fleet-005-02** — default deny, runtime presence, read-only operations,
separate cancellation grant:

```text
fleet-manager/tests/test_operations_qualification_v1.py::TestCapabilityQualification::test_an_allowlisted_operation_still_needs_an_installed_runtime
fleet-manager/tests/test_operations_qualification_v1.py::TestCapabilityQualification::test_observation_is_not_a_free_action
fleet-manager/tests/test_operations_v1.py::TestCapabilities::test_an_empty_capability_set_permits_nothing
fleet-manager/tests/test_operations_v1.py::TestCapabilities::test_a_declared_operation_with_an_adapter_is_permitted
fleet-manager/tests/test_operations_v1.py::TestCapabilities::test_an_agent_with_no_adapter_may_not_be_given_work
fleet-manager/tests/test_operations_v1.py::TestCapabilities::test_cancel_or_timeout_needs_the_explicit_policy
fleet-manager/tests/test_operations_v1.py::TestCapabilities::test_a_read_only_operation_is_still_denied_by_default
```

**fleet-005-03** — credential-shaped refusal, opaque references, bounded
parameters and receipt details:

```text
fleet-manager/tests/test_operations_qualification_v1.py::TestReferenceAndBoundQualification::test_a_registration_reference_must_be_opaque
fleet-manager/tests/test_operations_qualification_v1.py::TestReferenceAndBoundQualification::test_an_evidence_location_beyond_the_cap_is_refused
fleet-manager/tests/test_operations_v1.py::TestOperations::test_a_registration_reference_is_a_reference_not_the_material
fleet-manager/tests/test_operations_v1.py::TestOperations::test_a_parameter_value_that_looks_like_a_credential_is_refused
fleet-manager/tests/test_operations_v1.py::TestOperations::test_a_parameter_value_beyond_the_cap_is_refused
fleet-manager/tests/test_operations_v1.py::TestReceipts::test_a_detail_that_looks_like_a_credential_is_refused
fleet-manager/tests/test_operations_v1.py::TestReceipts::test_a_detail_beyond_the_cap_is_refused
```

**fleet-005-04** — issued-key/host binding, evidence-bearing completion,
idempotent retries, conflicting receipt refusal:

```text
fleet-manager/tests/test_operations_qualification_v1.py::TestReceiptQualification::test_a_conflicting_receipt_leaves_the_first_receipt_standing
fleet-manager/tests/test_operations_v1.py::TestLedger::test_a_receipt_for_an_unissued_key_is_refused
fleet-manager/tests/test_operations_v1.py::TestLedger::test_a_receipt_from_the_wrong_host_is_refused
fleet-manager/tests/test_operations_v1.py::TestLedger::test_one_receipt_is_accepted
fleet-manager/tests/test_operations_v1.py::TestLedger::test_the_same_receipt_twice_is_idempotent
fleet-manager/tests/test_operations_v1.py::TestLedger::test_a_second_receipt_that_says_something_else_is_refused
fleet-manager/tests/test_operations_v1.py::TestLedger::test_a_read_only_operation_has_nothing_to_attest
fleet-manager/tests/test_operations_v1.py::TestReceipts::test_a_completion_without_evidence_is_not_a_receipt
```

**fleet-005-05** — authoritative construction, schema mapping, read-only
exclusion, runner-enrollment migration:

```text
fleet-manager/tests/test_operations_qualification_v1.py::TestAuthoritativeReceiptQualification::test_a_read_only_operation_produces_no_authoritative_receipt
fleet-manager/tests/test_operations_qualification_v1.py::TestAuthoritativeReceiptQualification::test_every_option_the_enrollment_script_accepts_is_migrated
fleet-manager/tests/test_operations_qualification_v1.py::TestAuthoritativeReceiptQualification::test_a_newly_accepted_option_is_named_as_uncovered
fleet-manager/tests/test_operations_v1.py::TestLedger::test_the_authoritative_receipt_is_built_not_forwarded
fleet-manager/tests/test_operations_v1.py::TestLedger::test_the_agent_claim_is_not_the_authoritative_vocabulary
fleet-manager/tests/test_operations_v1.py::TestLedger::test_every_mutating_kind_maps_into_the_contract_vocabulary
fleet-manager/tests/test_operations_v1.py::TestLedger::test_the_mapped_operations_are_in_the_contract_s_enumeration
fleet-manager/tests/test_operations_v1.py::TestRunnerEnrollMigration::test_the_script_s_options_are_all_accounted_for
fleet-manager/tests/test_operations_v1.py::TestRunnerEnrollMigration::test_every_migration_names_where_the_duty_went
```

**repo-002-01** — undeclared files and forbidden changed roots:

```text
tests/test_check_boundary.py::test_undeclared_file_under_the_boundary_is_a_violation
tests/test_check_boundary.py::test_changed_path_in_a_forbidden_root_is_a_violation
tests/test_check_boundary.py::test_clean_tree_exits_zero
tests/test_check_boundary.py::test_declared_glob_covers_a_nested_contract
```

**repo-002-02** — manifest, license and README clauses:

```text
tests/test_check_boundary.py::test_malformed_manifest_exits_two_not_clean
tests/test_check_boundary.py::test_missing_manifest_exits_two_not_clean
tests/test_check_boundary.py::test_separate_license_grant_exits_two
tests/test_check_boundary.py::test_a_license_other_than_bsd_3_clause_exits_two
tests/test_check_boundary.py::test_a_manifest_without_a_license_file_exits_two
tests/test_check_boundary.py::test_manifest_path_outside_the_root_exits_two
tests/test_check_boundary.py::test_the_boundary_readme_states_the_license_and_dependency_rules
```

**repo-002-03** — one-way dependency direction and CI enforcement:

```text
tests/test_check_boundary.py::test_core_importing_the_boundary_is_a_violation
tests/test_check_boundary.py::test_core_naming_a_boundary_path_is_a_violation
tests/test_check_boundary.py::test_boundary_importing_core_is_allowed
tests/test_check_boundary.py::test_an_invocation_site_may_name_the_boundary_but_others_may_not
tests/test_check_boundary.py::test_ci_runs_the_boundary_gate_on_the_change_range
```

## Verifier and persistence boundaries (explicit)

- **Verifier.** `channel.accept()` takes a caller-supplied
  `verifier(public_key, message, signature) -> bool`; the suite's deterministic
  `_verifier` is a protocol double, not a mock of channel logic and not a
  cryptographic provider. The channel requires the result to be exactly `True`,
  refuses a raising provider with "provider refused … does not fall back", and
  commits no replay state on either path. No Ed25519 provider is selected or
  claimed; both repository implementations remain Gate-0 non-authorizing.
- **Persistence.** `AgentChannel` and `OperationLedger` are in-memory state.
  `test_replay_state_is_scoped_to_one_in_memory_channel` makes the boundary
  explicit: a second independent channel has independent replay state. Durable
  storage, cross-restart replay denial, and a store-backed receipt ledger are
  **NOT_RUN** — no store exists, and none is claimed.

## Gates

```text
node scripts/guardrails-scan.mjs
  → pattern scan clean; 59 pre-existing non-blocking warnings; exit 0

python3 scripts/regression_check.py --unstaged --pre-commit
  → no potential regressions; 0 over hard limit; 9 pre-existing oversize
    warnings; 67 soft-limit warnings; exit 0

python3 scripts/failure_registry_check.py
  → 89 merged entries; 0 error(s), 0 warning(s); exit 0

python3 scripts/check_manifest_join.py --repo .
  → OK, 1 join agrees in both directions; exit 0

python3 scripts/check_charset.py && python3 scripts/check_encoding.py && \
python3 scripts/check_corruption.py
  → all OK (2093 / 2091 / 2091 text files); exit 0

bash scripts/silent-success-scan.sh
  → OK, 4 enabled families, no unallowlisted markers; exit 0

python3 scripts/spec_traceability.py --root .
  → 281/329 covered; advisory only; exit 0

node scripts/semantic-scan.mjs
  → NOT_RUN as evidence: 59 TS/JS files found but the typescript compiler API
    is unavailable, so the gate evaluated nothing (exit 1). Not counted as a
    pass; installing typescript or setting DEVGATE_SEMANTIC_REQUIRED=0 is a
    lead/tooling decision.
```

File sizes: `operations.py` 473 (under the 500 hard limit), the new catalogue
130, the two new fleet test modules 238/219, and `test_check_boundary.py` 240
(all under the 600 test hard limit). `test_operations_v1.py` (714) and
`test_channel_v1.py` (635) remain pre-existing oversize warnings and were not
modified.

## Failure-registry entries (lead action required)

Two append-only entries were written with `scripts/log_failure.py`:

- `FAIL-4e1066fe` (runtime/high) — names-before-values defect.
- `FAIL-462a7f11` (test/medium) — migration test read comments instead of
  accepted options.

Both carry `"fix_commit": "pending"`. **The lead must replace `pending` with
the landing commit SHA** (or stamp it in the landing commit); `pending` is an
allowed placeholder for the gate, not a durable fix reference.

## Historical evidence assessment (task 3.2)

Reviewed leads, none of which is an accepted requirement-specific historical
bundle with an expected digest:

- `openspec/changes/archive/2026-12-10-dg-02-evidence-ledger-reconciliation/batches/batch-011/`
  (findings, disposition, test receipt) — records the empty citations and the
  behavioral observations used here.
- `docs/qa/2026-10-24-fleet-manager-agent-channel.md` and
  `docs/qa/2026-10-24-fleet-manager-agent-operations.md` — historical QA
  narrative and mutation tables; not row-bound accepted bundles.
- `docs/qa/2026-10-24-fleet-manager-extraction-rehearsal.md` and the archived
  boundary/agent change designs — implementation leads, not accepted row
  evidence.

No requirement-specific historical bundle or expected digest was discovered,
recovered, or invented; no citation is filled; no row is proposed for
transition.

## What remains unproven — named absent conjuncts

Every row retains conjuncts (1) and (2) verbatim from "Row map". The
row-specific first conjuncts that remain absent are:

- **DG02-U-121 / fleet-004-02** — "accepted row-specific evidence and
  persistence-boundary proof are missing" (durable store; the in-memory
  boundary is proven).
- **DG02-U-122 / fleet-004-03** — "verifier integration … remain[s] unproven"
  (production provider integration; the injected-verifier protocol is proven).
- **DG02-U-123 / fleet-004-04** — "the intended persistence boundary remain[s]
  unproven" (durable store; the in-memory boundary is proven).
- **DG02-U-124 / fleet-004-05** — "accepted row-specific historical evidence
  is missing."
- **DG02-U-125 / fleet-005-01** — first conjunct **closed behaviorally** by
  the red-first controls; only (1) and (2) remain.
- **DG02-U-126 / fleet-005-02** — "no accepted requirement-specific bundle was
  found."
- **DG02-U-127 / fleet-005-03** — "no accepted requirement-specific bundle was
  found."
- **DG02-U-128 / fleet-005-04** — "accepted historical proof and the intended
  persistence boundary remain unproven" (durable store; the in-memory ledger
  is proven).
- **DG02-U-129 / fleet-005-05** — "accepted requirement-specific historical
  proof is missing."
- **DG02-U-130 / repo-002-01** — "no accepted requirement-specific historical
  bundle was found."
- **DG02-U-131 / repo-002-02** — the historical citation is empty; the direct
  license/README proof is now behavioral, but no accepted historical bundle
  exists.
- **DG02-U-132 / repo-002-03** — "historical CI enforcement and accepted
  row-specific evidence remain unproven" (current CI invocation is proven).

No ledger rows, no spec `Status:` edits, no commits, no pushes.
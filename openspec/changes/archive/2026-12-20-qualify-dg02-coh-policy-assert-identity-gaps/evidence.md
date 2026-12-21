# Evidence — coh-policy, coh-assert and coh-identity qualification (2026-12-05)

Working head `d357c7c` plus this uncommitted qualification delta. Python
3.14.10, pytest, no network. Runs at 2026-12-05T17:5x–19:2xZ. This record
qualifies current behavior for rows DG02-U-002..014 and DG02-U-018..022
(18 rows: `coh-pol-01..07`, `coh-assert-01..06`, `coh-id-01..05`) and
**proposes no ledger transition** — the lead performs the sealing ceremony
after independent acceptance. No spec `Status:` line,
`openspec/state-ledger.jsonl`, `tests/expected-counts.json`, or other change
package's directory was touched.

**Shared working tree note:** this repository's working tree is shared with
concurrent lanes (other uncommitted deltas and one in-progress change package
were present during the full-suite runs). Every claim below cites THIS
package's node IDs at the recorded SHA; the full-suite snapshot is reported
with its named non-package failures and their causes.

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
Class labels follow the hub-integration package: **PROVABLE-and-proven** =
every behavioral conjunct the row names is now bound to passing, cited
controls; what remains is the acceptance conjunct, which only the lead's
ceremony closes. **PROVABLE-but-gap-remains** = behavior proven but a named
residual the ceremony does not create. **PRESERVED-UNPROVEN** = a conjunct
that no test on this host can establish.

| Row | Req | First sealed conjunct (verbatim) | Class |
|---|---|---|---|
| DG02-U-002 | coh-pol-01 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (overlay cannot weaken central policy; anti-rollback rejection and grandfather window; the rejected attempt reports as a failed decision in fleet reporting) |
| DG02-U-003 | coh-pol-02 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (control-plane binding refuses substitution with the named `anti-rollback:`/`policy-substitution` refusals and exit 31; forged approval rejected, detached approval binds the exact digest; unauthorized signer fails closed) |
| DG02-U-004 | coh-pol-03 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (advisory expiry escalates per central policy; escalation refusal shapes; advisory age and exception expiry derived from the trusted evaluation time only) |
| DG02-U-005 | coh-pol-04 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (baseline is a fingerprint ceiling, not a count: four-plus-one blocks, one-fixed-one-new at constant count blocks) |
| DG02-U-006 | coh-pol-05 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (severity escalation and recurrence-after-remediation scenarios; the stable-content fingerprint rule and the assertion-version-increment behavior pinned by the new `TestFingerprintContract` control) |
| DG02-U-007 | coh-pol-06 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (wildcard exceptions rejected; a valid exception yields `EXCEPTION-ADVISORY` and never rewrites the outcome; expiry behavior) |
| DG02-U-008 | coh-pol-07 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-but-gap-remains** — promotion binding proven (attestations bind exact subject digests; a changed candidate invalidates the previous result; non-passing never promotes). The row's third conjunct is preserved verbatim below: repository-independent host enforcement (ruleset / required-check) needs live endpoint access this batch does not have |
| DG02-U-009 | coh-assert-01 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (the frozen assertion schema is operational at planning: every required property, shape violations named by path and assertion id, planner rejection before any evaluator runs and before sealing) |
| DG02-U-010 | coh-assert-02 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (identity assertions compare against the approved package value, not mere agreement; empty selectors are UNRESOLVED `selector-empty`, never SATISFIED) |
| DG02-U-011 | coh-assert-03 | "no requirement-specific behavioral test reference discovered under tests/" | **PROVABLE-and-proven after a red-first fix** (new `tests/test_release_claim_qualification.py`; the "manifest for a different build" clause was unenforced — see red-first) |
| DG02-U-012 | coh-assert-04 | "test reference is present but no row-bound passing test result is sealed" | **PROVABLE-and-proven** (planning-time traceability runs first and blocks without evaluators; marker-scan registry half; the post-seal evidence-completeness clause pinned by the new `TestPostSealEvidenceCompleteness` control) |
| DG02-U-013 | coh-assert-05 | "the aggregate focused test run is not an isolated row-specific behavior result" | **PROVABLE-and-proven** (isolated row-bound run of the vision-observation posture nodes: unpinned model output is advisory and can never produce or block a PASS; pinned reproducible rubric replays identically) |
| DG02-U-014 | coh-assert-06 | "no requirement-specific behavioral test reference discovered under tests/" | **PROVABLE-and-proven** (new `tests/test_finding_key_qualification.py`: identical keys across runs, exact three-component derivation, dedupe identity, key load-bearing for baseline fingerprints) |
| DG02-U-018 | coh-id-01 | "the aggregate focused test run is not an isolated row-specific behavior result" | **PROVABLE-and-proven** (isolated golden-vector run: byte-for-byte vectors, profile violations refused, raw-byte LF/CRLF difference; canon profile nodes) |
| DG02-U-019 | coh-id-02 | "the aggregate focused test run is not an isolated row-specific behavior result" | **PROVABLE-and-proven** (isolated mid-run-mutation suite (read-time digests, mutation is ERROR), subject-manifest policy outcomes, traversal/collision rejection naming the offending entry, submodule pins; one scenario nuance named below) |
| DG02-U-020 | coh-id-03 | "no requirement-specific behavioral test reference discovered under tests/" | **PROVABLE-and-proven** (new `tests/test_package_identity_qualification.py`: one normative byte moves the package digest and unbinds prior approvals; informative content digests separately) |
| DG02-U-021 | coh-id-04 | "the aggregate focused test run is not an isolated row-specific behavior result" | **PROVABLE-but-gap-remains** (isolated profile-registry, launch-rejection and undeclared-profile runs; the cross-architecture replay scenario is named NOT_RUN below — single-architecture host) |
| DG02-U-022 | coh-id-05 | "the referenced compute_golden.py fixture script was not run as a row-specific behavioral test; aggregate canonicalization suite is only contextual" | **PROVABLE-and-proven** (new `tests/test_domain_separation_qualification.py` is the row-bound behavioral receipt; the fixture generator is supporting only) |

Every row also carries, verbatim, one acceptance conjunct —
"canonical row-specific evidence bundle and accepted expected digest remain
absent; this batch seal records the review disposition only" (U-002..012) or
"no row-specific canonical evidence bundle and accepted expected digest
discovered; this batch bundle records review integrity only" (U-013..022).
That conjunct is closed only by the lead's ceremony (sealed
requirement-specific bundle with per-test passed records → independent
acceptance → ledger row + spec state edit → state gate). **Nothing here
claims it.** No candidate lifecycle transition is proposed.

## What each missing conjunct needed, and what was done

| Gap class (sealed wording) | Rows | Remedy applied |
|---|---|---|
| "test reference is present but no row-bound passing test result is sealed" | 002–010, 012 | Read the cited tests against the requirement clauses; identify each requirement's own nodes; run them per row in isolation at the recorded SHA; cite exact node IDs. Where a clause had no asserting node, add a control (coh-pol-01 reporting visibility, coh-pol-05 fingerprint contract, coh-assert-04 post-seal completeness) |
| "the aggregate focused test run is not an isolated row-specific behavior result" | 013, 018, 019, 021 | Same: isolated per-row node selections, exact node IDs recorded |
| "no requirement-specific behavioral test reference discovered under tests/" (+ "generic evaluator tests do not close this gap") | 011, 014, 020 | New requirement-specific behavioral controls over real calls; red-first where a fix was forced (011) |
| "the referenced compute_golden.py fixture script was not run as a row-specific behavioral test; aggregate canonicalization suite is only contextual" | 022 | New row-bound behavioral control (the generator is a fixture, not a receipt); generator run recorded as supporting |
| "repository-independent host enforcement (ruleset/required-check/promotion binding) was not inspected; no live endpoint access in this batch" | 008 | **PRESERVED** — promotion binding is bound to passing controls; the ruleset/required-check host enforcement is UNPROVEN absent live endpoint access (named below) |
| acceptance conjuncts | all | **PRESERVED** verbatim — the lead's ceremony |

## Red-first — the release-claim binding defect (DG02-U-011)

The `coh-assert-03` scenario "manifest for a different build" was **not
implemented**: `release_claim_consistency` checked only the degenerate
self-reference (`payload_digest == subject_digest`) and never bound the
manifest's inner payload digest to the payload bytes the subject carries.
The new control was run against the unmodified evaluator first:

```text
python3 -m pytest tests/test_release_claim_qualification.py -q
2 failed, 4 passed in 0.04s
```

Red at HEAD: `test_a_manifest_for_a_different_build_is_violated_with_both_
digests_recorded` — `'SATISFIED' != 'VIOLATED'` (a manifest bound to another
build's payload read SATISFIED) — and `test_the_inner_and_outer_claims_are_
checked_independently` — `'release-payload-mismatch' not found in []`. Green
at HEAD: the self-referential rejection, the missing-manifest floor and the
matching-manifest negative control (the existing degenerate check works).

Fix landed: `hub/coherence/release_claim.py` (new, `# // spec: coh-assert-03`)
carries the binding logic and reuses the shared finding seam
(`evaluators._mk` / `_loc` / `_read_contained_bytes` — not a copy);
`hub/coherence/evaluators.py` delegates through a lazy import (that module is
held under its 500-line hard limit and now sits at 489 lines). After the fix:

```text
python3 -m pytest tests/test_release_claim_qualification.py -q
6 passed in 0.04s
```

## Fixes landed (failure registry, `fix_commit: "pending"` — lead stamps)

| Registry id | Row | Fix |
|---|---|---|
| `FAIL-298d757d` | DG02-U-011 | The release-claim evaluator now binds the manifest's inner `payload_digest` to the raw-byte digest of the subject's build payload (the assertion's `file` subjects) and records `release-payload-mismatch` with BOTH digests when they differ; the self-referential and missing-manifest behavior is unchanged and pinned. |
| `FAIL-7b7e34c7` | DG02-U-008 (exposed by the row run) | `tests/test_hub_coherence_attestation.py` sign/verify nodes passed only when a sibling test had leaked `HUB_COHERENCE_SIGNER_KEY` into `os.environ`; a node-subset run failed `signer-key-not-configured`. Fixed with a module-level setup and a restore-in-finally in the node that exercises the missing key. Node-subset and order-shuffled selections now pass. |

## Per-requirement evidence

Node IDs below are exact pytest node IDs; the full cited set is
[evidence-nodes.txt](evidence-nodes.txt) (214 nodes) with its selection run
in the receipts. Each row's isolated run command is
`python3 -m pytest <the row's nodes> -q -p no:cacheprovider` (child-process
tests carry repo roots explicitly in their fixtures; no restricted-library
environment was required on this host).

### coh-pol-01 — centrally enforced minimums (DG02-U-002)

`tests/test_hub_coherence_antirollback.py` (the whole suite: substitution
attempts refused by contract and by the resolver; rollback rejection with the
named `anti-rollback:` reason prefix; grandfather windows, their expiry, and
malformed-binding refusals; issuance writes the binding),
`tests/test_hub_coherence_conformance.py::TestOverlayCannotWeaken` (an overlay
may strengthen, never weaken: lower severity rejected, a centrally required
assertion cannot be omitted, unapproved evaluator rejected, capability grant
rejected), plus the new
`tests/test_adoption_policy_qualification.py::TestRollbackAttemptVisibility`
(scenario 2's second THEN, "the attempt is visible in fleet reporting": the
real CLI's rejected attempt reports decision `ERROR` — never PASS — through
`report.summarize`, with the attempt named in the run record's
`anti-rollback:` reason; a healthy run reports PASS as the negative control).
**Named boundary:** `report.summarize`'s preserved field set does not carry
the error block, so the attempt is visible in fleet reporting as the failed
decision plus the named reason in the ingested run record — a report-side
error passthrough, if wanted, is a follow-up policy call.
Row run: **27 passed**.

### coh-pol-02 — authenticated policy authority (DG02-U-003)

`tests/test_hub_coherence_antirollback.py::TestSubstitutionAttempt`
(bindingless context rejected at load; the resolver refuses to run without a
binding — `policy-substitution`), `::TestIssuanceWritesTheBinding`,
`tests/test_hub_coherence_exitcodes.py::TestExitCodeSweep::test_31_policy_error`
(policy resolution fails with exit 31, never evaluates against
repository-chosen policy),
`tests/test_hub_coherence_conformance.py::TestFixtureD_Bypass` (unapproved
evaluator rejected at planning; centrally required assertion cannot be
omitted; policy digest mismatch is an error),
`tests/test_package_resolution_qualification.py::TestCohPkg02StructuralValidity::test_repository_declared_approval_state_is_rejected`
(a package whose manifest claims its own approval is a structural violation —
the forged-approval scenario),
`::test_detached_approval_binds_the_exact_package_digest` (approval resolves
from the control-plane record binding the exact digest, never from
repository-declared state), and
`tests/test_hub_coherence_attest.py::TestPipelineEmitsAttestationAndClaim::test_configured_but_unauthorized_signer_fails_closed`
(the approved signer set is authority, not repository input).
Row run: **11 passed**.

### coh-pol-03 — bounded advisory stage (DG02-U-004)

`tests/test_hub_coherence_adoption_policy.py::TestAdvisoryAgeEscalation`
(the scenario: at maximum advisory age with no approved renewal, new AND
existing required violations block per central escalation policy — including
the repository-renewal refusal and expiry measured against the trusted
evaluation time), `::TestAdvisoryEscalationPolicyRefusal` (the cap without an
escalation policy is refused; enumerated consequence; malformed shapes refuse
rather than crash),
`::TestAdvisoryEscalationEndToEnd` (the same through the real CLI), and
`tests/test_hub_coherence_report.py` (advisory age and exception expiry
derived from the context's evaluation time, never the host clock; the
adoption record's owner/start/expiry fields flow through
`advisory_status`/`exception_status`; missing-start is reported as a
violation in the reporting view). The five adoption fields (owner, start
date, expiry, violation baseline, target next stage) are schema-pinned in
`request.schema.json`'s `repository_record` and exercised by these suites and
`tests/test_hub_coherence_issue.py`.
Row run: **30 passed, 11 subtests**.

### coh-pol-04 — no-regression ratchet (DG02-U-005)

`tests/test_hub_coherence_conformance.py::TestFixtureC_Ratchet` (both named
scenarios: four fingerprinted baseline violations plus a fifth blocks even
under a broad numeric budget; one remediated plus one new at constant count
blocks — numeric-count equality is not a pass condition) and
`tests/test_hub_coherence_ladder.py::TestLadderDemo` (stage-two named debt
stays advisory while a new finding blocks; the ladder through an issued
context; expired baseline exception blocks; live exception demotes to
`EXCEPTION-ADVISORY`).
Row run: **11 passed**.

### coh-pol-05 — finding fingerprint definition (DG02-U-006)

`tests/test_hub_coherence_adoption_policy.py::TestRatchetSeverityEscalation`
(scenario 1: a baseline debt whose severity central policy raises blocks or
needs a newly approved expiring exception — it never silently inherits
advisory treatment; downgrade does not escalate; the floor names assertions),
`::TestRatchetRecurrenceAfterRemediation` (scenario 2: a removed baseline
entry whose fingerprint reappears is a new violation and blocks),
`tests/test_ratchet_demo.py` (the real drill over an evidence bundle's
findings, fingerprint-matched), and the new
`tests/test_adoption_policy_qualification.py::TestFingerprintContract` (the
stable-content clause: the fingerprint is `assertion_id|vN|location|class` —
no whole-subject digests, no timestamps — and the schema-defined
version-increment behavior: a new assertion version is a NEW debt identity
that blocks while the unchanged version keeps its shelter).
Row run: **16 passed, 2 subtests**.

### coh-pol-06 — scoped exceptions (DG02-U-007)

`tests/test_hub_coherence_adoption_policy.py::TestFixtureC_Exceptions`
(scenario 2: a valid unexpired exception leaves the ledger entry VIOLATED
with `EXCEPTION-ADVISORY` and the exception identity recorded — the outcome
is never rewritten to SATISFIED; expired exceptions block; scenario 1's
wildcard exception is rejected),
`tests/test_hub_coherence_ladder.py::TestLadderDemo` (wildcard is invalid
policy; expired baseline exception blocks), and
`tests/test_hub_coherence_exitcodes.py::TestRuntimeSchemaValidation::test_exceptions_shape_guard_unit`
(the exception record's attributable/reviewable shape).
Row run: **12 passed**.

### coh-pol-07 — enforcement boundary is external (DG02-U-008)

`tests/test_hub_coherence_attestation.py::TestSignAndVerify::test_statement_digest_matches_decision`
and `::test_verify_fails_on_substituted_digest` (attestations bind exact
subject digests — scenario 2's "result from another candidate" is refused at
verification), and
`tests/test_consumer_policy_qualification.py::test_a_pass_result_promotes_the_exact_subject_digest_at_the_consumer`,
`::test_a_non_passing_decision_never_promotes`,
`::test_a_changed_candidate_invalidates_the_previous_result` (the promotion
consumer binds the exact candidate digest; a changed candidate invalidates
the previous result; only PASS advances).
**Preserved conjunct (verbatim):** "repository-independent host enforcement
(ruleset/required-check/promotion binding) was not inspected; no live
endpoint access in this batch". The promotion-binding half is bound to the
controls above; the ruleset/required-check half — including scenario 1
("workflow deleted" — the missing required check blocks independently of
repository content) — is **UNPROVEN here and stays so** until inspected at a
live host boundary. "Presence of a workflow file in the repository is not
enforcement" is likewise a host-side property.
Row run: **5 passed**.

### coh-assert-01 — assertion schema is operational (DG02-U-009)

`tests/test_hub_coherence_assertion_schema.py` (15 nodes): every required
property and shape rule of the frozen `assertion.schema.json` enforced at
planning (missing owner/requirement ref and every shape violation are
structural errors naming the assertion and the failing path — scenario 1),
unapproved evaluators still rejected behind the schema (the allowlist is
policy, not shape), and the CLI rejects at planning (exit 30, reason names
`assertion.schema.json`) so no evaluation or sealing happens — scenario 2's
"planning fails before execution with a stable reason code".
Row run: **15 passed, 4 subtests**.

### coh-assert-02 — identity assertions compare against approved values (DG02-U-010)

`tests/test_hub_coherence.py::TestEvaluate::test_identity_satisfied`,
`::test_identity_unapproved_consistent` (scenario 1: README and artifact
metadata agreeing on "other" against the approved "widget" is VIOLATED with
expected and observed recorded — agreement is not approval),
`::test_identity_empty_selector_unresolved`,
`::test_empty_selector_ledger_is_unresolved_not_violated`,
`::test_artifact_metadata_empty_selector_unresolved` (scenario 2: a selector
that resolves to nothing is UNRESOLVED `selector-empty`, never SATISFIED),
and `tests/test_hub_coherence_traceability.py::TestTraceabilityMarkerScan::test_missing_subject_root_unresolved`
(a missing subject root is unresolvable input, never a violation).
Row run: **6 passed**.

### coh-assert-03 — release-claim binding order (DG02-U-011)

**New** `tests/test_release_claim_qualification.py` (6 nodes) over the real
package resolver (real digests), the real planner and the real evaluator
runtime: `test_a_manifest_for_a_different_build_is_violated_with_both_
digests_recorded` (scenario 2, red-first fix above — both mismatched digests
recorded), `test_a_self_referential_release_manifest_is_rejected_never_
satisfied` (scenario 1 as worded: the manifest inside the outer subject
claims one digest as both inner payload and outer subject — the circular
claim is recorded VIOLATED per the matrix, never SATISFIED),
`test_one_digest_claimed_for_inner_and_outer_is_rejected_anywhere`,
`test_the_inner_and_outer_claims_are_checked_independently` (binding order:
the inner binding first and on its own; the outer subject stays a separate
digest), `test_a_manifest_bound_to_the_actual_build_payload_satisfies`
(negative control), `test_a_missing_release_manifest_is_never_satisfied`.
Row run: **6 passed** (2 of them red pre-fix — see red-first).

### coh-assert-04 — traceability checks separated by phase (DG02-U-012)

`tests/test_hub_coherence_conformance.py::TestPlanningTraceability`
(scenario: an orphan testable requirement is detected at PLANNING and blocks
before any evaluator runs; unknown requirement references rejected; a
traceable package passes),
`tests/test_hub_coherence_traceability.py` (12 nodes — the registry/marker
half, whose grammar is pinned to the gate's), the evidence-layer receipts
`tests/test_hub_coherence.py::TestEvidence::test_seal_and_verify` and
`::test_tamper_detected`, and the **new**
`tests/test_evidence_completeness_qualification.py` (2 nodes): the
post-execution clause over a REAL CLI run — every violated finding carries
sealed evidence, one object per finding verifies against the run's own
manifest digest, and a bundle missing one finding's object fails
verification. Before this control the clause was guaranteed only by
construction (seal writes one object per finding).
Row run: **20 passed**.

### coh-assert-05 — model-generated advice is non-canonical (DG02-U-013)

`tests/test_hub_coherence_3d_slice.py::TestVisionObservationPosture` (5
nodes): `test_unpinned_vision_observation_is_advisory_even_at_stage_4`
(scenario 1: recorded as advisory evidence only; it never changes an
enforced outcome and never silently becomes an enforced pass),
`test_pinned_reproducible_vision_rubric_participates_and_replays_identically`
(scenario 2: pinned rubric, model digest, inputs and seed replay
identically and may participate under the normal contract),
`test_pin_digest_must_match_the_real_artifact_bytes`,
`test_fabricated_evaluator_digest_cannot_pin`,
`test_pinned_vision_without_artifacts_fails_loudly`.
Row run: **5 passed**.

### coh-assert-06 — finding key stability (DG02-U-014)

**New** `tests/test_finding_key_qualification.py` (4 nodes) over the real
evaluator runtime, real package resolution and the real adoption ladder:
`test_the_same_violation_across_two_runs_carries_the_identical_key`
(scenario), `test_the_key_is_derived_only_from_the_three_deterministic_
components` (exact `assertion_id|location|violation_class` composition — a
timestamp, address or ordering component cannot hide in it),
`test_identical_violations_share_a_key_and_distinct_ones_do_not` (the dedupe
identity, across independent runs),
`test_the_finding_key_is_load_bearing_for_baseline_fingerprinting` (a key
matching a baseline fingerprint is named debt; the same class at another
location is a regression and blocks).
Row run: **4 passed**.

### coh-id-01 — digest and canonicalization profile (DG02-U-018)

`tests/test_hub_coherence_golden.py::TestGoldenVectors` (4 nodes: raw-byte
vectors LF vs CRLF are different content — scenario 2's file-digest half;
canonical bytes and digest byte-for-byte against the frozen vectors —
scenario 1's compatibility contract, where any deviation fails the suite;
role separation; profile violations refused) and
`tests/test_hub_coherence.py::TestCanon` (5 nodes: sorted canonical JSON,
floats and non-int64 integers refused, domain separation, raw-byte LF/CRLF).
Supporting: `tests/fixtures/coherence/compute_golden.py` regenerates
`vectors.json` byte-identically (SHA-256 unchanged; the generator imports
the real `canon` module).
Row run: **9 passed**.

### coh-id-02 — subject manifest (DG02-U-019)

`tests/test_hub_coherence_runtime_mutation.py` (13 nodes — scenario 2: a
subject file changed after its digest was recorded makes the run ERROR
(exit 32 semantics) — replaced, deleted, added, symlink-boundary and
undeclared-read mutations all ERROR, never a mixed-content pass),
`tests/test_hub_coherence_conformance.py::TestSubjectManifestPolicy`
(explicit policy outcomes for exclusions and submodules, recorded not
silently skipped), `::TestFixtureE_Nondeterminism::test_traversal_guard_
layers_each_isolated` (path traversal forms rejected with the offending entry
named — scenario 1's path arm), `::test_symlinked_directory_never_enters_
manifest`, `::test_escaping_symlink_is_classified_as_escape`,
`::test_case_collision_rejected`, `tests/test_hub_coherence_submodule_pin.py`
(7 nodes: pinned commits captured; unresolvable pins named
`submodule-unresolved`, never `submodule-pinned`), and
`tests/test_hub_coherence_exitcodes.py::TestExitCodeSweep::test_30_invalid_input`
(the invalid-input (exit 30) mapping a build-time subject rejection surfaces
through).
**Named nuance:** the scenario's symlink arm is realized in the shipped
policy as a recorded policy event (`symlink-escape`/`symlink-forbidden`
entries with no digest, content excluded, read-time escapes refused as
UNRESOLVED) rather than a build-time exit-30 rejection; the path arm is
rejected naming the entry. The requirement clause ("record explicit policy
outcomes for symlinks, submodules, generated outputs, large files, and
exclusions") matches the shipped behavior; the scenario wording is stricter
for symlinks — flagged for the lead rather than silently reinterpreted.
Row run: **28 passed**.

### coh-id-03 — package normative digest (DG02-U-020)

**New** `tests/test_package_identity_qualification.py` (3 nodes) over the
real package resolver and the real detached-approval hook:
`test_a_single_byte_normative_edit_changes_the_package_digest` (scenario:
one byte of normative content moves the conformance identity),
`test_a_prior_approval_no_longer_binds_after_the_normative_edit` (scenario's
"prior approvals no longer bind" — the rejection names both the stale bound
digest and the resolved digest; an approval bound to the new digest verifies
as the negative control),
`test_informative_content_digests_separately_without_moving_the_identity`
(informative content never moves the normative identity and is digestible
separately as the archive digest).
Cited alongside: `tests/test_hub_coherence_normative.py` (4 nodes —
normative/informative boundary) and
`tests/test_package_resolution_qualification.py::TestCohPkg03ArchiveDigest::test_reclassification_moves_the_digest_and_invalidates_approval`.
Row run: **8 passed**.

### coh-id-04 — image and platform identity (DG02-U-021)

`tests/test_coherence_image_identity.py::TestExecutionProfilesRegistry`
(6 nodes: the real registry loads and validates against its frozen strict
schema; `resolve_profile` distinguishes the executed platform image manifest
digest per profile label; a digest mismatch is refused
(`profile-digest-mismatch`); an undeclared profile is unresolvable
(`undeclared-profile`) — scenario 2's refusal before assertions),
`tests/test_hub_coherence_container.py::TestContainerExec::test_launch_rejection_is_exit30_before_assertions`
(undeclared/mismatched launch inputs are exit 30 BEFORE any assertion runs,
never PASS) and `::test_registry_digest_mismatch_rejected_before_run`,
`tests/test_hub_coherence_attestation.py::TestFailClosed::test_stage2_undeclared_profile_fails_closed`,
and `tests/test_hub_coherence_schema.py::TestErrorEnvelopes::test_successful_result_registry_derived_identity`
(the canonical result carries the registry-derived evaluator image digest
and the platform's manifest digest — the identity fields the requirement
names).
**Named NOT_RUN:** scenario 1's cross-architecture replay (the same subject,
package, policy and context on two supported architectures under a declared
semantic-equivalence profile) needs a second architecture; this host is
single-architecture and no emulation target is provisioned. The equivalence
machinery (registry `semantic_equivalence_group`, per-profile manifest
digests) is exercised; the cross-profile agreement claim is **UNPROVEN
here** and stays so until run on the second architecture.
Row run: **10 passed**.

### coh-id-05 — domain-separated digests (DG02-U-022)

**New** `tests/test_domain_separation_qualification.py` (4 nodes) over the
real canon seam and the real read-time verification seam:
`test_identical_bytes_get_distinct_identities_in_every_role` (the scenario's
crafted bytes — a policy file equal to a subject file — get pairwise distinct
identities across every declared role and all six named kinds),
`test_a_cross_role_substitution_does_not_verify` (a policy-role or
subject-manifest-role identity of the same bytes never verifies where the
file role is recomputed by `manifest.verify_read`, while the same role
passes),
`test_the_subject_identity_cannot_be_forged_from_another_role` (a real built
subject manifest: the recorded subject identity reproduces only under its own
role; the identical payload digested under any other role never equals it),
`test_the_role_vocabulary_is_versioned_and_closed` (every role is
`<kind>/v1`; unversioned, differently versioned and unknown tags are
refused). Cited alongside the golden suite's `test_domain_separation` and
`test_canon_rejects_profile_violations` and
`tests/test_hub_coherence.py::TestCanon::test_domain_separation`.
Row run: **7 passed**.

## File digests (SHA-256)

```text
377d33a2f3993360ba29504b8cbb7a6413f1ea09f30e77b00d474a270dbcaf93  hub/coherence/release_claim.py
c804a617e7fe078e9ef9eca59e277fe6a3cd85a8df68b9bb4ea0cbb901189353  hub/coherence/evaluators.py
4a1188cb9445ec938fad0b4ddd82f2d840b5305adae67a92192ac2e11710c51d  tests/test_release_claim_qualification.py
36022e8cd3302e230ea3887e505433c32b8d1e1c3fc3fb37ef13b2db01e4fbbf  tests/test_finding_key_qualification.py
321e71af7d1ef4803622cc8ca3ab06166f64fe97dbd749fd3f42c40520f18d13  tests/test_package_identity_qualification.py
2f5298afea51209ecda142cc395767035e5d128b06371e576874527a45cf4625  tests/test_domain_separation_qualification.py
30126d1bae2bbf3ebfad1dfdc206bb77d0580747bd449694a8c9ea6b94bd122f  tests/test_adoption_policy_qualification.py
401d348d47bf6af39398e34bcd96508d47a34ff09591dc57dd883a696d0758e0  tests/test_evidence_completeness_qualification.py
1782cd72c8bccef02f947038f4472b8c7702e16eeb654f153321c75054babcb0  tests/test_hub_coherence_attestation.py
```

(`tests/fixtures/coherence/vectors.json` re-hashed unchanged after the
generator run: `f0c4acce…`.)

## Acceptance and historical assessment

None of rows 002–022 carries an accepted requirement-specific historical
bundle with an expected digest. Their review chains cite batch-001/batch-002
disposition rows and review-evidence finding documents — review integrity,
not accepted requirement-specific bundles. Every row's acceptance conjunct is
therefore preserved verbatim (quoted in the row map's footnote above) and is
the ceremony's to close: sealed requirement-specific bundle with per-test
passed records (`scripts/spec_state_gate.py`'s `tests.json` contract) →
independent acceptance → ledger row + spec `Status:` edit in one commit →
state gate. **No transition is submitted here and no history was invented.**
Row DG02-U-008's host-enforcement conjunct is preserved as UNPROVEN
(absent live endpoint access) — no test creates host state.

## Verification receipts

```text
# per-row isolated runs (python3 -m pytest <row nodes> -q -p no:cacheprovider)
DG02-U-002  27 passed                     DG02-U-013   5 passed
DG02-U-003  11 passed                     DG02-U-014   4 passed
DG02-U-004  30 passed, 11 subtests        DG02-U-018   9 passed
DG02-U-005  11 passed                     DG02-U-019  28 passed
DG02-U-006  16 passed, 2 subtests         DG02-U-020   8 passed
DG02-U-007  12 passed                     DG02-U-021  10 passed
DG02-U-008   5 passed                     DG02-U-022   7 passed
DG02-U-009  15 passed, 4 subtests
DG02-U-010   6 passed
DG02-U-011   6 passed                     (2 red pre-fix — red-first above)
DG02-U-012  20 passed

# cited-node selection run (evidence-nodes.txt, 214 nodes)
PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
                                          214 passed, 17 subtests (3.2s)

# full suites (snapshot over the SHARED working tree — see notes)
python3 -m pytest tests -p no:cacheprovider -q
                                          see "Full-suite snapshot" below
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
                                          504 passed, 622 subtests

# gates over this delta
python3 scripts/regression_check.py --all --pre-commit       rc 0 (0 over hard
                                          limit; pre-existing soft warnings)
node scripts/guardrails-scan.mjs                             rc 0
bash scripts/silent-success-scan.sh                          rc 0
node scripts/schema-health-check.mjs                         rc 2 (SKIPPED —
                                          no database configured; not a pass)
node scripts/semantic-scan.mjs                               rc 1 FAIL-CLOSED
                                          (typescript parser absent: the gate
                                          evaluated NOTHING — tooling error)
DEVGATE_SEMANTIC_REQUIRED=0 node scripts/semantic-scan.mjs   rc 0 (explicit
                                          SKIP — evaluated NONE)
python3 scripts/failure_registry_check.py                    rc 0 (119 merged
                                          entries, 0 errors)
python3 tests/gen_floors.py                                  OK — floors hold
python3 scripts/gen-checksums.py generate && … verify        174 checksums,
                                          VERIFY OK
openspec validate qualify-dg02-coh-policy-assert-identity-gaps --type change
                                                             pass (skip_specs)
```

**Full-suite snapshot.** The suite runs a shared working tree (concurrent
lanes' uncommitted deltas were present and changing during the runs). Final
snapshot at 2026-12-05T19:4xZ:

```text
python3 -m pytest tests -p no:cacheprovider -q
2 failed, 2552 passed, 5 skipped, 249 subtests passed in 243.86s
```

No failure cites any node in [evidence-nodes.txt](evidence-nodes.txt) (the
selection run is green at final state: 214 passed, 17 subtests). Named
failures and causes:

1. `tests/test_registry_hygiene_qualification.py::test_the_complete_committed_
   tree_carries_only_the_named_historical_host_data` — **pre-existing at
   HEAD `d357c7c`**: the lead's runbook follow-up commit added a
   container-address host literal to `docs/runner-monitor-monitor-hub.md`
   outside the control's named finding set. This package may not edit that
   control's named set nor rewrite the runbook — routed (below).
2. `tests/test_pi_extension_adapter.py::test_pi_extension_carrier_accepts_and_refuses`
   — a concurrent lane's in-flight delta (that lane's files were being edited
   during the runs); not in this package's cited nodes and not touched here.

Earlier snapshots of the same suite during this package's construction also
showed spec-platform/catalog/traceability failures caused by concurrent
lanes' then-incomplete change packages (`qualify-dg02-zig-base-fw-screen-
gaps`, `qualify-dg02-coh-eval-rt-dec-gaps` — each missing package files at
run time); those clear as the sibling packages complete. This package's
own directory passes the same checks throughout (`openspec validate
qualify-dg02-coh-policy-assert-identity-gaps --type change` passes; the
spec-index check passes with this package linked).

## Routed to the lead (outside this package's write scope)

1. **Stamp 2 `fix_commit: "pending"` entries**: `FAIL-298d757d`,
   `FAIL-7b7e34c7`.
2. **`tests/expected-counts.json` needs 6 new floor rows** (this package may
   not write the file). Counts at this head; floor = 90% as
   `tests/gen_floors.py --update` computes it:

   ```text
   test_adoption_policy_qualification        4 tests -> floor 3
   test_domain_separation_qualification      4 tests -> floor 3
   test_evidence_completeness_qualification  2 tests -> floor 1
   test_finding_key_qualification            4 tests -> floor 3
   test_package_identity_qualification       3 tests -> floor 2
   test_release_claim_qualification          6 tests -> floor 5
   ```

   Add deliberately (a blind `--update` regeneration would also move other
   suites' floors, which the campaign rules forbid).
3. **`CHECKSUMS.sha256`** is regenerated here (174 entries, VERIFY OK;
   `hub/coherence/release_claim.py` is staged `git add -N` so the manifest
   covers it) and **`openspec/INDEX.md`** is regenerated
   (`python3 scripts/spec_index.py --write`; `--check` OK at this state).
   Because sibling lanes keep adding change packages, the lead re-runs
   `python3 scripts/gen-checksums.py generate` and
   `python3 scripts/spec_index.py --write` at the landing commit.
4. **Registry-hygiene control vs the runbook commit** (full-suite item 1):
   the complete-tree control's named finding set must gain the runbook's
   container-address literal (or the runbook's literal must move to the
   placeholder convention). Both files belong to the mon-local-01 follow-up;
   neither is this package's to edit.
5. **One inert regression pattern**: `FAIL-7b7e34c7`'s
   `regression_pattern` spans two lines and the registry scanner matches per
   line (`scripts/game_regression.py`), so the guard cannot fire. Its
   regression protection is the cited tests and the restore-in-finally
   shape. A corrected single-line signature, if one can be found that does
   not match the fixed code, belongs in a follow-up entry.
6. **`coh-pol-01` reporting nuance**: the rejected rollback attempt is
   visible in fleet reporting as the failed decision plus the named
   `anti-rollback:` reason in the ingested run record;
   `report.summarize` does not carry the error block itself. If the report
   should name the attempt directly, that is an additive reporting change
   for the report owner.
7. **`coh-id-02` symlink-arm wording** (row map): the scenario's "rejected
   with exit code 30" for an escaping symlink vs the shipped recorded-policy
   outcome — decide whether the scenario wording or the implementation is
   authoritative; the row's evidence records the shipped behavior.
8. **`coh-id-04` cross-architecture replay**: needs a second architecture to
   become provable; the row stays PROVABLE-but-gap-remains until then.

No ledger rows, no spec `Status:` edits, no commits, no pushes.

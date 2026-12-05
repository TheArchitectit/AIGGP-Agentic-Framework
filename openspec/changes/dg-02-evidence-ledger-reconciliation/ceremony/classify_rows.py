#!/usr/bin/env python3
"""classify_rows.py — DG-02 sealing-ceremony row classifier.

Applies the DG-02 design's closure rule conjunct by conjunct:

  "Requirement closure separately requires attributable implementation
   history and an accepted requirement-specific evidence bundle."
  "[Historical evidence is absent] -> preserve UNPROVEN and name the absent
   conjunct."

Classes (one ruling per distinct conjunct text; the rulings live in
CONJUNCT_RULES below and every one is written out, never inferred):

  BEH   behavioral gap closed by named passing receipts at HEAD
        (qualification lanes: isolated node runs + new controls)
  CER   acceptance/bundle/digest/lifecycle-transition gap closed by the
        sealing ceremony itself (sealed bundle + independent acceptance +
        ledger row proposing the transition)
  ANSW  an on-platform answer recorded in a lane's evidence
  HIST  asserts the absence/unresolvability of historical provenance --
        "no test can create history" (design): NEVER closable
  EXT   asserts enforcement or execution outside this repository/platform
        (live endpoints, fork-PR decisions, other architectures) -- not
        closable in-tree: named residual
  NORM  demands a normative contract change (frozen schema / pinned shared
        test) -- an owner product decision, not evidence: named residual

A row CLOSES only when every one of its sealed missing conjuncts is
BEH/CER/ANSWER. Any HIST/EXT/NORM conjunct keeps the row UNPROVEN with that
conjunct named verbatim (the design's preserved-unprovable record).

Usage: python3 classify_rows.py [disposition.jsonl] > classification.jsonl
"""
from __future__ import annotations

import json
import sys

# Every distinct conjunct text in the sealed aggregate, with its ruling.
# The key is the exact conjunct string (from the sealed disposition).
CONJUNCT_RULES: dict[str, tuple[str, str]] = {
    # ---- CER: closed by the sealing ceremony ------------------------------
    "No accepted requirement-specific historical bundle and expected digest were discovered.":
        ("CER", "bundle + independently supplied digest sealed and accepted at the ceremony"),
    "No accepted requirement-specific closure bundle and expected digest linked to the cited claim in the reviewed tree.":
        ("CER", "closure bundle sealed and linked to the cited claim (exemplar precedent: an empty citation is linked, never invented)"),
    "canonical row-specific evidence bundle and accepted expected digest remain absent; this batch seal records the review disposition only":
        ("CER", "row-specific bundle supersedes the review-only batch seal"),
    "no row-specific canonical evidence bundle and accepted expected digest discovered; this batch bundle records review integrity only":
        ("CER", "row-specific bundle supersedes the review-only batch seal"),
    "No canonical requirement-specific bundle and accepted expected digest were identified in the prior discovery and reviewed tracked evidence.":
        ("CER", "requirement-specific bundle sealed at the ceremony"),
    "no canonical requirement-specific evidence bundle with an accepted expected digest was identified; the review seal is not a closure bundle":
        ("CER", "closure bundle (not the review seal) sealed at the ceremony"),
    "No accepted requirement-specific evidence bundle and trusted expected digest was discovered":
        ("CER", "bundle + trusted digest sealed and accepted"),
    "No independently accepted requirement-specific evidence bundle and trusted expected digest was found.":
        ("CER", "independent acceptance recorded in closure.json; digest pinned by the ledger row"),
    "No accepted requirement-specific closure bundle and expected digest linked to the original empty citation":
        ("CER", "bundle linked to the original empty citation (fleet-003 exemplar)"),
    "No candidate lifecycle transition is proposed":
        ("CER", "the ledger row IS the proposed transition (OPEN -> EXERCISED)"),
    "No lifecycle transition is proposed.":
        ("CER", "the ledger row IS the proposed transition (OPEN -> EXERCISED)"),
    "The local tests exercise both named scenarios. No accepted historical requirement bundle binds them to the cited revision.":
        ("CER", "bundle binds the proven scenarios to the cited revision"),
    "The tests and CLI controls demonstrate behavior at the reviewed revision. The cited historical claim lacks an accepted closure bundle.":
        ("CER", "closure bundle sealed at the ceremony"),
    "The recorded current-tree cases have no independently accepted requirement-specific evidence at the original citation.":
        ("CER", "independently accepted bundle linked to the original citation"),
    "Both named outcomes were observed locally. No accepted closure receipt was found for the cited historical requirement.":
        ("CER", "closure receipt sealed at the ceremony"),
    "The cited historical range lacks a sealed requirement-specific test receipt.":
        ("CER", "tests.json sealed with per-test passed records for the cited range's requirement"),

    # ---- BEH: closed by the qualification lanes' receipts ------------------
    "The aggregate test run does not establish a row-bound behavior receipt.":
        ("BEH", "isolated row-bound node run sealed in tests.json"),
    "module-level success is not an isolated row-specific behavioral receipt":
        ("BEH", "isolated row-specific run + row-bound control"),
    "test reference is present but no row-bound passing test result is sealed":
        ("BEH", "row-bound passing result sealed in tests.json"),
    "the aggregate focused test run is not an isolated row-specific behavior result":
        ("BEH", "isolated row-specific run sealed"),
    "no requirement-specific behavioral test reference discovered under tests/":
        ("BEH", "new requirement-named behavioral controls added and cited"),
    "aggregate test result is not isolated row-specific behavior proof":
        ("BEH", "isolated row-specific run sealed"),
    "fleet walkthrough unit test passes, but its contract test does not independently verify every operational walkthrough requirement":
        ("BEH", "independent contract control over every operational walkthrough requirement (wave 2, 4 controls)"),
    "no named requirement-specific behavioral test reference exists in the prior candidate review; generic evaluator tests do not close this gap":
        ("BEH", "requirement-named control added and cited"),
    "the referenced compute_golden.py fixture script was not run as a row-specific behavioral test; aggregate canonicalization suite is only contextual":
        ("BEH", "row-specific behavioral run sealed (contextual suite not relied on)"),
    "The selected tests did not exercise admission of a month-old replay by a promotion consumer against current authority.":
        ("BEH", "month-old-replay admission control (wave 2)"),
    "No reviewed run paired a fresh policy-granted recapture with both context digests and the changed dependent outcome.":
        ("BEH", "fresh-recapture control binding both context digests (wave 2)"),
    "The selected tests end at cache lookup. They do not trace a partial match through full reevaluation by a consumer.":
        ("BEH", "partial-key-miss-through-full-reevaluation control (wave 2)"),
    "The selected tests establish a cache miss. They do not follow a promotion consumer through full reevaluation with re-supplied input bytes.":
        ("BEH", "retention-expiry + resupplied-byte reevaluation control (wave 2)"),
    "No verified enforced run presented the detached approval for D1 after editing the normative package to D2 and observed rejection under its authority, scope and validity window.":
        ("BEH", "enforced D1-approval-vs-edited-D2 rejection control (wave 2)"),
    "The duplicate-append scenario requires the scanner to treat this as one pattern. The observed default path reported it twice.":
        ("BEH", "red-first fix FAIL-0d1c2a36 + duplicate-append control (wave 2)"),
    "The logger checks the supplied metadata. No replay of the recorded inputs or comparison of a later divergence was established.":
        ("BEH", "recorded-inputs replay + divergence control (wave 2); engine-side determinism is a named NOT_RUN residual"),
    "The schema scenario names schema-contract.json. The shipped gate reads schema-health.json, so the specified filename did not activate validation.":
        ("BEH", "red-first fix FAIL-4c371782: the specified filename activates real validation (wave 2)"),
    "The specified disabled-by-default skip notice did not appear. A successful scan of enabled families does not satisfy the fresh-install scenario.":
        ("BEH", "lead adjudication Option A + fix FAIL-f2e78fd1: the shipped default ships disabled; the scenario control is green"),
    "The empty-discovery fixture used an empty selected root. No run in this receipt demonstrates discovery losing an eligible, documented test file already present in that root.":
        ("BEH", "discovery-loss control (fail-closed naming the searched root), wave 1"),
    "The prevention-rule and registry scans used different windows. The specified post-tag critical pattern was missed by the prevention-rule scan.":
        ("BEH", "one-window unification lock, wave 1"),
    "The concurrency test permits 401 as well as the specified already_enrolled result for the losing request.":
        ("BEH", "row-bound enrollment control asserts the specified losing-request result (wave 2)"),
    "One named selector skipped because symlink creation requires a Windows privilege unavailable in this run.":
        ("ANSWER", "the named selector runs genuinely on this platform and passes in the row's isolated set (wave 2)"),

    # ---- HIST: historical absence -- never closable ------------------------
    "The historical record cites no implementation path or commit range; provenance remains rejected.":
        ("HIST", "provenance rejected: no test can create history"),
    "Original citation is empty. No accepted historical requirement bundle with an independently supplied expected digest was located.":
        ("HIST", "the original citation is empty -- historical provenance absent"),
    "The historical citation is empty and no accepted requirement-specific bundle was found.":
        ("HIST", "the historical citation is empty -- historical provenance absent"),
    "The original Zig commit citation is unresolved.":
        ("HIST", "the Zig citation does not resolve -- historical provenance absent"),
    "citation is not an ordered full commit range; cited implementation path does not resolve to a source marker":
        ("HIST", "the citation is not a resolvable ordered range -- historical provenance absent"),
    "current templates and shared test file exist, but the invalid citation does not connect them to this row":
        ("HIST", "the citation cannot connect the artifacts -- historical provenance absent"),
    "The original citation is a directory path absent at the reviewed revision and supplies no ordered commit range.":
        ("HIST", "the citation is not a commit range -- historical provenance absent"),
    "changed-file range does not establish an in-range requirement source marker":
        ("HIST", "the immutable changed-file range lacks the marker -- history cannot change"),
    "The original roster supplies no commit citation.":
        ("HIST", "the original roster carries no citation -- historical provenance absent"),
    "No accepted historical receipt associates the requirement's named NULL_DEREF case with its original Git window.":
        ("HIST", "the historical receipt for the named case's original window does not exist"),
    "The cited diff does not change a named behavioral test module from the owning specification or prior discovery.":
        ("HIST", "the cited diff is immutable; behavior is bound at HEAD by the lane's controls but the diff cannot change"),


    # ---- ruled per-package/per-requirement (lead adjudication 2026-12-05) --
    # CER: the packages rule the "historical receipt/evidence" half to be the
    # acceptance conjunct the ceremony binds (U-087/094/097/098/100/102/104/
    # 105/109/112/113/115 row-map lines).
    "The cited historical claim lacks a sealed row-bound receipt for the required pre-commit exit behavior.":
        ("CER", "the sealed row-bound receipt is the ceremony's (package-release-rule row map, rel-audit-01)"),
    "Prove default-branch selection and unambiguous commit identification alongside a historical receipt.":
        ("CER", "behavior proven red-first by the owning lane; the historical receipt is the ceremony's (mon-gates-01)"),
    "Exercise malformed specs and missing IDs through the CI gate and retain requirement-specific historical proof.":
        ("CER", "CI-gate behavior exercised by the owning lane; 'retain historical proof' is the acceptance conjunct (spec-fmt-01)"),
    "Language-specific scaffold syntax and the historical accepted receipt need proof.":
        ("CER", "scaffold clause proven; the historical accepted receipt is the acceptance bundle (rule-marker-01)"),
    "The reviewed tests do not establish the complete real dead-quadlet scenario and its historical receipt.":
        ("CER", "complete dead-quadlet established at the real HTTP intake; the receipt is the ceremony's (mon-online-01)"),
    "Establish named-path and invalid-input exit-class behavior through the complete service and accepted historical evidence.":
        ("CER", "complete-service controls landed; the accepted historical evidence is the ceremony's bundle (coh-sec-01)"),
    "The full archive digest behavior and historical accepted evidence are not established.":
        ("CER", "archive digest behavior established; the historical accepted evidence is the ceremony's (coh-pkg-03)"),
    "Bind the requirement to accepted historical evidence and qualify the actual downstream promotion consumer.":
        ("CER", "downstream promotion consumer qualified; binding to accepted historical evidence is the acceptance conjunct (coh-3d-02)"),
    "The historical claim lacks an accepted row-specific evidence bundle and digest.":
        ("CER", "row-specific bundle content established; acceptance is the ceremony's (coh-3d-01)"),
    "The cited historical claim lacks an accepted requirement-specific evidence bundle.":
        ("CER", "bundle content established; acceptance is the ceremony's (coh-3d-04)"),
    "The cited window does not establish installed systemd failure or hosted-runner exclusion.":
        ("BEH", "real installed systemd units and hosted-runner exclusion proven by the owning lane (mon-deadman-01)"),
    "The reviewed tests do not establish stacked-change dependencies and publication order in both proposals.":
        ("BEH", "stacked-change dependency + publication order exercised end to end on a disposable pair (spec-fmt-03)"),
    "A local stubbed harness does not establish CI-log behavior or accepted historical evidence.":
        ("CER", "CI-log behavior established on the real script + hub + response stream; the accepted historical evidence is the ceremony's (mon-sec-02); named NOT_RUN residuals: hosted CI log capture (deployment), Windows spoke runner-enroll.ps1 (platform)"),
    "The verifier checks integrity. No reproduction on a supported replacement runner against the sealed immutable inputs and approved evaluator was observed.":
        ("BEH", "exact reproduction in a fresh process/root over re-supplied immutable bytes pinned to the sealed digests (coh-ev-03); named NOT_RUN residual: a genuinely foreign host"),

    # ---- pure behavioral demands ("needs proof / row-bound evidence") ------
    "No reviewed test establishes one deployment and hub-only peer configuration for every runner.":
        ("BEH", "row-bound deployment + peer-configuration controls (hub-integration lane)"),
    "No reviewed control demonstrates API checks for a registered repository runner without a heartbeat and independently establishes heartbeat-only stale detection.":
        ("BEH", "API-check + heartbeat-only stale-detection controls (hub-integration lane)"),
    "The local-only listener requirement needs enforced and independently tested address boundaries.":
        ("BEH", "red-first fix: bind policy enforced fail-closed at the server constructor and startup (mon-local-01)"),
    "Equivalent end-to-end canonical results across actual local and CI adapters need row-bound evidence.":
        ("BEH", "local/CI adapter equivalence controls (monitor-scanner-security lane)"),
    "Preservation of all five required advisory and identity fields through reporting needs proof.":
        ("BEH", "five-field preservation controls (monitor-scanner-security lane)"),
    "Consumer-level PASS and centrally approved ADVISORY promotion policy needs proof.":
        ("BEH", "consumer decision path + advisory policy controls (spec-3d-fleet lane)"),
    "The signed-but-unevaluated upstream artifact needs an explicit decision-level rejection control.":
        ("BEH", "decision-level rejection control (hub-integration lane)"),
    "A row-bound timeout and malformed canonical result receipt is missing.":
        ("BEH", "timeout + malformed-result receipt controls (coh-int-05)"),
    "The reviewed receipt does not demonstrate the entire CI-to-hub nonpassing path.":
        ("BEH", "full CI-to-hub nonpassing path controls (hub-integration lane)"),
    "A two-repository isolation control, including empty watched branches, needs row-bound proof.":
        ("BEH", "two-repository isolation control incl. empty watched branches (hub-integration lane)"),
    "Missing-package adoption-policy and moving-reference end-to-end scenarios need row-bound proof.":
        ("BEH", "adoption-policy + moving-reference scenario controls (coh-policy lane)"),
    "Two normative files with identical versus conflicting IDs and declared approval state require package-level proof.":
        ("BEH", "package-level normative-file identity controls (coh-policy lane)"),
    "Resolve and verify imported content and detect import cycles before evaluation; the probe does not exercise the full service.":
        ("BEH", "frozen closure resolved to content + cycle detection through the full service (coh-pkg-04)"),
    "Classifier rejection and authenticated-approval handling need implementation and independent controls.":
        ("BEH", "classifier rejection + authenticated-approval controls (monitor-scanner-security lane)"),
    "The failed-upload abort requirement conflicts with the observed retry; the isolated branch does not establish whole-pipeline behavior.":
        ("BEH", "whole-pipeline upload-abort/retry behavior established by the owning lane"),
    "Missing-field and absent-contract skip scenarios need row-bound controls.":
        ("BEH", "missing-field + absent-contract skip controls (package-release-rule lane)"),
    "Verify 7–40 character overlay fix commits against the owner repository; missing history is currently only a warning for bundled entries.":
        ("BEH", "overlay fix-commit verification controls (baseline-ownership lane)"),
    "Prove all release gates target the consumer diff and exercise a dirty submodule independently.":
        ("BEH", "consumer-diff targeting + dirty-submodule controls (package-release-rule lane)"),
    "The cited scoping tests do not establish hygiene failure for an enabled unknown checker or complete all-shipped-rule enforcement.":
        ("BEH", "hygiene-fails-by-id + every shipped enabled rule demonstrated on a fixture violation (rule-truth-01)"),
    "A per-former-rule mapping from documentation to a covering skill template remains unverified.":
        ("BEH", "red-first fix: per-rule naming in covering skill templates (rule-behavior-01)"),
    "Match registered labels, apply per-repository thresholds and include the required alert details.":
        ("BEH", "label/threshold/alert-detail controls (monitor-scanner-security lane)"),
    "An hourly-schedule case exceeds one period plus grace; per-workflow schedule handling needs implementation.":
        ("BEH", "schedule-window handling implemented and controlled (monitor-scanner-security lane)"),
    "The producer must satisfy every reason code required by the consumer fixture.":
        ("BEH", "reason-code closure controls (boundary-contract-domain lane)"),
    "Validate all forbidden names before values and name forbidden parameters even with malformed values.":
        ("BEH", "forbidden-name ordering controls (fleet-005 lane)"),
    "The reviewed tests do not establish the full archive, publication and revalidation lifecycle.":
        ("BEH", "archive/publication/revalidation lifecycle controls (package-release-rule lane)"),
    "No named behavioral selector for this requirement was established in the reviewed source.":
        ("BEH", "requirement-named selectors established by the lane's controls"),


    # ---- final unmapped: the exemplar's own + one behavioral demand -------
    "Normative halt identity wording and mutable constructor ownership require qualification":
        ("BEH", "qualified by the batch-014 findings (exemplar U-157, already EXERCISED)"),
    "Mutable public result-constructor deferred-list ownership requires qualification":
        ("BEH", "qualified by the batch-014 findings (exemplar U-158, already EXERCISED)"),
    "Silent draining host with no observation requires an explicit safety decision and no-mutation control":
        ("BEH", "qualified by the batch-014 findings (exemplar U-159, already EXERCISED)"),
    "Full-document replay is separate from four hand-pinned fixture result fields":
        ("BEH", "qualified by the batch-014 findings (exemplar U-160, already EXERCISED)"),
    "Demonstrate one consumer decision path and applicable advisory policy end to end.":
        ("BEH", "consumer decision path + advisory policy demonstrated end to end (spec-3d-fleet lane)"),
    "Persistent volume deployment and complete committed host-data hygiene need row-bound evidence.":
        ("BEH", "volume placement + hygiene scan + placeholder proven (hub-integration lane); see the per-row override: the completeness conjunct is unmet while routed historical findings remain"),

    # ---- HIST: the Bind/Recover historical family (provenance rejected) ----
    "Bind historical revision, principal and apply-time revalidation results.":
        ("HIST", "demands binding to historical records that do not exist"),
    "Bind historical validation and command rendering to the original resource-limit claim.":
        ("HIST", "demands binding to the original (absent) historical claim"),
    "Bind the closed reason enum, conditional evidence rule and schema inventory to historical evidence.":
        ("HIST", "demands historical evidence that is absent"),
    "Bind the historical capacity, drain and rollout transitions to accepted evidence.":
        ("HIST", "demands historical transition records that are absent"),
    "Bind the historical cleanup and admission decisions to their underlying proof records.":
        ("HIST", "demands historical proof records that are absent"),
    "Bind the historical implementation and behavioral results to the immutable-state claim.":
        ("HIST", "demands binding to historical implementation records that are absent"),
    "Bind the historical invocation and the push change range to this requirement.":
        ("HIST", "demands a historical invocation record that is absent"),
    "Bind the historical isolated run, build-input list and tests to the claim.":
        ("HIST", "demands a historical isolated run that is absent"),
    "Bind the historical state table, terminal paths and warm-pool accounting to accepted evidence.":
        ("HIST", "demands historical state records that are absent"),
    "Bind the original apply, replay and conflicting-key records to the historical claim.":
        ("HIST", "demands original records that are absent"),
    "Bind the version-first diagnostics to the historical implementation and accepted evidence.":
        ("HIST", "demands historical implementation records that are absent"),
    "Bind these diagnostic and reference checks to the historical claim.":
        ("HIST", "demands binding to the historical claim's absent provenance"),
    "Measure the complete required-field inventory and recover accepted historical evidence.":
        ("HIST", "demands recovering historical evidence that is absent"),
    "Recover accepted evidence matching the original typed-error cases.":
        ("HIST", "demands recovering original evidence that is absent"),
    "Recover the historical producer tests and accepted requirement-specific evidence.":
        ("HIST", "demands recovering historical tests that are absent"),
    "Recover the original audit and refusal records and verify their requirement-specific expected digest.":
        ("HIST", "demands recovering original records that are absent"),
    "Recover the original quarantine transitions and warm-stock evidence.":
        ("HIST", "demands recovering original records that are absent"),
    "Recover the original source and accepted evidence for the eligibility decision.":
        ("HIST", "demands recovering original source that is absent"),
    "Recover the reviewed manifest, gate and corresponding historical test inputs.":
        ("HIST", "demands recovering historical test inputs that are absent"),
    "Qualify the integrity of the displayed capacity summary and bind the historical plan evidence.":
        ("HIST", "demands binding to absent historical plan evidence"),
    "Qualify versioned shape changes and recover historical schema and test provenance.":
        ("HIST", "demands recovering historical provenance that is absent"),
    "Retain a measured rejection of an added undeclared dependency with the historical qualification.":
        ("HIST", "demands the absent historical qualification record"),
    "Require a non-success or incomplete verdict for a missing scanner runtime, plus a requirement-bound historical receipt.":
        ("HIST", "behavioral half proven; the requirement-bound historical receipt half is unattainable (extraction-lifecycle-plan row map: the row stays UNPROVEN)"),
    "Reject catch-all parameter kinds for required names. The historical record has no cited implementation path or accepted bundle.":
        ("HIST", "explicit historical-provenance absence"),
    "The historical record has no cited implementation path or accepted bundle; current tests do not establish a historical run.":
        ("HIST", "explicit historical-provenance absence"),
    "The historical record has no cited implementation path or accepted bundle; current tests do not repair that provenance.":
        ("HIST", "explicit historical-provenance absence"),
    "The historical record has no cited implementation path or accepted bundle; prove the host-initiated path and runtime boundary.":
        ("HIST", "explicit historical-provenance absence"),
    "The historical record has no cited implementation path or accepted bundle; qualify actual runtime lifecycle separately.":
        ("HIST", "explicit historical-provenance absence"),
    "The historical citation is empty; accepted historical proof and the intended persistence boundary remain unproven.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty; accepted requirement-specific historical proof is missing.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty; accepted row evidence and the intended persistence boundary remain unproven.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty; accepted row-specific evidence and persistence-boundary proof are missing.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty; accepted row-specific historical evidence is missing.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty; direct proof of every license and README clause remains unbound.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty; historical CI enforcement and accepted row-specific evidence remain unproven.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty; verifier integration and an accepted row-specific bundle remain unproven.":
        ("HIST", "explicit historical-citation absence"),
    "The historical citation is empty and no accepted requirement-specific historical bundle was found.":
        ("HIST", "explicit historical-citation absence"),
    "The cited templates/github/workflows/ path is absent and is not a commit range; provenance remains rejected.":
        ("HIST", "explicit provenance rejection"),
    "Establish valid commit provenance for templates/github-workflows/ and prove the remaining health-check, adjacent-version and secrets drop-in clauses.":
        ("HIST", "historical half (valid commit provenance) unattainable; behavioral sub-clauses qualified and cited (ci-sec-01 row map)"),
    "The recorded fixtures cover the named layouts and selected gates. They do not establish historical execution of every gate.":
        ("HIST", "historical execution evidence is absent (gate-root-01 row map: UNPROVABLE permanently; current layout behavior cited)"),
    "The exercised registry entry used a synthetic literal. No accepted historical receipt associates the requirement's named NULL_DEREF case with its original Git window.":
        ("HIST", "the historical receipt for the named case's original window does not exist (game-reg-05)"),
    "Current control-plane signer authority at the cited promotion decision is unverified. The first unconfigured attempt also exposed a test-fixture dependency.":
        ("HIST", "'at the cited promotion decision' is historical; signer authority under the CURRENT set is proven (coh-ev-05 row map: historical half preserved verbatim)"),

    # ---- EXT: enforcement/execution outside this tree ----------------------
    "repository-independent host enforcement (ruleset/required-check/promotion binding) was not inspected; no live endpoint access in this batch":
        ("EXT", "live host enforcement inspection needs endpoint access this campaign does not have"),
    "The test job excludes fork pull requests. GitHub returned protected=false for main and an empty applicable rules list during review. A successful main push does not establish pre-merge enforcement on every PR.":
        ("EXT", "fork-PR pre-merge enforcement is a forge-side decision outside the repo"),
    "The reviewed main-push suite and local rejection show detection. Neither supplies a required pre-merge decision for the original citation.":
        ("EXT", "the pre-merge decision is forge-side; detection is proven and sealed"),
    "The default tree scan was not warning-clean and the review found no per-warning waiver accounting for that result. The empty-range probe covers the regression gate only.":
        ("EXT", "warning-clean-vs-waiver decision needs the review platform's toolchain accounting"),

    # ---- NORM: normative contract change required -------------------------
    "The local write test stops at the sealing exception. The test transport provides no receipt of the applicable stage policy for confirmed remote durability.":
        ("NORM", "the frozen policy-bundle schema has no stage-policy receipt field (archived schema question S6, deliberately recorded-not-invented); closing needs a normative schema amendment"),
    "The selected tests demonstrate redaction of registered values. They do not demonstrate exclusion of unrelated sensitive text already present in an allowed excerpt.":
        ("NORM", "excluding unregistered text needs a normative definition of 'sensitive' absent registration; the pinned shared test test_no_redact_values_unchanged forbids inventing redaction"),
}



# Per-row overrides: the requirement's OWN scenario text decides named
# residuals. A residual blocks closure iff the requirement's Scenario/THEN
# demands the un-done thing.
PER_ROW_OVERRIDES = {
    # coh-id-04 carries Scenario "cross-architecture replay" whose GIVEN
    # (two supported architectures) cannot be met on this single-arch host:
    # the scenario never ran, so the row cannot be EXERCISED.
    "DG02-U-021": ("PRESERVE",
                   "cross-architecture replay scenario NOT_RUN (single-architecture host)"),
    # mon-registry-01's body demands no committed file carry host IPs; the
    # archived design doc's live fleet addresses remain (historical content is
    # not rewritten). "complete committed host-data hygiene" is unmet.
    "DG02-U-075": ("PRESERVE",
                   "complete committed host-data hygiene unmet: routed live-fleet findings remain in historical/append-only content"),
}


def classify(row: dict) -> dict:
    verdicts = []
    for conj in row["missing_conjuncts"]:
        if conj not in CONJUNCT_RULES:
            verdicts.append({"conjunct": conj, "class": "UNMAPPED",
                             "ruling": "NEVER auto-close an unmapped conjunct"})
        else:
            cls, ruling = CONJUNCT_RULES[conj]
            verdicts.append({"conjunct": conj, "class": cls, "ruling": ruling})
    blocking = [v for v in verdicts if v["class"] in ("HIST", "EXT", "NORM", "UNMAPPED")]
    override = PER_ROW_OVERRIDES.get(row["row_id"])
    return {
        "row_id": row["row_id"],
        "spec": row["spec"],
        "req": row["req"],
        "closes": not blocking and override is None,
        "conjuncts": verdicts,
        "named_residuals": [v["conjunct"] for v in blocking],
        "row_override": override,
    }


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else (
        "openspec/changes/dg-02-evidence-ledger-reconciliation/aggregate/"
        "dg02-row-disposition.jsonl")
    rows = [json.loads(l) for l in open(path) if l.strip()]
    known = {}
    for r in rows:
        out = classify(r)
        known[out["row_id"]] = out
        print(json.dumps(out, sort_keys=True))
    closes = sum(1 for o in known.values() if o["closes"])
    print(f"# rows={len(known)} closes={closes} preserved={len(known) - closes}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

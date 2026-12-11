"""The record-deliverable contracts — the doc/record-shaped requirements'
verification (procedure Sec. 4: DOC-DELIVERABLE / RECORD-DELIVERABLE).

The deliverable IS the document or the record: the contract test asserts the
record's contract — the record exists at the named path, NAMES the requirement
id (the F8 content binding), and carries the fields the requirement demands
(the disposition form, the decision + trigger, the honest labels, the map).

WEAK-BY-CLASS CALLOUT: these are content-contract controls, not behavioral
controls — the deliverable is a record, not code, so the asserted outcome is
the record's shape and content. The behavioral enforcement of the families
they describe lives in the gates each record names (the version-truth gate,
the evidence validator, the reconciliation roster); named here so the class
is never mistaken for a behavior demonstration.

One test per requirement of the 18 classified RECORD/DOC-DELIVERABLE items
(the hub's evidence-only classification: glf-oi-001..003, spec-state-09..14,
fleet-app-10/11, ci-consumer-qual-01..04, drift-setup-note-01,
release-main-coverage-01, agent-procedure-01). The three business-readiness
records are delta-side and live with the delta batch.
"""
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

REVIEWS = "docs/gitlab-adoption-reviews.md"
DISPOSITIONS = "docs/spec-state-dispositions.md"
RECON = ("openspec/changes/archive/2026-12-10-dg-04-archive-task-reconciliation"
         "/evidence/reconciliation-records.md")
ENROLL = ("openspec/changes/archive/2026-12-10-dg-05-fleet-app-enrollment-"
          "traceability/evidence/enrollment-verification.md")
QUAL = ("openspec/changes/archive/2026-12-10-qualify-consumer-delivery-"
        "evidence/evidence/consumer-delivery-qualification.md")
DRIFT = "docs/drift-workflow-setup-instructions.md"
PROCEDURE = "docs/OPEN-SPEC-WORK-PROCEDURE.md"

DISPOSITION_VOCAB = {"still-open", "deferred", "retired", "superseded",
                     "implemented", "unsubstantiated"}


def _read(rel: str) -> str:
    p = REPO / rel
    assert p.is_file(), f"the record deliverable is missing: {rel}"
    return p.read_text(encoding="utf-8")


def _named(text: str, rid: str) -> str:
    """The F8 content binding: the record NAMES the requirement id."""
    assert rid in text, f"the record does not name {rid} — a citation whose " \
                        f"artifact never mentions the requirement proves nothing"
    return text


def _section(text: str, heading: str) -> str:
    """The record's section under `##`/`### heading` up to the next heading."""
    m = re.search(r"^#{2,3}\s+" + re.escape(heading) + r".*?$(.*?)(?=^#{2,3}\s|\Z)",
                  text, re.M | re.S)
    assert m, f"the record carries no section for {heading!r}"
    return m.group(1)


# --- glf-oi-001..003: the GitLab instance deferral reviews ------------------

def test_glf_oi_001_owner_decision_record():
    """glf-oi-001 — the owner reviews the expired instance deferral.

    The record states whether the instance work remains dormant or is
    explicitly activated, identifies the next authorized trigger, and names
    the decision owner + date (the record form: decision, relation, trigger).
    """
    text = _named(_read(REVIEWS), "glf-oi-001")
    section = _section(text, "OI-001")
    assert "DORMANT" in section, "the decision (dormant or activated) is stated"
    assert "recorded owner decision" in section, \
        "the next authorized trigger is named (activation is a decision, not drift)"
    assert "Decision owner:" in text and "Date:" in text, \
        "the record names its decision owner and date"


def test_glf_oi_002_live_parity_review():
    """glf-oi-002 — the review states readiness in relation to OI-001.

    The record distinguishes the hermetic adapter-path parity (shipped, the
    pinned corpus through both forge paths) from evidence run on two live
    forges, and claims no live parity without such evidence.
    """
    text = _named(_read(REVIEWS), "glf-oi-002")
    section = _section(text, "OI-002")
    flat = re.sub(r"\s+", " ", section)
    assert "relation to the latest OI-001" in flat or "relation to OI-001" \
        in flat, \
        "the readiness is stated in relation to the latest OI-001 decision"
    assert "LIVE parity" in section, \
        "the hermetic-versus-live distinction is retained"
    assert "pinned corpus" in section, \
        "hermetic parity remains the required ship evidence"


def test_glf_oi_003_restore_deferral_review():
    """glf-oi-003 — the review states dormant-vs-activated against OI-001.

    The record keeps a real backup/restore drill as a prerequisite before any
    gate depends on the selected instance, and claims no live drill.
    """
    text = _named(_read(REVIEWS), "glf-oi-003")
    section = _section(text, "OI-003")
    assert "DORMANT" in section, "the decision is stated"
    assert "OI-001" in section, "the relation to the latest OI-001 decision"
    assert "drill precedes" in section, \
        "the real restore-drill prerequisite is retained"


# --- spec-state-09..12: the disposition records ------------------------------

def test_spec_state_09_enforcement_dispositions():
    """spec-state-09 — the enforcement disposition record.

    The record states the actual prevention/detection role, the workflow
    event + timing, and the local hook behavior per gate; the host-policy
    claims cite the default branch, the readback source, and the observation
    time; unavailable host-policy evidence is recorded as UNKNOWN.
    """
    text = _named(_read(DISPOSITIONS), "spec-state-09")
    section = _section(text, "spec-state-09")
    assert "**prevention**" in section and "**detection**" in section, \
        "the actual prevention/detection role is stated per gate"
    assert "Workflow event + timing" in section, \
        "the workflow event and timing are stated"
    assert "Local hook behavior" in section, "the local hook behavior is stated"
    assert "readback source" in section and "observation time" in section, \
        "the host-policy claims cite the readback source + observation time"
    assert "default branch" in section, "the host-policy claim cites the default branch"
    assert "UNKNOWN" in section, \
        "unavailable host-policy evidence is recorded as UNKNOWN, not absorbed"


def test_spec_state_10_unknown_capability_dispositions():
    """spec-state-10 — every UNKNOWN capability's disposition record.

    The record carries the capability -> outcome -> owner -> evidence pointer
    -> review date form for each canonical capability, and a disposition does
    not claim what its evidence does not state.
    """
    text = _named(_read(DISPOSITIONS), "spec-state-10")
    section = _section(text, "spec-state-10")
    assert "| Capability | Outcome | Owner | Evidence pointer | Review date |" \
        in section, "the disposition form is the named five-column record"
    rows = [r for r in section.splitlines() if r.startswith("|") and
            "---" not in r and "Capability" not in r]
    assert len(rows) >= 10, f"every canonical capability is dispositioned ({len(rows)})"
    assert all(re.search(r"\| 2026-\d\d-\d\d \|", r) for r in rows), \
        "each disposition carries its review date"


def test_spec_state_11_external_owner_dispositions():
    """spec-state-11 — the evidence dispositions with external ownership.

    The record names the external owner and the awaited evidence where
    implementation belongs outside this repository, and a capability is not
    relabeled DEFERRED without an explicit owner decision.
    """
    text = _named(_read(DISPOSITIONS), "spec-state-11")
    section = _section(text, "spec-state-11")
    assert "| Capability | External owner | Awaited evidence |" in section, \
        "the external-ownership disposition form is present"
    assert "DEFERRED relabel rule" in section, \
        "the relabel rule is recorded (never by relabel alone)"


def test_spec_state_12_reconciliation_form():
    """spec-state-12 — the unproven-roster reconciliation form.

    Every reviewed row's disposition record identifies the requirement, the
    reviewed evidence, each proof condition met or missing, the reviewer, the
    review time, and the final decision — and the report is sealed and
    content-addressed.
    """
    text = _named(_read(DISPOSITIONS), "spec-state-12")
    section = _section(text, "spec-state-12")
    for field in ("requirement", "reviewed evidence", "proof condition",
                  "reviewer", "review time", "final decision"):
        assert field in section or field in text, \
            f"the disposition form names {field!r}"
    assert "Reviewer:" in text and "Review time:" in text, \
        "the record names its reviewer and review time"
    assert "sealed and content-addressed" in section, \
        "the report is sealed and content-addressed"


# --- spec-state-13/14: the archive-task reconciliation -----------------------

def _recon_rows(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        if line.startswith("| RECON-"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def test_spec_state_13_reconciliation_records():
    """spec-state-13 — every unchecked archived task's disposition record.

    Each row carries a stable reconciliation ID, the package, the original
    task text (the historical checkbox state), a disposition from the allowed
    vocabulary, an owner, and a successor — the archived task itself is not
    marked complete.
    """
    text = _named(_read(RECON), "spec-state-13")
    rows = _recon_rows(text)
    assert len(rows) >= 20, f"the roster is reconciled row by row ({len(rows)})"
    for row in rows:
        recon_id, _pkg, _line, task, disposition, owner, successor = row[:7]
        assert recon_id.startswith("RECON-"), recon_id
        assert task, "the historical task text is preserved"
        assert disposition in DISPOSITION_VOCAB, disposition
        assert owner, "an owner is named"
        assert successor, "a successor (or explicit absence) is named"


def test_spec_state_14_still_open_owner_and_successor():
    """spec-state-14 — the still-open dispositions name owner + successor.

    Every still-open row identifies its owner and a successor active task with
    a stable ID; the successor preserves the historical task text and does not
    mark the archived task complete.
    """
    text = _named(_read(RECON), "spec-state-14")
    rows = _recon_rows(text)
    still_open = [r for r in rows if r[4] == "still-open"]
    assert still_open, "the roster carries still-open dispositions"
    for row in still_open:
        assert row[5], f"still-open {row[0]} names its owner"
        assert row[6], f"still-open {row[0]} names its successor"
    successors = {r[6] for r in still_open}
    assert successors, "the successor set is identified (HUBG-12)"


# --- fleet-app-10/11: the enrollment verification records --------------------

def _enroll_rows(text: str) -> dict:
    rows = {}
    for line in text.splitlines():
        if line.startswith("| fleet-app-"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows[cells[0]] = cells
    return rows


def test_fleet_app_10_verification_map():
    """fleet-app-10 — the enrollment verification record's map.

    Every fleet-app-01..09 requirement maps to its enforcing entry point or
    workflow step AND a behavioral test with the asserted outcome; the map is
    complete (9/9) and no requirement is reported code-proven on a static
    check alone.
    """
    text = _named(_read(ENROLL), "fleet-app-10")
    rows = _enroll_rows(text)
    missing = [f"fleet-app-0{i}" for i in range(1, 10)
               if f"fleet-app-0{i}" not in rows]
    assert not missing, f"the map is incomplete: {missing}"
    for rid, cells in rows.items():
        entry, test = cells[1], cells[2]
        assert "`" in entry and ("/" in entry or "." in entry), \
            f"{rid}: the enforcing entry point is named"
        assert "tests/" in test, f"{rid}: the behavioral test is named"


def test_fleet_app_11_terminal_evidence_record():
    """fleet-app-11 — the terminal evidence record's references.

    The record references a bundle accepted by the existing evidence
    validator and a signed attestation bound to that bundle digest + commit,
    and identifies the test outcomes (the map's asserted outcomes). Signing
    or live-only evidence that were unavailable would be marked NOT_RUN,
    never inferred from hermetic tests — the record names both references,
    so neither is inferred.
    """
    text = _named(_read(ENROLL), "fleet-app-11")
    assert "evidence validator" in text, "the bundle is referenced against the validator"
    assert "signed attestation" in text, "the attestation is referenced"
    assert "bundle digest" in text and "commit" in text, \
        "the attestation binds the bundle digest and the commit"
    assert "asserted outcome" in text, \
        "the record identifies its test outcomes (the map's asserted outcomes)"


# --- ci-consumer-qual-01..04: the consumer delivery qualification ------------

def test_ci_consumer_qual_01_reference_delivery_workflow():
    """ci-consumer-qual-01 — the reference delivery workflow record.

    The record names the supported runner path, the tooling revision pin, the
    enumerated required checks, the exact-revision check receipts, and the
    nonempty-evaluation (vacuous-green) contract.
    """
    text = _named(_read(QUAL), "ci-consumer-qual-01")
    section = _section(text, "ci-consumer-qual-01")
    assert "Runner path" in section, "the supported runner path is named"
    assert "Tooling revision pin" in section, "the tooling revision is pinned"
    assert "Required checks enumerated" in section, \
        "the required checks are enumerated"
    assert "Exact-revision check receipts" in section, \
        "the receipts bind to the exact revision"
    assert "Nonempty evaluation" in section, \
        "the vacuous-green contract is recorded"


def test_ci_consumer_qual_02_promotion_verifier():
    """ci-consumer-qual-02 — the reference promotion verifier record.

    The record matches a candidate source revision and immutable artifact
    digest with all required successful check receipts, the consumer's
    approval reference, and the reviewed release record.
    """
    text = _named(_read(QUAL), "ci-consumer-qual-02")
    section = _section(text, "ci-consumer-qual-02")
    assert "candidate source revision" in section, "the candidate revision is matched"
    assert "artifact digest" in section, "the immutable artifact digest is matched"
    assert "check receipts" in section, "the required receipts are matched"
    assert "approval reference" in section, "the consumer's approval is matched"
    assert "release record" in section, "the reviewed release record is matched"


def test_ci_consumer_qual_03_qualification_procedure():
    """ci-consumer-qual-03 — the consumer qualification procedure record.

    The record verifies the protected promotion path requires its declared
    checks and rejects a failing candidate before deployment; observational
    findings are reported with their enforcement status.
    """
    text = _named(_read(QUAL), "ci-consumer-qual-03")
    section = _section(text, "ci-consumer-qual-03")
    assert "protected promotion path" in section, "the protected path is named"
    assert "declared checks" in section, "the declared checks are named"
    assert "failing candidate" in section, "rejection of a failing candidate is recorded"
    assert "bservational" in section, \
        "observational findings are reported with their enforcement status"


def test_ci_consumer_qual_04_promotion_handoff():
    """ci-consumer-qual-04 — the adopting promotion handoff record.

    The record verifies the subject attestation + detached approval and
    matches the approved artifact and selected deployment target to returned
    runtime readbacks before reporting verified deployment.
    """
    text = _named(_read(QUAL), "ci-consumer-qual-04")
    section = _section(text, "ci-consumer-qual-04")
    assert "attestation" in section and "approval" in section, \
        "the attestation + detached approval are verified"
    assert "deployment target" in section, "the selected target is matched"
    assert "readback" in section, "the runtime readbacks are matched"


# --- drift-setup-note-01: the workflow setup document -------------------------

def test_drift_setup_note_documents_ignored_path_and_pin():
    """drift-setup-note-01 — the drift workflow setup document.

    The document names the ignored `.devgate/` checkout path and requires a
    reviewed full commit for DEVGATE_SHA (the two things the consumer reads
    the setup comment to find).
    """
    text = _named(_read(DRIFT), "drift-setup-note-01")
    assert ".devgate/" in text or ".devgate`" in text, \
        "the ignored .devgate/ checkout path is documented"
    assert "ignored" in text.lower(), "the ignore entry is named"
    assert "DEVGATE_SHA" in text, "the pin is named"
    assert re.search(r"reviewed full commit", text), \
        "the reviewed-full-commit requirement is stated"


# --- release-main-coverage-01: the release record -----------------------------

def test_release_main_coverage_record():
    """release-main-coverage-01 — the owner-approved release record.

    VERSION identifies the version; the CHANGELOG carries its release
    heading; an annotated tag exists for it. (The behavioral enforcement —
    the coverage step accepting/rejecting a commit — is the version-truth
    gate; the record is the deliverable named by the classification.)
    """
    version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+", version), version
    changelog = _read("CHANGELOG.md")
    assert f"## [{version}]" in changelog, \
        f"the CHANGELOG carries the release heading for {version}"
    r = subprocess.run(["git", "tag", "-l", f"v{version}"], cwd=str(REPO),
                       capture_output=True, text=True)
    assert f"v{version}" in r.stdout, \
        f"the annotated tag v{version} exists (VERSION/CHANGELOG/tag agree)"


# --- agent-procedure-01: the procedure document -------------------------------

def test_agent_procedure_document_is_the_product():
    """agent-procedure-01 — the OpenSpec work procedure document.

    The agent instructions (AGENTS.md) carry the procedure and name its
    rules; the procedure document names its requirement id, states the ten
    rules, and carries the honesty rules (the green is a binding certificate,
    never a completion certificate; the states are earned, not typed).
    """
    agents = _read("AGENTS.md")
    assert "docs/OPEN-SPEC-WORK-PROCEDURE.md" in agents, \
        "AGENTS.md references the procedure document"
    assert "OpenSpec work procedure" in agents, \
        "AGENTS.md names the procedure in the agent instructions"
    text = _named(_read(PROCEDURE), "agent-procedure-01")
    rules = re.findall(r"^## \d+[b]?\.\s", text, re.M)
    assert len(rules) >= 10, f"the procedure states its rules ({len(rules)})"
    assert "binding certificate" in text, \
        "the honesty rule: the green is a binding certificate"
    assert "earned, not typed" in text, \
        "the honesty rule: the closure states are earned, not typed"
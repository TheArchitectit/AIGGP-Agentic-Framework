# // spec: coh-int-03, coh-int-04
"""DG02-U-080/081 qualification — consumer promotion policy and the
signed-but-unevaluated rejection (coh-int-03, coh-int-04).

Sealed gaps: "Consumer-level PASS and centrally approved ADVISORY promotion
policy needs proof." and "The signed-but-unevaluated upstream artifact needs an
explicit decision-level rejection control."

Everything runs real: real `python3 -m hub.coherence --request` runs on real
synthetic worlds (PASS, FAIL, and ADVISORY-with-exception), the real promotion
seam `attest.verify_promotion` (the entry the downstream delivery consumer
calls), the real `hub.coherence.consumer_policy` decision gate, and a REAL
signed OAP evidence envelope (real Ed25519, real trust store).

Red-first: at HEAD `verify_promotion` verified only signature + candidate
digest — a FAIL run's attestation advanced the candidate, and a signed
upstream artifact had no named decision-level rejection at all.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hub.coherence import (attest, canon, consumer_policy,  # noqa: E402
                           ed25519, oap_evidence, result)
from hub.coherence.trust_store import TrustStore, digest_of  # noqa: E402
from tests.fixtures.coherence import fixtures as fx  # noqa: E402

SIGNER_DOC = fx.signer_set("a" * 64)


def _run(req_path: Path, out_dir: Path):
    proc = subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env={**os.environ, **fx.cli_env()})
    rp = out_dir / "result.json"
    parsed = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return proc.returncode, parsed


def _world(tmp_path: Path, declared: str, approved: str, stage: int,
           exceptions=None):
    req, out = fx.build_root(
        tmp_path, declared_name=declared, approved_name=approved,
        assertions=[fx.assertion(aid="a1")], exceptions=exceptions,
        stage=stage)
    code, res = _run(req, out)
    return code, res, out


def test_a_pass_result_promotes_the_exact_subject_digest_at_the_consumer(tmp_path):
    """coh-int-03 scenario 1, consumer level: PASS advances the EXACT subject
    digest — and nothing else."""
    code, res, out = _world(tmp_path, "widget", "widget", 2)
    assert code == result.EXIT_PASS, res
    digest = res["subject_digest"]
    assert attest.verify_promotion(str(out), SIGNER_DOC, digest) == (True, "ok")
    for wrong in ("sha256:" + "c" * 64, res["openspec_digest"]):
        ok, reason = attest.verify_promotion(str(out), SIGNER_DOC, wrong)
        assert not ok and reason == "candidate-digest-mismatch", (ok, reason)


def test_a_non_passing_decision_never_promotes(tmp_path):
    """coh-int-03's normative rule: promote ONLY PASS results. A real FAIL run
    binds its candidate exactly — and must still be refused at the decision
    level (red-first: the seam advanced it at HEAD)."""
    code, res, out = _world(tmp_path, "other", "widget", 2)
    assert code == result.EXIT_FAIL, res
    ok, reason = attest.verify_promotion(
        str(out), SIGNER_DOC, res["subject_digest"])
    assert not ok, "a FAIL decision must never promote"
    assert reason.startswith("sealed-decision-not-promotion-pass"), reason


def test_advisory_promotes_only_under_explicit_central_stage_scoped_acceptance(tmp_path):
    """coh-int-03's "unless": an ADVISORY decision advances ONLY when the
    CENTRALLY approved policy explicitly accepts ADVISORY for the current
    stage — stage-scoped, central-only, fail-closed."""
    exc = [fx.exception_entry("a1", 1, "README.md", "identity-mismatch",
                              expires_at="2026-12-31T00:00:00Z")]
    code, res, out = _world(tmp_path, "other", "widget", 2, exceptions=exc)
    assert code == result.EXIT_ADVISORY, res
    digest = res["subject_digest"]

    # Fail-closed: no central policy, no promotion.
    ok, reason = attest.verify_promotion(str(out), SIGNER_DOC, digest)
    assert not ok and reason.startswith("advisory-not-accepted"), (ok, reason)

    # Explicit central acceptance FOR THIS STAGE: promotion.
    accepting = {"advisory_promotion": {"accepted_stages": [2]}}
    assert attest.verify_promotion(
        str(out), SIGNER_DOC, digest,
        policy_bundle=accepting, stage=2) == (True, "ok")

    # Stage-scoped: acceptance of stage 3 does not accept stage 2 ...
    scoped = {"advisory_promotion": {"accepted_stages": [3]}}
    ok, reason = attest.verify_promotion(
        str(out), SIGNER_DOC, digest, policy_bundle=scoped, stage=2)
    assert not ok and reason.startswith("advisory-not-accepted"), (ok, reason)

    # ... and a consumer-local "acceptance" carried in the record itself is
    # never consulted (central-only).
    doctored = dict(res, advisory_promotion={"accepted_stages": [2]})
    (out / "result.json").write_text(json.dumps(doctored), encoding="utf-8")
    ok, reason = consumer_policy.promotion_verdict(
        doctored.get("decision"), doctored.get("semantics"), stage=2)
    assert not ok and reason.startswith("advisory-not-accepted"), (ok, reason)


def test_a_changed_candidate_invalidates_the_previous_result(tmp_path):
    """coh-int-03 scenario 2: repair changes the candidate — the previous
    result is invalid for the new subject and the full gate runs again."""
    code, res, out = _world(tmp_path, "widget", "widget", 2)
    assert code == result.EXIT_PASS, res
    old_digest = res["subject_digest"]

    # The repair: new subject content -> a new candidate digest.
    subject = tmp_path / "subject"
    (subject / "README.md").write_text("# product: widget\n# repaired\n",
                                       encoding="utf-8")
    from hub.coherence import manifest as _mf
    new_digest = _mf.build(str(subject))["subject_digest"]
    assert new_digest != old_digest

    # The previous result is invalid for the new subject.
    ok, reason = attest.verify_promotion(str(out), SIGNER_DOC, new_digest)
    assert not ok and reason == "candidate-digest-mismatch", (ok, reason)

    # And the full gate runs again: a NEW evaluation of the repaired subject
    # is what promotes — not a re-pointing of the old result.
    req, out2 = fx.build_root(
        tmp_path / "rerun", declared_name="widget", approved_name="widget",
        stage=2, subject_files={"README.md": "# product: widget\n# repaired\n"})
    code2, res2 = _run(req, out2)
    assert code2 == result.EXIT_PASS, res2
    assert res2["subject_digest"] == new_digest  # the repaired tree's digest
    assert attest.verify_promotion(
        str(out2), SIGNER_DOC, res2["subject_digest"]) == (True, "ok")


# --- coh-int-04: signed-but-unevaluated upstream artifacts ------------------

def _signed_upstream_envelope(tmp_path: Path) -> tuple:
    """A REAL signed upstream artifact: an OAP evidence envelope with a valid
    Ed25519 signature and native_status success — signed by an upstream
    producer, never evaluated by spec-coherence."""
    import hashlib
    seed = bytes([0x11]) * 32
    payload = b'{"build":"success"}'
    envelope = {
        "contract_version": oap_evidence.CONTRACT_VERSION,
        "direction": "devgate-to-oap",
        "producer_id": "upstream-ci-1",
        "producer_key_id": oap_evidence.key_id_for(ed25519.public_key(seed)),
        "consumer_audience": "oap-observer",
        "tenant_or_project_id": "fixture-project",
        "subject_kind": "repository",
        "subject_digest": "sha256:" + "cc" * 32,
        "policy_digest": "sha256:" + "ee" * 32,
        "context_digest": "sha256:" + "ff" * 32,
        "evaluator_digest": "sha256:" + "11" * 32,
        "request_id": "request-001",
        "evaluation_id": "evaluation-001",
        "idempotency_key": "idempotency-001",
        "nonce": "nonce-001",
        "issued_at": "2026-10-04T12:00:00Z",
        "expires_at": "2026-10-04T13:00:00Z",
        "native_status": "success",
        "native_reason": "upstream build and tests passed; never evaluated",
        "payload_digest": digest_of(payload),
        "evidence_refs": [],
    }
    signature = oap_evidence.sign_envelope(envelope, seed)
    trust_path = tmp_path / "trust.json"
    trust_path.write_text(json.dumps({"entries": [{
        "producer_id": "upstream-ci-1",
        "key_id": envelope["producer_key_id"],
        "public_key": ed25519.public_key(seed).hex(),
        "audience": "oap-observer",
        "direction": "devgate-to-oap",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": "2027-01-01T00:00:00Z",
        "revoked": False,
        "revocation_version": 1,
    }]}), encoding="utf-8")
    trust = TrustStore.load(str(trust_path))
    return envelope, signature, trust, payload


def test_a_signed_upstream_artifact_is_rejected_at_the_decision_level(tmp_path):
    """coh-int-04: valid signature, successful build — and still NOT a
    coherence decision. The rejection is by class, at the decision level."""
    envelope, signature, trust, payload = _signed_upstream_envelope(tmp_path)
    verified, why = oap_evidence.verify_envelope(
        envelope, signature, trust, payload=payload,
        audience="oap-observer", reference_time="2026-10-04T12:30:00Z")
    assert verified, f"the upstream artifact must really be signed: {why}"

    admitted, reason, kind = consumer_policy.admit_decision_record(envelope)
    assert not admitted, "a signed upstream envelope must not be admitted as a decision"
    assert kind == "oap-evidence-envelope"
    assert reason.startswith("upstream-record-is-not-a-coherence-decision")

    # A plain upstream build/test record is the same class of refusal.
    admitted, reason, kind = consumer_policy.admit_decision_record(
        {"status": "success", "conclusion": "success", "tests": "passed"})
    assert not admitted and kind == "upstream-record", (admitted, reason)

    # And the promotion seam names it: a run directory whose "decision" is the
    # upstream envelope is refused with the named reason, not a generic error.
    run_dir = tmp_path / "upstream-run"
    run_dir.mkdir()
    (run_dir / "result.json").write_text(json.dumps(envelope), encoding="utf-8")
    ok, reason = attest.verify_promotion(
        str(run_dir), SIGNER_DOC, envelope["subject_digest"])
    assert not ok, "a signed upstream artifact must never promote"
    assert reason.startswith("upstream-record-is-not-a-coherence-decision"), reason

    # A canonical result IS admitted to verification (negative control).
    ok, _reason, kind = consumer_policy.admit_decision_record(
        {"api_version": "devgate.spec-coherence.result/v1", "decision": "PASS"})
    assert ok and kind == "canonical-result"


def test_an_upstream_record_is_accepted_only_as_an_explicit_assertion_input(tmp_path):
    """coh-int-04's allowed use: "Such records may be inputs to explicit
    assertions." The same upstream record's digest as a captured fact — the
    run evaluates normally; the record never became a decision."""
    envelope, _sig, _trust, payload = _signed_upstream_envelope(tmp_path)
    req, out = fx.build_root(tmp_path, declared_name="widget",
                             approved_name="widget", stage=2)
    ctx_path = tmp_path / "ctx" / "context.json"
    ctx = json.loads(ctx_path.read_text(encoding="utf-8"))
    # The upstream record is accepted where the contract says it may be: as an
    # EXPLICIT assertion input — a captured fact whose content is the record.
    facts_dir = tmp_path / "ctx" / "facts"
    facts_dir.mkdir(exist_ok=True)
    raw = json.dumps(envelope, sort_keys=True).encode()
    (facts_dir / "upstream-build-record").write_bytes(raw)
    ctx["captured_facts"] = [{
        "fact_id": "upstream-build-record",
        "digest": canon.digest_bytes("file/v1", raw),
        "source": "upstream-ci-1",
        "captured_at": "2026-09-17T00:00:00Z",
    }]
    ctx_path.write_text(json.dumps(ctx), encoding="utf-8")
    req_doc = json.loads(req.read_text(encoding="utf-8"))
    req_doc["context"]["expected_digest"] = canon.digest_obj("context/v1", ctx)
    req.write_text(json.dumps(req_doc), encoding="utf-8")
    code, res = _run(req, out)
    assert code == result.EXIT_PASS, res
    assert res["decision"] == "PASS"

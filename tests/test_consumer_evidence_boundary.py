# // spec: coh-consumer-evidence-01, coh-consumer-evidence-02, coh-consumer-evidence-03
# // spec: coh-consumer-evidence-04, coh-consumer-evidence-05, coh-consumer-evidence-06
# // spec: coh-consumer-evidence-07
"""The consumer-evidence boundary acceptance battery (coh-consumer-evidence-01..07).

One behavioral control per scenario of the boundary family. The hub's consumer
side is driven through its REAL code paths — the promotion seam
(`attest.verify_promotion`), the decision-level gate (`consumer_policy`), the
observe-only v2 boundary (`oap_observer`), the trusted context loader
(`context`), the coverage report (`hub.sweep`), the evidence sealer
(`evidence`) — against hermetic fixtures and a FAKE EFFECT SINK.

The sink is the consumer's only effect surface: an effect is "performed" in
this battery exactly when the sink records it. Every fixture write stays under
pytest's tmp_path, and coh-consumer-evidence-07's matrix confirms the fixtures
caused no external system write — the sink is the only path an authorized
effect could take, and it records nothing but the permitted case.

Each test names the requirement it demonstrates and asserts the scenario's
WHEN/THEN against the outcome — never a scenario-words match.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hub import sweep  # noqa: E402
from hub.coherence import (attest, canon, consumer_policy,  # noqa: E402
                           context, ed25519_vetted, evidence, invoke,
                           oap_observer, result, oap_v2_producer)
from tests.fixtures.coherence import fixtures as fx
from tests.fixtures.consumer_boundary import OapWorld, OAP_SEED

SIGNER_DOC = fx.signer_set("a" * 64)


def _run(req_path: Path, out_dir: Path):
    """One real `python3 -m hub.coherence --request` run (the real service)."""
    proc = subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env={**os.environ, **fx.cli_env()})
    rp = out_dir / "result.json"
    parsed = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return proc.returncode, parsed


def _world(tmp: Path, *, declared="widget", approved="widget", stage=2,
           semantics="fresh-promotion", exceptions=None, subject_files=None):
    req, out = fx.build_root(
        tmp, declared_name=declared, approved_name=approved, stage=stage,
        semantics=semantics, exceptions=exceptions,
        assertions=[fx.assertion(aid="a1")], subject_files=subject_files)
    code, res = _run(req, out)
    return code, res, out


class FakeEffectSink:
    """The consumer's external effect surface, faked (coh-consumer-evidence-07).

    `promote` drives the real promotion seam and records the effect only when
    the consumer's own authorization path grants it. Nothing else in this
    battery can reach an external system: the sink is the sole effect path.
    """

    def __init__(self):
        self.effects = []

    def promote(self, run_dir, candidate_digest, **kwargs):
        ok, reason = attest.verify_promotion(
            str(run_dir), SIGNER_DOC, candidate_digest, **kwargs)
        if ok:
            self.effects.append(("promote", str(run_dir), candidate_digest))
        return ok, reason


# --- coh-consumer-evidence-01: evidence does not authorize consumer effects ---

def test_coh_consumer_evidence_01_a_passing_check_is_not_an_effect_grant(tmp_path):
    """Scenario: a passing check is not an effect grant.

    A REAL PASS run for a real immutable subject — valid attestation, bound
    digests — presented where the consumer has NO independent authorization
    for the effect (replay semantics: a replay never authorizes promotion).
    The consumer performs no effect (the fake sink records nothing), and the
    evaluator result remains evidence only: it still verifies as evidence.
    The observe-only boundary says the same at the envelope level: an
    accepted observation is `non-authorizing:observed`, and a signed upstream
    record is rejected BY NAME at the decision level.
    """
    code, res, out = _world(tmp_path / "replay", semantics="replay")
    assert code == result.EXIT_PASS, res
    assert res["decision"] == "PASS" and res["semantics"] == "replay"

    sink = FakeEffectSink()
    may_promote, reason = consumer_policy.promotion_verdict(
        res["decision"], res["semantics"], stage=2)
    assert not may_promote, "a replayed PASS must not authorize the effect"
    assert reason == consumer_policy.NOT_FRESH, reason
    # The seam refuses too: a replay run carries no promotion attestation by
    # construction (seal_run signs promotion-authorizing runs only) — the
    # evidence is there, the authorization is not.
    ok, reason = sink.promote(out, res["subject_digest"])
    assert not ok and reason == "missing-artifact", (ok, reason)
    assert sink.effects == [], "no effect was performed: the sink is empty"

    # The result remains EVIDENCE: the sealed run's artifacts are intact —
    # the refusal was the consumer's authorization, not the evidence.
    for artifact in ("result.json", "evidence-manifest.json",
                     "run-envelope.json"):
        assert (out / artifact).is_file(), artifact

    # The observe-only boundary: a valid, trusted, fully-bound envelope is
    # observed — and the observation authorizes nothing.
    if ed25519_vetted.AVAILABLE:
        oap = OapWorld(tmp_path / "oap")
        obs = oap.observe()
        assert obs.accepted and obs.reason == "non-authorizing:observed", obs
        assert oap_observer.NON_AUTHORIZING is True
        # And a signed upstream envelope is evidence, never a decision.
        admitted, why, kind = consumer_policy.admit_decision_record(
            {"contract_version": "devgate.oap-evidence/v2",
             "native_status": "success"})
        assert not admitted and kind == "oap-evidence-envelope", (admitted, why)


def test_coh_consumer_evidence_01_consumer_authorizes_a_permitted_effect(tmp_path):
    """Scenario: consumer authorizes a permitted effect.

    The SAME valid PASS result under fresh-promotion semantics promotes — but
    only because the consumer's OWN authorization path (the decision gate +
    the sink's promote) permits it. The advisory branch proves the same: an
    ADVISORY decision advances ONLY under the central, stage-scoped acceptance
    the consumer provisions — the evaluator's output alone never grants it.
    """
    sink = FakeEffectSink()
    code, res, out = _world(tmp_path / "pass")
    assert code == result.EXIT_PASS, res
    ok, reason = sink.promote(out, res["subject_digest"])
    assert (ok, reason) == (True, "ok"), (ok, reason)
    assert sink.effects == [("promote", str(out), res["subject_digest"])], \
        sink.effects

    # ADVISORY: the consumer's central policy — not the evaluator — decides.
    exc = [fx.exception_entry("a1", 1, "README.md", "identity-mismatch",
                              expires_at="2026-12-31T00:00:00Z")]
    code, res, out = _world(tmp_path / "adv", declared="other", exceptions=exc)
    assert code == result.EXIT_ADVISORY, res
    ok, reason = sink.promote(out, res["subject_digest"])
    assert not ok and reason.startswith(consumer_policy.NOT_ACCEPTED), (ok, reason)
    ok, reason = sink.promote(out, res["subject_digest"],
                              policy_bundle={"advisory_promotion":
                                             {"accepted_stages": [2]}}, stage=2)
    assert (ok, reason) == (True, "ok"), (ok, reason)
    assert len(sink.effects) == 2, sink.effects  # exactly the two permitted


# --- coh-consumer-evidence-02: required evidence validated against the subject ---

def test_coh_consumer_evidence_02_matching_evidence_is_accepted(tmp_path):
    """Scenario: matching evidence is accepted for consideration.

    Every required binding matches: the run's result verifies under the
    provisioned signer set (attest.verify_run), the attestation binds the
    exact subject/policy/context/evaluator identities, and the candidate
    digest presented for promotion is the result's own. The evidence is
    accepted FOR CONSIDERATION — promotion itself is still the consumer
    policy's independent decision.
    """
    code, res, out = _world(tmp_path / "match")
    assert code == result.EXIT_PASS, res
    assert attest.verify_run(str(out), SIGNER_DOC) == (True, "ok")
    ok, reason = attest.verify_promotion(str(out), SIGNER_DOC,
                                         res["subject_digest"])
    assert (ok, reason) == (True, "ok"), (ok, reason)
    # The attestation binds the exact identities the evidence names.
    att = json.loads((out / "attestation.json").read_text(encoding="utf-8"))
    bound = att["bound"]
    assert bound["subject_digest"] == res["subject_digest"]
    assert bound["evidence_manifest_digest"] == res["evidence_manifest_digest"]


def test_coh_consumer_evidence_02_subject_or_version_differs(tmp_path):
    """Scenario: evidence subject or version differs.

    A result presented for a DIFFERENT subject is refused (the wrong digest,
    then the openspec digest as the candidate). A result bound through an
    UNSUPPORTED contract version is refused by the consumer's version gate,
    and a result whose binding does not match the envelope is refused at
    cross-bind — none of them can authorize the operation.
    """
    code, res, out = _world(tmp_path / "diff")
    assert code == result.EXIT_PASS, res
    for wrong in ("sha256:" + "c" * 64, res["openspec_digest"]):
        ok, reason = attest.verify_promotion(str(out), SIGNER_DOC, wrong)
        assert not ok and reason == "candidate-digest-mismatch", (ok, reason)

    if ed25519_vetted.AVAILABLE:
        oap = OapWorld(tmp_path / "oap")
        # Unsupported contract version: the v1 wire is not a supported version.
        downgraded = oap.raw.replace(
            b'"contract_version":"devgate.oap-evidence/v2"',
            b'"contract_version":"devgate.oap-evidence/v1"', 1)
        obs = oap.observe(raw=downgraded)
        assert not obs.accepted
        assert obs.reason.split(":", 1)[0] == "unsupported-contract-version", obs
        # Unverifiable binding: the producer presents an envelope claiming the
        # original subject while bundling a result for a DIFFERENT subject.
        # The wire verifies (produce binds the altered result's digests
        # afresh); cross-bind refuses the semantic mismatch.
        altered = json.loads(oap.result.decode("utf-8"))
        altered["subject_digest"] = "sha256:" + "9" * 64
        altered_bytes = canon.canon(altered)
        raw2 = oap_v2_producer.produce(
            oap.body, payload=oap.payload, result=altered_bytes,
            evidence_manifest=oap.evidence_manifest, attestation=oap.attestation,
            seed=OAP_SEED)
        obs = oap.observe(raw=raw2, result=altered_bytes)
        assert not obs.accepted
        assert obs.reason == "result-binding-mismatch:subject_digest", obs


# --- coh-consumer-evidence-03: mandatory fail-closed, advisory non-authorizing ---

def test_coh_consumer_evidence_03_required_evidence_is_unavailable(tmp_path):
    """Scenario: required evidence is unavailable.

    The mandatory path, driven through the real runtime: an assertion whose
    evaluator is not approved (the check is unavailable) is UNRESOLVED with
    enforcement BLOCK and the unresolved check RECORDED in the ledger; a
    dependency-blocked assertion raises the run-level ERROR-execution
    condition. At the decision gate, a non-PASS decision (ERROR/UNKNOWN)
    halts promotion — the consumer withholds the effect.
    """
    from hub.coherence import evaluate
    planned = [
        {"id": "a1", "version": 1,
         "evaluator": {"id": "devgate.builtin.not-approved",
                       "digest": "sha256:" + "a" * 64},
         "subjects": [{"kind": "file", "path": "README.md"}],
         "dependencies": []},
        {"id": "a2", "version": 1,
         "evaluator": {"id": "devgate.builtin.identity-consistency",
                       "digest": "sha256:" + "a" * 64},
         "subjects": [{"kind": "file", "path": "README.md"}],
         "dependencies": ["a1"]},
    ]
    run = evaluate.run(planned, {}, str(tmp_path))
    rows = {r["assertion_id"]: r for r in run["ledger"]}
    assert rows["a1"]["outcome"] == "UNRESOLVED", rows["a1"]
    assert rows["a1"]["reason"] == "unapproved-evaluator", rows["a1"]
    assert rows["a1"]["enforcement"] == "BLOCK", rows["a1"]
    assert rows["a2"]["reason"] == "dependency-blocked", rows["a2"]
    assert run["error"] is not None and run["error"]["class"] == "execution", run
    # The unresolved check is RECORDED, and the decision gate halts.
    assert consumer_policy.promotion_verdict(
        "ERROR", "fresh-promotion", stage=2) == (
        False, "sealed-decision-not-promotion-pass: decision='ERROR'")
    assert consumer_policy.promotion_verdict(
        "UNKNOWN", "fresh-promotion", stage=2)[0] is False


def test_coh_consumer_evidence_03_advisory_check_is_unavailable(tmp_path):
    """Scenario: advisory check is unavailable.

    The classification is the consumer's policy's, not the evaluator's: an
    ADVISORY decision with no centrally accepted policy is reported as
    advisory state and DENIED — it is never represented as a mandatory pass
    or an effect grant. The same advisory run promotes ONLY when the central
    policy accepts it at this stage.
    """
    accepted, reason = consumer_policy.central_advisory_acceptance(None, 2)
    assert not accepted
    assert reason.startswith(consumer_policy.NOT_ACCEPTED), reason

    exc = [fx.exception_entry("a1", 1, "README.md", "identity-mismatch",
                              expires_at="2026-12-31T00:00:00Z")]
    code, res, out = _world(tmp_path / "adv", declared="other", exceptions=exc)
    assert code == result.EXIT_ADVISORY, res
    ok, reason = attest.verify_promotion(str(out), SIGNER_DOC,
                                         res["subject_digest"])
    assert not ok and reason.startswith("advisory-not-accepted"), (ok, reason)
    ok, reason = attest.verify_promotion(
        str(out), SIGNER_DOC, res["subject_digest"],
        policy_bundle={"advisory_promotion": {"accepted_stages": [2]}}, stage=2)
    assert (ok, reason) == (True, "ok"), (ok, reason)


# --- coh-consumer-evidence-04: context from the consumer's trusted authority ---

def test_coh_consumer_evidence_04_untrusted_content_cannot_choose_context(tmp_path):
    """Scenario: untrusted content attempts to choose tenant or tool.

    The evaluation context comes from the control-plane-issued manifest or
    not at all: a context without an issuance fails the loader, a widened
    stage fails it, and an unsigned context fails it whenever a control-plane
    key IS configured (the consumer's trusted authority, not the subject's).
    At the envelope boundary, a producer-controlled tenant reference that
    differs from the consumer's expected context is rejected — the consumer's
    own provisioned context wins, and cannot be widened.
    """
    code, res, out = _world(tmp_path / "ctx")
    assert code == result.EXIT_PASS, res
    good = json.loads((tmp_path / "ctx" / "ctx" / "context.json").read_text())

    no_issuance = dict(good)
    no_issuance.pop("issuance", None)
    (tmp_path / "c1").mkdir()
    (tmp_path / "c1" / "context.json").write_text(json.dumps(no_issuance))
    try:
        context.load(str(tmp_path / "c1"))
        raise AssertionError("a context without an issuance must be refused")
    except context.ContextError as e:
        assert "issuance" in str(e), e

    widened = dict(good, stage=99)
    (tmp_path / "c2").mkdir()
    (tmp_path / "c2" / "context.json").write_text(json.dumps(widened))
    try:
        context.load(str(tmp_path / "c2"))
        raise AssertionError("a context with a widened stage must be refused")
    except context.ContextError as e:
        assert "stage" in str(e), e

    # A control-plane key configured: the unsigned fixture context is refused.
    with mock.patch.dict(os.environ, {"HUB_COHERENCE_CP_KEY": "ab" * 32}):
        try:
            context.load(str(tmp_path / "ctx" / "ctx"))
            raise AssertionError("an unsigned context under a configured key "
                                 "must be refused")
        except context.ContextError as e:
            assert "unsigned" in str(e), e

    if ed25519_vetted.AVAILABLE:
        oap = OapWorld(tmp_path / "oap")
        forged = oap.raw_with(tenant_or_project_id="attacker-project")
        obs = oap.observe(raw=forged)
        assert not obs.accepted
        assert obs.reason == "context-mismatch:tenant_or_project_id", obs


def test_coh_consumer_evidence_04_opaque_references_do_not_disclose_secrets(tmp_path):
    """Scenario: a secret is present in input context.

    The consumer holds a secret needed for the operation (a synthetic token
    in the subject tree). The references it constructs for evaluation are
    OPAQUE: every binding on the request is a sha256 digest over the real
    content, the policy reference comes from the context's SIGNED binding
    (not recomputed), and no secret value appears anywhere in the request.
    """
    secret = "glntoken-SUPERSECRET42"
    tmp = tmp_path / "secret"
    req, out = fx.build_root(
        tmp, stage=2,
        subject_files={"README.md": "# product: widget\n",
                       "creds.env": f"DEPLOY_TOKEN={secret}\n"})
    request = invoke.build_request(
        str(tmp / "subject"), str(tmp / "openspec"), str(tmp / "policy"),
        str(tmp / "ctx"), str(out))
    text = json.dumps(request)
    assert secret not in text, "the request must not disclose the secret value"
    for ref in (request["subject"], request["openspec"], request["policy"],
                request["context"]):
        digest = ref["expected_digest"]
        assert digest.startswith("sha256:") and len(digest) == 71, digest
    # The policy reference is the context's signed binding, not recomputed.
    ctx = context.load(str(tmp / "ctx"))
    assert request["policy"]["expected_digest"] == \
        ctx["policy_binding"]["expected_digest"]


# --- coh-consumer-evidence-05: coverage claims name the checked surfaces ---

def test_coh_consumer_evidence_05_an_unintegrated_route_is_not_counted():
    """Scenario: an effect route is not integrated.

    Three declared routes; the sweep reached two, one of them clean and one
    never successfully scanned, and the third never reached at all. The
    report identifies the unreached route (`unreachable_by_construction`)
    and the unfinished one, counts only the evidenced route as scanned, and
    the incomplete coverage exits 4 — the unintegrated route is not counted
    as covered.
    """
    report = sweep.summarize(
        ["route-a", "route-b", "route-c"], ["route-a", "route-b"],
        {"route-a": {"state": "clean"}, "route-b": {"state": "pending"}},
        reach_identity="sweep-1")
    assert report["declared"] == 3 and report["reached"] == 2
    assert report["scanned"] == 1, "only the evidenced route is counted"
    states = {r["name"]: r["state"] for r in report["repos"]}
    assert states["route-c"] == "unreachable_by_construction", states
    assert report["unfinished"] == ["route-b"], report["unfinished"]
    assert report["coverage_complete"] is False
    assert sweep.sweep_exit_code(report) == 4


def test_coh_consumer_evidence_05_coverage_is_reported():
    """Scenario: coverage is reported.

    With checks integrated at a named set of routes, the report is limited to
    those evidenced entry points: declared/reached/scanned are exact counts
    over the DECLARED set (a route reached but never declared does not widen
    the claim), complete coverage exits 0 — and no claim of universal
    interception exists anywhere in the report.
    """
    report = sweep.summarize(
        ["route-a", "route-b"], ["route-a", "route-b", "route-x"],
        {"route-a": {"state": "clean"}, "route-b": {"state": "findings"},
         "route-x": {"state": "clean"}},
        reach_identity="sweep-1")
    assert report["declared"] == 2 and report["reached"] == 2
    assert report["scanned"] == 2, "route-x is reached but undeclared"
    assert report["coverage_complete"] is True
    assert sweep.sweep_exit_code(report) == 1  # findings, but complete
    assert not any(r["name"] == "route-x" for r in report["repos"])


# --- coh-consumer-evidence-06: consumer evidence is minimized ---

def test_coh_consumer_evidence_06_sensitive_content_is_minimized(tmp_path):
    """Scenario: sensitive content is present.

    A finding carries a synthetic secret. Sealed under the existing
    redaction convention, the evidence contains neither the raw secret nor
    unrelated content: only the minimum-disclosure fields, the granted
    secret scrubbed to [REDACTED], and the fail-safe — a secret the value
    scrub cannot reach (a dict KEY) is an evidence ERROR, never a silent
    seal. The bundle verifies against its manifest digest.
    """
    secret = "glntoken-SUPERSECRET42"
    findings = [{"assertion_id": "a1", "finding_key": "k1",
                 "subject_locations": ["README.md"],
                 "expected": f"token={secret}",
                 "observed": f"token={secret} seen in the subject"}]
    manifest_digest = evidence.seal(findings, str(tmp_path / "ev"),
                                    redact=[secret])
    files = sorted((tmp_path / "ev" / "evidence" / "findings").glob("*.json"))
    assert len(files) == 1
    text = files[0].read_text(encoding="utf-8")
    assert secret not in text, "the raw secret must not be sealed"
    assert "[REDACTED]" in text
    obj = json.loads(text)
    assert set(obj) == {"assertion_id", "finding_key", "subject_locations",
                        "expected", "observed"}, set(obj)
    assert evidence.verify(str(tmp_path / "ev"), manifest_digest) is True

    # The fail-safe: a secret in a dict KEY survives the value scrub — an
    # unredacted secret in sealed evidence is an error, never a silent seal.
    sneaky = [{"assertion_id": "a2", "finding_key": "k2",
               "subject_locations": ["README.md"], "expected": "x",
               "observed": {f"granted={secret}": "leaked"}}]
    try:
        evidence.seal(sneaky, str(tmp_path / "ev2"), redact=[secret])
        raise AssertionError("the fail-safe must refuse the unredacted seal")
    except evidence.EvidenceError as e:
        assert "unredacted-secret-in-sealed-evidence" in str(e), e


# --- coh-consumer-evidence-07: the acceptance matrix, no external effects ---

def test_coh_consumer_evidence_07_outcome_matrix_runs_locally(tmp_path):
    """Scenario: required outcome matrix runs locally.

    The full matrix — ALLOW, DENY, UNAVAILABLE, MISMATCH — against ONE fake
    effect sink over hermetic fixtures: fresh PASS promotes (the one recorded
    effect), FAIL halts, the replayed PASS and the unaccepted ADVISORY are
    withheld, and a result bound to a different subject is refused. The sink
    is the only effect surface in the battery and it recorded exactly one
    effect: the fixtures caused no external system write.
    """
    sink = FakeEffectSink()

    code, allow, allow_out = _world(tmp_path / "allow")
    assert code == result.EXIT_PASS, allow
    code, deny, deny_out = _world(tmp_path / "deny", declared="other")
    assert code == result.EXIT_FAIL, deny
    code, replay, replay_out = _world(tmp_path / "replay", semantics="replay")
    assert code == result.EXIT_PASS, replay
    exc = [fx.exception_entry("a1", 1, "README.md", "identity-mismatch",
                              expires_at="2026-12-31T00:00:00Z")]
    code, advisory, advisory_out = _world(tmp_path / "adv", declared="other",
                                          exceptions=exc)
    assert code == result.EXIT_ADVISORY, advisory

    outcomes = [
        ("allow", sink.promote(allow_out, allow["subject_digest"])),
        ("deny", sink.promote(deny_out, deny["subject_digest"])),
        ("unavailable-replay", sink.promote(replay_out, replay["subject_digest"])),
        ("unavailable-advisory", sink.promote(
            advisory_out, advisory["subject_digest"])),
        ("mismatch", sink.promote(allow_out, "sha256:" + "c" * 64)),
    ]
    assert outcomes[0][1] == (True, "ok"), outcomes[0]
    assert outcomes[1][1][1].startswith("sealed-decision-not-promotion-pass")
    assert outcomes[2][1] == (False, "missing-artifact"), outcomes[2]
    assert outcomes[3][1][1].startswith(consumer_policy.NOT_ACCEPTED)
    assert outcomes[4][1][1] == "candidate-digest-mismatch"
    assert sink.effects == [("promote", str(allow_out),
                             allow["subject_digest"])], sink.effects
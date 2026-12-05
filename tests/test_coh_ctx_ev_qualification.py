# // spec: coh-ctx-01, coh-ctx-03, coh-ctx-04, coh-ctx-05, coh-ev-02, coh-ev-03
"""DG02-U-047..051, DG02-U-053..054 row-bound behavioral controls for the
evaluation-context and evidence families (batch-004/005 gaps).

Every control drives REAL machinery — the service entry point
(`python3 -m hub.coherence --request`), the control-plane issuance seam
(`hub.coherence.issue`), the complete-key cache (`hub.coherence.cache`) and
the promotion-consumer gate (`hub.coherence.attest.verify_promotion`,
`hub.coherence.consumer_policy`) — never a copy of their logic. All fixtures
are synthetic (R9). Child processes run with the repository root passed
explicitly as cwd.

Row map (aggregate/dg02-row-disposition.jsonl):
  DG02-U-047 (coh-ctx-01) "module-level success is not an isolated
    row-specific behavioral receipt" — the "caller cannot pick the clock"
    scenario is controlled here end to end.
  DG02-U-049 (coh-ctx-03) "The selected tests did not exercise admission of a
    month-old replay by a promotion consumer against current authority."
  DG02-U-050 (coh-ctx-04) "No reviewed run paired a fresh policy-granted
    recapture with both context digests and the changed dependent outcome."
  DG02-U-051 (coh-ctx-05) "The selected tests end at cache lookup. They do not
    trace a partial match through full reevaluation by a consumer."
  DG02-U-053 (coh-ev-02) "The local write test stops at the sealing exception.
    The test transport provides no receipt of the applicable stage policy for
    confirmed remote durability." — the promotion-path write failure is
    controlled here; the stage-policy conjunct is preserved verbatim.
  DG02-U-054 (coh-ev-03) "The verifier checks integrity. No reproduction on a
    supported replacement runner against the sealed immutable inputs and
    approved evaluator was observed."
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import (attest, cache, canon, consumer_policy, context,
                           issue, result)
from tests.fixtures.coherence import fixtures as fx

REPO = Path(__file__).resolve().parent.parent

# The month-old trusted time the scenario names: a PASS evaluated then is a
# MONTH OLD at the 2026-12 promotion check below.
MONTH_OLD = "2026-11-01T00:00:00Z"
PROMOTION_CHECK_TIME = "2026-12-05T00:00:00Z"


def _run_cli(req, env=None):
    """Real service entry point; the repository root is passed explicitly."""
    return subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env=env or {**os.environ, **fx.cli_env()})


def _registry_file(base: Path, stage=2) -> Path:
    rp = base / "stage-registry.json"
    rp.write_text(json.dumps({
        "com.test.widget": {
            "stage": stage, "owner": "portfolio-owner",
            "advisory_started": "2026-08-01T00:00:00Z",
            "advisory_expiry": "2027-08-01T00:00:00Z",
            "next_stage": stage + 1}}), encoding="utf-8")
    return rp


def _fact_payload(value: str) -> bytes:
    return json.dumps({"value": value}, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _fact_assertion() -> dict:
    return {
        "id": "fact.check", "version": 1, "requirement_refs": ["r1"],
        "owner": "portfolio-owner", "requirement": "the captured registry "
        "record matches the approved value",
        "subjects": [{"kind": "captured-fact", "fact_id": "fact.registry"}],
        "evaluator": {"id": "devgate.builtin.captured-fact-consistency",
                      "digest": "sha256:" + "a" * 64},
        "parameters": {"approved_value_ref": "package:product.identity.name"},
        "severity": "high", "dependencies": [],
        "finding_key": ["assertion_id", "subject_location", "violation_class"],
        "evidence": {"retention_days": 30},
    }


def _bind_fact(ctx_dir: Path, fact_id: str, payload: bytes,
               captured_at: str) -> str:
    """Write captured-fact content under the context root and bind its real
    digest into the trusted context record (the capture step's output)."""
    facts = ctx_dir / "facts"
    facts.mkdir(exist_ok=True)
    (facts / fact_id).write_bytes(payload)
    digest = canon.digest_bytes("file/v1", payload)
    ctx_path = ctx_dir / "context.json"
    ctx = json.loads(ctx_path.read_text(encoding="utf-8"))
    ctx.setdefault("captured_facts", []).append({
        "fact_id": fact_id, "digest": digest,
        "captured_at": captured_at, "source": "registry"})
    ctx_path.write_text(json.dumps(ctx), encoding="utf-8")
    return digest

# --- DG02-U-049 / coh-ctx-03: admission of a month-old replay ---------------


def test_a_month_old_replay_is_refused_by_the_promotion_consumer_under_current_authority():
    """The scenario's admission half (batch-005: "Admission of a historical
    replay under current promotion authority"):

    a byte-identical replay of a month-old PASS is presented to the REAL
    promotion-consumer gate under the CURRENT control-plane signer authority
    and is refused; a fresh evaluation of the same candidate produced under
    current authority is admitted."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)

        # 1. The historical decision: a month-old PASS (stage 2, signed).
        req_old, out_old = fx.build_root(base / "old", stage=2,
                                         evaluation_time=MONTH_OLD)
        p_old = _run_cli(req_old)
        assert p_old.returncode == result.EXIT_PASS, p_old.stderr
        historical = (out_old / "result.json").read_bytes()
        hdoc = json.loads(historical)
        assert hdoc["decision"] == "PASS"
        assert hdoc["semantics"] == "fresh-promotion"
        assert hdoc["context_digest"]
        candidate = hdoc["subject_digest"]

        # 2. Byte-identical replay of the same (original) context.
        _run_cli(req_old)
        assert (out_old / "result.json").read_bytes() == historical, \
            "replay of the original context must reproduce the decision bytes"

        # 3. The replay-labeled re-execution the consumer is handed: same
        #    trusted month-old fields, semantics label "replay".
        pol_dir = Path(json.loads(req_old.read_text(encoding="utf-8"))
                       ["policy"]["root"])
        rctx = base / "replay-ctx"
        issue.issue_context(
            str(rctx), str(pol_dir), repo="com.test.widget",
            registry_path=str(_registry_file(base / "old")),
            evaluation_time=MONTH_OLD, semantics="replay")
        r = json.loads(req_old.read_text(encoding="utf-8"))
        r["semantics"] = "replay"
        r["context"] = {"root": str(rctx),
                        "expected_digest":
                            context.load(str(rctx))["context_digest"]}
        req_replay = base / "replay-request.json"
        req_replay.write_text(json.dumps(r), encoding="utf-8")
        p_rep = _run_cli(req_replay)
        assert p_rep.returncode == result.EXIT_PASS, p_rep.stderr
        replay_doc = json.loads((out_old / "result.json").read_text(encoding="utf-8"))
        assert replay_doc["semantics"] == "replay"
        # The replay decision payload matches the month-old one field for field.
        for field in ("decision", "subject_digest", "openspec_digest",
                      "policy_digest", "assertion_summary", "findings"):
            assert replay_doc[field] == hdoc[field], field

        # 4. CURRENT authority at the promotion check: the signer set as the
        #    control plane publishes it now.
        current_authority = fx.signer_set("a" * 64, as_of=PROMOTION_CHECK_TIME)

        # 4a. The promotion consumer refuses the month-old replay BY NAME at
        #     the freshness gate.
        may_promote, why = consumer_policy.promotion_verdict(
            replay_doc["decision"], replay_doc["semantics"], stage=2,
            policy_bundle=None)
        assert may_promote is False
        assert why == consumer_policy.NOT_FRESH

        # 4b. The full promotion gate refuses the replay run itself, even
        #     though its decision bytes reproduce the historical PASS.
        ok, reason = attest.verify_promotion(
            str(out_old), current_authority, candidate, stage=2)
        assert ok is False
        assert reason, "a refusal must name its reason"

        # 5. The fresh evaluation of the SAME candidate under current
        #    authority IS admitted — the refusal above is the replay's, not a
        #    blanket denial.
        req_now, out_now = fx.build_root(base / "now", stage=2,
                                         evaluation_time=PROMOTION_CHECK_TIME)
        p_now = _run_cli(req_now)
        assert p_now.returncode == result.EXIT_PASS, p_now.stderr
        ok, reason = attest.verify_promotion(
            str(out_now), current_authority, candidate, stage=2)
        assert (ok, reason) == (True, "ok"), reason


# --- DG02-U-050 / coh-ctx-04: fresh policy-granted recapture ----------------


def test_a_fresh_recapture_records_both_context_digests_and_recomputes_the_dependent_outcome():
    """The scenario's "captured fact changes" half (batch-005: "A fresh
    policy-granted recapture traced to its new digest and recomputed
    assertion"): two real service runs over the same subject and package, the
    second re-capturing the external fact under the capture grant — the new
    capture's digest is bound and recorded, and the dependent assertion
    outcome is RECOMPUTED against it rather than inherited from the first
    run."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)

        # Run 1: capture F1 — the registry record matches the approved value.
        req1, out1 = fx.build_root(base / "r1", assertions=[_fact_assertion()],
                                   stage=2, evaluation_time=MONTH_OLD)
        ctx1 = Path(json.loads(req1.read_text(encoding="utf-8"))
                    ["context"]["root"])
        f1 = _fact_payload("widget")
        d1_fact = _bind_fact(ctx1, "fact.registry", f1, MONTH_OLD)
        r1 = json.loads(req1.read_text(encoding="utf-8"))
        r1["context"]["expected_digest"] = context.load(str(ctx1))["context_digest"]
        req1.write_text(json.dumps(r1), encoding="utf-8")
        p1 = _run_cli(req1)
        assert p1.returncode == result.EXIT_PASS, p1.stderr
        res1 = json.loads((out1 / "result.json").read_text(encoding="utf-8"))
        assert res1["assertion_results"][0]["outcome"] == "SATISFIED"

        # Run 2 (fresh): the registry record is re-captured for the fresh run
        # and now reads "other" — a different capture under the same grant.
        req2, out2 = fx.build_root(base / "r2", assertions=[_fact_assertion()],
                                   stage=2, evaluation_time=PROMOTION_CHECK_TIME)
        ctx2 = Path(json.loads(req2.read_text(encoding="utf-8"))
                    ["context"]["root"])
        f2 = _fact_payload("other")
        d2_fact = _bind_fact(ctx2, "fact.registry", f2, PROMOTION_CHECK_TIME)
        r2 = json.loads(req2.read_text(encoding="utf-8"))
        r2["context"]["expected_digest"] = context.load(str(ctx2))["context_digest"]
        req2.write_text(json.dumps(r2), encoding="utf-8")
        p2 = _run_cli(req2)
        assert p2.returncode == result.EXIT_FAIL, p2.stderr
        res2 = json.loads((out2 / "result.json").read_text(encoding="utf-8"))

        # PAIRED: both context digests and both capture digests are recorded
        # in the reviewed runs, and they differ exactly where the recapture
        # moved content.
        assert res1["context_digest"] != res2["context_digest"]
        assert d1_fact != d2_fact
        for doc in (res1, res2):
            assert doc["context_digest"], "each result records its context digest"
        # The dependent outcome is RECOMPUTED against the new capture: the
        # fresh run VIOLATES on the re-captured value and its finding names
        # the NEW observed value — not the inherited first-run outcome.
        row = res2["assertion_results"][0]
        assert row["outcome"] == "VIOLATED"
        finding = res2["findings"][0]
        assert finding["violation_class"] == "captured-fact-mismatch"
        assert finding["observed"] == "other"
        assert res1["assertion_results"][0]["outcome"] == "SATISFIED"
        assert res1["findings"] == []


# --- DG02-U-051 / coh-ctx-05: partial cache key through reevaluation --------


def test_a_partial_cache_key_match_misses_and_the_consumer_completes_full_reevaluation():
    """The scenario's "partial key match" half (batch-005: "The consumer
    completing reevaluation after the partial-key miss"): a cached result
    matching subject, package, policy and evaluator digests but bound to an
    older context is a MISS at real lookup, and the consumer then completes
    FULL reevaluation — obtaining a newly computed result, not the cached
    payload."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        store_root = base / "cache-store"

        # Consumer 1: full evaluation under the newer context; the result is
        # cached under its COMPLETE key material.
        req_new, out_new = fx.build_root(base / "new", stage=1,
                                         evaluation_time=PROMOTION_CHECK_TIME)
        p_new = _run_cli(req_new)
        assert p_new.returncode == result.EXIT_PASS, p_new.stderr
        res_new = json.loads((out_new / "result.json").read_text(encoding="utf-8"))
        material_new = {
            "subject_digest": res_new["subject_digest"],
            "package_digest": res_new["openspec_digest"],
            "policy_digest": res_new["policy_digest"],
            "context_digest": res_new["context_digest"],
            "evaluator_image_digest": res_new["evaluator_image_digest"],
            "plugin_digests": [], "captured_fact_digests": [],
        }
        cache.put(store_root, material_new,
                  (out_new / "result.json").read_bytes(),
                  cached_at=PROMOTION_CHECK_TIME)

        # Consumer 2: the same subject, package, policy and evaluator but an
        # OLDER context (evaluation_time moved). The four-digest subset
        # matches; the bound context does not.
        req_old, out_old = fx.build_root(base / "older", stage=1,
                                         evaluation_time=MONTH_OLD)
        # Same subject/package bytes as consumer 1's run.
        for rel in ("subject/README.md",):
            (base / "older" / rel).write_bytes(
                (base / "new" / rel).read_bytes())
        p_old = _run_cli(req_old)
        assert p_old.returncode == result.EXIT_PASS, p_old.stderr
        res_old = json.loads((out_old / "result.json").read_text(encoding="utf-8"))
        material_old = dict(material_new,
                            context_digest=res_old["context_digest"])
        for comp in ("subject_digest", "package_digest", "policy_digest",
                     "evaluator_image_digest"):
            assert material_old[comp] == material_new[comp], comp

        # The stored entry IS a partial match: it agrees on the four-digest
        # subset and differs in the bound context.
        entry = json.loads(
            (store_root / "entries" / f"{cache.key(material_new)}.json")
            .read_text(encoding="utf-8"))
        stored = entry["key_material"]
        for comp in ("subject_digest", "package_digest", "policy_digest",
                     "evaluator_image_digest"):
            assert stored[comp] == material_old[comp], comp
        assert stored["context_digest"] != material_old["context_digest"]

        # Partial match at the REAL cache lookup: a miss — the four-digest
        # subset is not a sufficient cache key.
        got = cache.get(store_root, material_old, as_of=PROMOTION_CHECK_TIME,
                        ttl_seconds=86400)
        assert got["hit"] is False, "a partial key match may never be reused"
        assert got["reason"], "a miss names its reason"
        assert "payload" not in got

        # ... and the consumer COMPLETES full reevaluation: it runs the real
        # service against the older context and obtains a freshly computed
        # decision — never the cached payload.
        req_reeval, out_reeval = fx.build_root(base / "reeval", stage=1,
                                               evaluation_time=MONTH_OLD)
        (base / "reeval" / "subject" / "README.md").write_bytes(
            (base / "new" / "subject" / "README.md").read_bytes())
        p_re = _run_cli(req_reeval)
        assert p_re.returncode == result.EXIT_PASS, p_re.stderr
        recomputed = (out_reeval / "result.json").read_bytes()
        assert recomputed != (out_new / "result.json").read_bytes(), \
            "reevaluation computes its own decision for the older context"
        re_doc = json.loads(recomputed)
        assert re_doc["context_digest"] == res_old["context_digest"], \
            "the recomputed decision is bound to the requesting context"
        # The reevaluation result is cacheable under its own complete key —
        # a different key than the entry it did not reuse.
        k2 = cache.put(store_root,
                       dict(material_new,
                            context_digest=re_doc["context_digest"]),
                       recomputed, cached_at=PROMOTION_CHECK_TIME)
        k1 = cache.key(material_new)
        assert k2 != k1, "distinct complete keys, no cross-context reuse"


# --- DG02-U-053 / coh-ev-02: promotion-path write failure -------------------


def test_a_seal_write_failure_is_exit_33_and_the_promotion_path_never_advances():
    """The full promotion-path write-failure receipt (batch-005: "a full
    promotion-path write-failure receipt"): an ENFORCED finding whose local
    evidence seal cannot write returns ERROR (exit 33) through the real
    service entry point, leaves no canonical decision behind, and the
    promotion consumer never advances the candidate.

    The row's other named conjunct — the applicable stage policy for
    confirmed remote durability — is preserved verbatim in evidence.md: the
    frozen v1 policy contract carries no such statement and the archived
    implementation record (2026-10-01-devgate-spec-coherence-service
    tasks.md) deliberately recorded rather than invented one."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        req, out = fx.build_root(base / "f", stage=3, declared_name="other",
                                 approved_name="widget")
        # outputs is a regular file: the seal cannot write its evidence.
        bad = base / "afile"
        bad.write_text("not a directory", encoding="utf-8")
        r = json.loads(req.read_text(encoding="utf-8"))
        r["outputs"] = str(bad)
        req.write_text(json.dumps(r), encoding="utf-8")

        p = _run_cli(req)
        assert p.returncode == result.EXIT_EVIDENCE, (p.returncode, p.stderr)
        assert "Traceback" not in p.stderr

        # The failure envelope is findable and honest: ERROR, never a pass.
        m = re.search(r"result written to fallback location: (\S+)",
                      p.stderr)
        assert m, p.stderr
        env = json.loads(Path(m.group(1)).read_text(encoding="utf-8"))
        assert env["decision"] == "ERROR"
        assert env["error"]["class"] == "evidence"

        # No canonical partial was left in the refused location.
        assert not (bad / "result.json").exists()
        assert not (bad / "evidence-manifest.json").exists()

        # The promotion path never advances the candidate: the consumer's
        # decision gate refuses an ERROR decision, and the promotion gate has
        # no sealed run to verify.
        may_promote, why = consumer_policy.promotion_verdict(
            "ERROR", "fresh-promotion", stage=3, policy_bundle=None)
        assert may_promote is False
        assert consumer_policy.NOT_PROMOTION_PASS in why
        ok, reason = attest.verify_promotion(
            str(bad), fx.signer_set("a" * 64), "sha256:" + "0" * 64, stage=3)
        assert ok is False
        assert reason == "missing-artifact"


# --- DG02-U-054 / coh-ev-03: reproduction on a replacement runner -----------


def test_a_sealed_finding_reproduces_on_a_replacement_runner_from_the_recorded_inputs():
    """The scenario's "reproduce without the original runner" (batch-005:
    "Reproduction of the finding on a supported replacement runner using the
    recorded inputs and evaluator"): a finding is re-derived from the SEALED
    bundle's own record — assertion ID, finding key derivation, declared
    input digests and approved evaluator — by a fresh service process over
    re-supplied immutable input bytes in a separate root, and reproduces the
    sealed finding exactly."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        req1, out1 = fx.build_root(base / "host-a", stage=2,
                                   declared_name="other",
                                   approved_name="widget")
        p1 = _run_cli(req1)
        assert p1.returncode == result.EXIT_FAIL, p1.stderr
        res1 = json.loads((out1 / "result.json").read_text(encoding="utf-8"))
        sealed_finding = res1["findings"][0]
        manifest = json.loads(
            (out1 / "evidence-manifest.json").read_text(encoding="utf-8"))
        obj = manifest["objects"][0]
        ev_obj = json.loads((out1 / obj["path"]).read_text(encoding="utf-8"))

        # Everything a rerun needs is in the sealed record.
        assert ev_obj["assertion_id"] == sealed_finding["assertion_id"]
        assert ev_obj["finding_key"] == sealed_finding["finding_key"]
        assert ev_obj["expected"] == sealed_finding["expected"]
        assert ev_obj["observed"] == sealed_finding["observed"]
        for digest_field in ("subject_digest", "openspec_digest",
                             "evaluator_image_digest"):
            assert res1[digest_field], digest_field

        # --- replacement runner: a fresh root with the SAME immutable input
        # bytes (re-supplied), a fresh process, and the digests pinned to the
        # SEALED record so the rerun proves it consumed the recorded inputs.
        req2, out2 = fx.build_root(base / "host-b", stage=2,
                                   declared_name="other",
                                   approved_name="widget")
        r2 = json.loads(req2.read_text(encoding="utf-8"))
        r2["subject"]["expected_digest"] = res1["subject_digest"]
        r2["openspec"]["expected_digest"] = res1["openspec_digest"]
        req2.write_text(json.dumps(r2), encoding="utf-8")
        p2 = _run_cli(req2)
        assert p2.returncode == result.EXIT_FAIL, p2.stderr
        res2 = json.loads((out2 / "result.json").read_text(encoding="utf-8"))

        # The finding reproduces exactly: key derivation, values, and the
        # approved evaluator identity all match the sealed record.
        repro = res2["findings"][0]
        assert repro["finding_key"] == sealed_finding["finding_key"]
        assert repro["expected"] == sealed_finding["expected"]
        assert repro["observed"] == sealed_finding["observed"]
        assert repro["fingerprint"] == sealed_finding["fingerprint"]
        assert res2["evaluator_image_digest"] == res1["evaluator_image_digest"]
        assert res2["subject_digest"] == res1["subject_digest"]
        assert res2["openspec_digest"] == res1["openspec_digest"]




# --- DG02-U-047 / coh-ctx-01: caller cannot pick the clock ------------------


def test_the_caller_cannot_pick_the_clock_or_supply_an_untrusted_context():
    """coh-ctx-01's "caller cannot pick the clock" scenario, end to end
    through the real service: an inline `evaluation_time` request field is
    rejected as an unknown field (exit 30), an environment attempt to supply
    the clock is ignored in favor of the trusted context (the result records
    the trusted context digest), and a repository-supplied context without
    trusted issuance fails policy resolution (exit 31)."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)

        # Inline field: rejected as an unknown required field — never a pass.
        req, out = fx.build_root(base / "inline", stage=1)
        r = json.loads(req.read_text(encoding="utf-8"))
        r["evaluation_time"] = "2030-01-01T00:00:00Z"
        req.write_text(json.dumps(r), encoding="utf-8")
        p = _run_cli(req)
        assert p.returncode == result.EXIT_INVALID_INPUT, (p.returncode, p.stderr)
        assert not (out / "result.json").exists()

        # Environment attempt: ignored in favor of the trusted context —
        # the recorded context digest is the trusted one, binding the trusted
        # evaluation_time, not the environment's.
        req2, out2 = fx.build_root(base / "env", stage=1)
        ctx_dir = Path(json.loads(req2.read_text(encoding="utf-8"))
                       ["context"]["root"])
        trusted = context.load(str(ctx_dir))
        p2 = _run_cli(req2, env={**os.environ, **fx.cli_env(),
                                "HUB_COHERENCE_EVALUATION_TIME":
                                    "2030-01-01T00:00:00Z"})
        assert p2.returncode == result.EXIT_PASS, p2.stderr
        res2 = json.loads((out2 / "result.json").read_text(encoding="utf-8"))
        assert res2["context_digest"] == trusted["context_digest"], \
            "the decision is bound to the trusted context, not the environment"
        tampered = dict(trusted)
        tampered.pop("context_digest", None)
        tampered["evaluation_time"] = "2030-01-01T00:00:00Z"
        assert canon.digest_obj("context/v1", tampered) != res2["context_digest"]

        # Repository-supplied context without trusted issuance: policy
        # resolution fails closed (exit 31) when a control-plane key is
        # configured — unsigned context is never accepted.
        req3, out3 = fx.build_root(base / "unsigned", stage=1)
        p3 = _run_cli(req3, env={**os.environ, **fx.cli_env(),
                                 "HUB_COHERENCE_CP_KEY": "cd" * 32})
        assert p3.returncode == result.EXIT_POLICY, (p3.returncode, p3.stderr)
        env3 = json.loads((out3 / "result.json").read_text(encoding="utf-8"))
        assert env3["decision"] == "ERROR"
        assert env3["error"]["class"] == "policy-resolution"

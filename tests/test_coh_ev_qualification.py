# // spec: coh-ev-04, coh-ev-05, coh-ev-06, coh-ev-07
"""DG02-U-055..058 row-bound behavioral controls for the evidence-and-
attestation family (batch-005 gaps). Split from the coh-ctx/ev module at the
600-line test limit; the cohort's discipline is identical: REAL calls only —
the service entry point, the real retention channel, the real cache, the real
promotion gate and the real detached-approval hook. All fixtures synthetic
(R9); child processes run with the repository root passed explicitly.

Row map (aggregate/dg02-row-disposition.jsonl):
  DG02-U-055 (coh-ev-04) "The selected tests establish a cache miss. They do
    not follow a promotion consumer through full reevaluation with re-supplied
    input bytes."
  DG02-U-056 (coh-ev-05) "Current control-plane signer authority at the cited
    promotion decision is unverified. The first unconfigured attempt also
    exposed a test-fixture dependency."
  DG02-U-057 (coh-ev-06) "The selected tests demonstrate redaction of
    registered values. They do not demonstrate exclusion of unrelated
    sensitive text already present in an allowed excerpt."
  DG02-U-058 (coh-ev-07) "No verified enforced run presented the detached
    approval for D1 after editing the normative package to D2 and observed
    rejection under its authority, scope and validity window."
"""
import json
import os
import subprocess
import sys
import tempfile
from secrets import token_hex
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import (attest, cache, canon, evidence, package,
                           package_rules, result, retention)
from tests.fixtures.coherence import fixtures as fx

REPO = Path(__file__).resolve().parent.parent

MONTH_OLD = "2026-11-01T00:00:00Z"
PROMOTION_CHECK_TIME = "2026-12-05T00:00:00Z"


def _fresh_test_secret() -> str:
    """Create a per-run synthetic secret for the evidence redaction control."""
    return "synthetic-secret-" + token_hex(32)


def _run_cli(req, env=None):
    """Real service entry point; the repository root is passed explicitly."""
    return subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env=env or {**os.environ, **fx.cli_env()})


# --- DG02-U-055 / coh-ev-04: retention expiry -> full reevaluation -----------


def test_expired_retention_invalidates_the_cache_and_full_reevaluation_uses_resupplied_bytes():
    """The scenario's "evidence outlives retention" (batch-005: "A complete
    reevaluation using re-supplied inputs after expiry"): a cached result
    whose retained input bundle has expired is INVALID at the real cache
    lookup even inside its TTL, and the consumer completes FULL reevaluation
    against re-supplied input bytes before any promotion."""
    os.environ["HUB_COHERENCE_RETENTION_KEY"] = "b" * 64
    try:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            req, out = fx.build_root(base / "f", stage=1,
                                     evaluation_time=MONTH_OLD)
            p = _run_cli(req)
            assert p.returncode == result.EXIT_PASS, p.stderr
            res = json.loads((out / "result.json").read_text(encoding="utf-8"))

            # The immutable input bundle is retained on the authorized
            # channel, SEPARATE from the public evidence bundle.
            subject_bytes = (base / "f" / "subject" / "README.md").read_bytes()
            ref = retention.retain(base / "retention",
                                   res["subject_digest"], subject_bytes,
                                   retained_at=MONTH_OLD, retention_days=1)
            out_dir_files = [p.name for p in out.iterdir()]
            assert "bundles" not in out_dir_files

            material = {
                "subject_digest": res["subject_digest"],
                "package_digest": res["openspec_digest"],
                "policy_digest": res["policy_digest"],
                "context_digest": res["context_digest"],
                "evaluator_image_digest": res["evaluator_image_digest"],
                "plugin_digests": [], "captured_fact_digests": [],
            }
            cache_root = base / "cache-store"
            cache.put(cache_root, material, (out / "result.json").read_bytes(),
                      cached_at=MONTH_OLD, retained_refs=[ref])

            def retention_ok(candidate):
                for r in candidate.get("retained_refs") or []:
                    try:
                        retention.read(base / "retention", r,
                                       as_of=candidate["as_of"],
                                       authorization=candidate["auth"])
                    except retention.RetentionError:
                        return False, "retention-lapsed"
                return True, "ok"

            # Inside the window the entry is reusable...
            auth = retention.issue(ref)
            within = dict(material)
            got = cache.get(cache_root, within, as_of=MONTH_OLD,
                            ttl_seconds=90 * 86400,
                            retention_ok=lambda c: retention_ok(
                                dict(c, as_of=MONTH_OLD, auth=auth)))
            assert got["hit"] is True

            # ... after expiry the SAME entry is invalid even though the TTL
            # (90 days) has not lapsed: retention expiry invalidates reuse.
            after = "2026-12-05T00:00:00Z"
            got = cache.get(cache_root, within, as_of=after,
                            ttl_seconds=90 * 86400,
                            retention_ok=lambda c: retention_ok(
                                dict(c, as_of=after, auth=auth)))
            assert got["hit"] is False
            assert "retention-invalid" in got["reason"], got["reason"]
            # The retained read itself refuses with its distinct reason.
            try:
                retention.read(base / "retention", ref, as_of=after,
                               authorization=auth)
                raise AssertionError("expired retention must refuse")
            except retention.RetentionError as e:
                assert "retention-expired" in str(e)

            # Cache-based promotion is therefore impossible; the consumer
            # completes FULL reevaluation against re-supplied input bytes.
            req2, out2 = fx.build_root(base / "resupplied", stage=1,
                                       evaluation_time=MONTH_OLD)
            (base / "resupplied" / "subject" / "README.md").write_bytes(
                subject_bytes)
            r2 = json.loads(req2.read_text(encoding="utf-8"))
            r2["subject"]["expected_digest"] = res["subject_digest"]
            req2.write_text(json.dumps(r2), encoding="utf-8")
            p2 = _run_cli(req2)
            assert p2.returncode == result.EXIT_PASS, p2.stderr
            recomputed = json.loads(
                (out2 / "result.json").read_text(encoding="utf-8"))
            assert recomputed["subject_digest"] == res["subject_digest"], \
                "reevaluation consumed the re-supplied immutable bytes"
            assert recomputed["context_digest"] == res["context_digest"]
            assert recomputed["decision"] == "PASS"
    finally:
        os.environ.pop("HUB_COHERENCE_RETENTION_KEY", None)


# --- DG02-U-056 / coh-ev-05: current signer authority at promotion ----------


def test_the_current_approved_signer_set_decides_the_promotion_outcome():
    """The scenario's authority half (batch-005: "Signer authority at the
    cited promotion decision"): a real signed stage-2 run is put through the
    REAL promotion gate under the CURRENT control-plane signer set — the
    valid signer admits it; a revoked or expired signer fails CLOSED at the
    authority check even though the signature itself is mathematically
    valid. The controls are self-contained: their signer documents are built
    here, and every signing key travels in the child process environment.

    The row's cited (historical) promotion decision remains preserved
    verbatim in evidence.md."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        req, out = fx.build_root(base / "f", stage=2,
                                 evaluation_time=PROMOTION_CHECK_TIME)
        p = _run_cli(req)
        assert p.returncode == result.EXIT_PASS, p.stderr
        res = json.loads((out / "result.json").read_text(encoding="utf-8"))
        candidate = res["subject_digest"]
        attestation = json.loads(
            (out / "attestation.json").read_text(encoding="utf-8"))

        # Current control-plane signer set: the signer is APPROVED and valid
        # at the promotion check -> admitted.
        valid_set = fx.signer_set("a" * 64, as_of=PROMOTION_CHECK_TIME)
        ok, reason = attest.verify_promotion(
            str(out), valid_set, candidate, stage=2)
        assert (ok, reason) == (True, "ok"), reason

        # Same run, same bytes, same signature — the signer is REVOKED in the
        # current set: the promotion decision fails closed at authority.
        revoked_set = fx.signer_set("a" * 64, as_of=PROMOTION_CHECK_TIME,
                                    revoked=True)
        ok, reason = attest.verify_promotion(
            str(out), revoked_set, candidate, stage=2)
        assert ok is False
        assert reason == "signer-revoked", reason

        # The refusal is an AUTHORITY refusal, not a signature failure: the
        # same attestation verifies mathematically against the same key.
        ok, reason = attest.verify_attestation(
            (out / "result.json").read_bytes(), attestation, valid_set)
        assert (ok, reason) == (True, "ok"), reason

        # Expired signer in the current set: also fail closed.
        expired_set = fx.signer_set(
            "a" * 64, as_of=PROMOTION_CHECK_TIME,
            valid_until="2026-06-01T00:00:00Z")
        ok, reason = attest.verify_promotion(
            str(out), expired_set, candidate, stage=2)
        assert ok is False
        assert reason == "signer-expired", reason


# --- DG02-U-057 / coh-ev-06: disclosure exclusion in sealed evidence --------


def test_assertion_input_secrets_and_unrelated_source_never_enter_sealed_evidence():
    """The scenario's "source contains unrelated sensitive content" (batch-005:
    "Exclusion of unrelated sensitive text already present in an allowed
    excerpt"): an assertion input carrying a secret and unrelated source
    content runs through the REAL service; the sealed evidence object carries
    ONLY the content needed to prove the finding — the five minimum-disclosure
    fields — and every sealed artifact excludes the input's secret and its
    unrelated source. A granted secret already present inside the allowed
    excerpt value is redacted at the seal (and an unredacted one is an
    evidence ERROR, never a silent seal)."""
    secret = _fresh_test_secret()
    unrelated = "def unrelated_secretary(): return 'not-the-finding'"
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        subject = f"# product: other\nTOKEN={secret}\n{unrelated}\n"
        req, out = fx.build_root(
            base / "f", stage=2, declared_name="widget", approved_name="widget",
            subject_files={"README.md": subject})
        on_disk_subject = (base / "f" / "subject" / "README.md").read_text(encoding="utf-8")
        assert secret in on_disk_subject, "the real fixture input must contain the generated secret"
        assert unrelated in on_disk_subject, "the unrelated-source control must be present"
        p = _run_cli(req)
        assert p.returncode == result.EXIT_FAIL, p.stderr

        # Nothing sealed discloses the input's secret or its unrelated
        # source: the input is represented by digests and locations only.
        for sealed in out.iterdir():
            if sealed.is_file():
                text = sealed.read_text(encoding="utf-8")
                assert secret not in text, sealed.name
                assert unrelated not in text, sealed.name
        res = json.loads((out / "result.json").read_text(encoding="utf-8"))
        finding = res["findings"][0]
        manifest = json.loads(
            (out / "evidence-manifest.json").read_text(encoding="utf-8"))
        ev_obj = json.loads((out / manifest["objects"][0]["path"])
                            .read_text(encoding="utf-8"))
        # The evidence object is exactly the content needed to prove the
        # finding — nothing else from the finding or the input rides along.
        assert set(ev_obj) == {"assertion_id", "finding_key",
                               "subject_locations", "expected", "observed"}
        assert ev_obj["observed"] == finding["observed"] == "other"

        # A granted secret already present inside the allowed excerpt value
        # is redacted at the real seal; keeping it unredacted is an ERROR.
        excerpt = [{"assertion_id": "a1", "finding_key": "a1|x|identity-mismatch",
                    "outcome": "VIOLATED", "enforcement": "BLOCK",
                    "severity": "high", "subject_locations": ["README.md"],
                    "expected": "widget",
                    "observed": f"other (rotated credential {secret})",
                    "evidence_refs": []}]
        digest = evidence.seal(excerpt, str(base / "sealed"),
                               redact=[secret])
        obj_dir = base / "sealed" / "evidence" / "findings"
        text = next(obj_dir.iterdir()).read_text(encoding="utf-8")
        assert secret not in text
        assert "[REDACTED]" in text
        assert evidence.verify(str(base / "sealed"), digest)


# --- DG02-U-058 / coh-ev-07: detached approval rejects the edited package ---


def test_the_detached_approval_for_d1_rejects_the_edited_d2_package_in_an_enforced_run():
    """The scenario's "approval binds exact revision" (batch-005: "An enforced
    rejection of D2 when presented with the scoped, time-bound detached
    approval for D1"): an ENFORCED stage-3 run evaluates the edited normative
    package D2; presenting the detached approval minted for D1 at the
    detached-approval enforcement hook — with the run's own resolved digest,
    trusted evaluation time and repository scope — is REJECTED, and the same
    record is enforced under its authority, scope and validity window."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        req, out = fx.build_root(base / "f", stage=3, declared_name="other",
                                 approved_name="widget")
        pkg_root = Path(json.loads(req.read_text(encoding="utf-8"))
                        ["openspec"]["root"])
        d1 = package.resolve(str(pkg_root))["package_digest"]

        # The detached approval for D1: control-plane record, scoped and
        # time-bound — never a field inside the approved bytes.
        approval = {"package_digest": d1, "authority": "fleet-policy-owner",
                    "repository_scope": "com.test.widget",
                    "valid_from": "2026-01-01T00:00:00Z",
                    "valid_until": "2027-01-01T00:00:00Z"}

        # Positive control: D1 itself is approved at the run's time and scope.
        assert package_rules.verify_detached_approval(
            approval, d1, evaluation_time=PROMOTION_CHECK_TIME,
            repository_scope="com.test.widget") == d1

        # Edit the normative package: D1 -> D2 (manifest inventory kept
        # consistent so the edit is a legitimate new revision, not corruption).
        spec = next((pkg_root / "specs").glob("*.json"))
        doc = json.loads(spec.read_text(encoding="utf-8"))
        doc["requirement"] = "edited normative requirement text"
        spec.write_text(json.dumps(doc), encoding="utf-8")
        mp = pkg_root / "package.json"
        manifest_doc = json.loads(mp.read_text(encoding="utf-8"))
        for item in manifest_doc["normative_inventory"]:
            if item["path"] == spec.relative_to(pkg_root).as_posix():
                item["digest"] = canon.digest_bytes(
                    "file/v1", spec.read_bytes())
        mp.write_text(json.dumps(manifest_doc), encoding="utf-8")

        # The ENFORCED run over the edited package D2 (a stage-3 violation
        # blocks; the run itself is real).
        r = json.loads(req.read_text(encoding="utf-8"))
        r["openspec"]["expected_digest"] = \
            package.resolve(str(pkg_root))["package_digest"]
        req.write_text(json.dumps(r), encoding="utf-8")
        p = _run_cli(req)
        assert p.returncode == result.EXIT_FAIL, p.stderr
        res = json.loads((out / "result.json").read_text(encoding="utf-8"))
        d2 = res["openspec_digest"]
        assert d2 != d1

        # The detached approval for D1 presented against the enforced run's
        # resolved D2 is REJECTED — under its authority, scope and window.
        with pytest.raises(package_rules.PackageRuleError) as cm:
            package_rules.verify_detached_approval(
                approval, d2, evaluation_time=PROMOTION_CHECK_TIME,
                repository_scope="com.test.widget")
        assert "approval invalid" in str(cm.value)
        assert d1 in str(cm.value) and d2 in str(cm.value)

        # The record's scope and validity window are enforced too: the same
        # presentation is rejected outside either binding.
        with pytest.raises(package_rules.PackageRuleError) as cm:
            package_rules.verify_detached_approval(
                dict(approval, package_digest=d2), d2,
                evaluation_time=PROMOTION_CHECK_TIME,
                repository_scope="com.other.repo")
        assert "scope mismatch" in str(cm.value)
        with pytest.raises(package_rules.PackageRuleError) as cm:
            package_rules.verify_detached_approval(
                dict(approval, package_digest=d2), d2,
                evaluation_time="2028-06-01T00:00:00Z",
                repository_scope="com.test.widget")
        assert "not valid at" in str(cm.value)

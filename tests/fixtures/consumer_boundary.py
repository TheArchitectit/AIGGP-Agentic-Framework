"""The observe-only v2 world builder for the consumer-evidence boundary battery.

A REAL producer stack — real subject, sealed evidence manifest, real canonical
result, real detached attestation, real signed raw envelope (the same shape as
tests/test_oap_v2_conformance.py's S-E4 loopback fixture). The consumer
(`hub.coherence.oap_observer`) is independent of the producer: it consumes raw
bytes, provisioned trust, and receiver-owned state, and returns an observation.

Used by tests/test_consumer_evidence_boundary.py; the fixture is the harness,
not a test (the module name deliberately does not match the test-file grammar).
"""
import json
import os
from pathlib import Path
from unittest import mock

from hub.coherence import (attest_base, attest_detached, canon, evidence,
                           ed25519_vetted, manifest, oap_v2_producer, result,
                           strict_parse)
from hub.coherence.oap_observer import observe
from hub.coherence.replay_guard import InMemoryReplayBackend, ReplayGuard
from hub.coherence.trust_store import TrustStore

OAP_SEED = bytes([0x11]) * 32
OAP_NOW = "2026-10-05T12:01:00Z"
OAP_REVOCATION_VERSION = 7


class OapWorld:
    """The real observe-only v2 harness: real producers, real signature.

    Mirrors the S-E4 conformance fixture (tests/test_oap_v2_conformance.py):
    a real subject, a sealed evidence manifest, a real canonical result, a
    real detached attestation, and a real signed raw envelope — the consumer
    (`oap_observer.observe`) is independent of the producer.
    """

    def __init__(self, tmp: Path):
        root = Path(tmp)
        source = root / "subject"
        source.mkdir(parents=True)
        (source / "README.txt").write_bytes(b"boundary subject\n")
        subject = manifest.build(str(source))
        self.payload = canon.canon({"subject_digest": subject["subject_digest"]})
        self.manifest_digest = evidence.seal([], str(root / "evidence"))
        identities = {
            "subject_digest": subject["subject_digest"],
            "openspec_digest": "sha256:" + "b" * 64,
            "policy_digest": "sha256:" + "c" * 64,
            "context_digest": "sha256:" + "d" * 64,
            "evaluator_image_digest": "sha256:" + "e" * 64,
            "platform": "test",
        }
        result_doc = result.build([], [], identities, stage=0,
                                  semantics="fresh-promotion",
                                  evidence_manifest_digest=self.manifest_digest)
        self.result = result.to_canonical(result_doc)
        bound = {
            "subject_digest": identities["subject_digest"],
            "openspec_digest": identities["openspec_digest"],
            "policy_digest": identities["policy_digest"],
            "context_digest": identities["context_digest"],
            "evaluator_image_digest": identities["evaluator_image_digest"],
            "evidence_manifest_digest": self.manifest_digest,
        }
        with mock.patch.dict(os.environ, {
                attest_base.SIGNER_KEYS_ENV: json.dumps(
                    {"devgate-attestor": "aa" * 32}),
        }, clear=True):
            attestation_doc = attest_detached.attest(
                self.result, bound, "devgate-attestor", issued_at=OAP_NOW)
        self.attestation = canon.canon(attestation_doc)
        self.body = {
            "producer_id": "devgate-instance-1",
            "consumer_audience": "oap-observer",
            "tenant_or_project_id": "fixture-project",
            "subject_kind": "source-tree",
            "subject_digest": identities["subject_digest"],
            "request_id": "request-001",
            "evaluation_id": "evaluation-001",
            "nonce": "nonce-001",
            "idempotency_key": "idempotency-001",
            "issued_at": "2026-10-05T12:00:00Z",
            "expires_at": "2026-10-05T12:04:00Z",
            "policy_digest": identities["policy_digest"],
            "context_digest": identities["context_digest"],
            "evaluator_digest": identities["evaluator_image_digest"],
            "native_decision": result_doc["decision"],
            "native_exit_code": 0,
            "semantics": result_doc["semantics"],
            "native_status": "PASS",
            "native_reason": "all required assertions satisfied",
        }
        self.evidence_manifest = (root / "evidence" / "evidence-manifest.json").read_bytes()
        self.raw = oap_v2_producer.produce(
            self.body, payload=self.payload, result=self.result,
            evidence_manifest=self.evidence_manifest, attestation=self.attestation,
            seed=OAP_SEED)
        public = ed25519_vetted.public_key(OAP_SEED)
        trust_path = root / "trust.json"
        trust_path.write_text(json.dumps({
            "snapshot_time": "2026-10-05T12:00:00Z",
            "entries": [{
                "producer_id": "devgate-instance-1",
                "key_id": strict_parse.key_id_for(public),
                "public_key": public.hex(), "audience": "oap-observer",
                "direction": "devgate-to-oap",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_until": "2027-01-01T00:00:00Z", "revoked": False,
                "revocation_version": OAP_REVOCATION_VERSION,
            }],
        }), encoding="utf-8")
        self.trust = TrustStore.load(trust_path)
        self.expected = dict(self.body, direction="devgate-to-oap")
        self.guard = ReplayGuard(InMemoryReplayBackend())

    def raw_with(self, **overrides):
        body = dict(self.body)
        body.update(overrides)
        return oap_v2_producer.produce(
            body, payload=self.payload, result=self.result,
            evidence_manifest=self.evidence_manifest, attestation=self.attestation,
            seed=OAP_SEED)

    def observe(self, **kwargs):
        return observe(
            kwargs.pop("raw", self.raw), self.trust,
            kwargs.pop("expected", self.expected),
            reference_time=OAP_NOW,
            payload=kwargs.pop("payload", self.payload),
            result=kwargs.pop("result", self.result),
            evidence_manifest=kwargs.pop("evidence_manifest", self.evidence_manifest),
            attestation=kwargs.pop("attestation", self.attestation),
            replay_guard=kwargs.pop("replay_guard", self.guard),
            operation="observe-coherence", now=1_000_000.0,
            revocation_version=OAP_REVOCATION_VERSION)



__all__ = ["OapWorld", "OAP_SEED", "OAP_NOW", "OAP_REVOCATION_VERSION"]

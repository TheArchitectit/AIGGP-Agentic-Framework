#!/usr/bin/env python3
"""tests/test_runner_image_provenance.py — GitLab runner image provenance
(glf-image-prov-01/02). Behavioral: real keys, real signatures, real
verification outcomes."""
import binascii
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.runner_image_provenance import (  # noqa: E402
    REASON_DIGEST,
    REASON_MISSING,
    REASON_SIGNER,
    REASON_TRUST,
    ApprovedTrust,
    ProvenanceRecord,
    canonical_payload,
    offline_preflight,
    sign_payload,
    verify_provenance,
)
from cryptography.hazmat.primitives.asymmetric.ed25519 import (  # noqa: E402
    Ed25519PrivateKey,
)
from cryptography.hazmat.primitives.serialization import (  # noqa: E402
    Encoding, PrivateFormat, PublicFormat,
)

DIGEST = "sha256:" + "ab" * 32
SOURCE_REV = "a1b2c3d4e5f6"
WORKFLOW = "build-runner-image"


def keypair():
    priv = Ed25519PrivateKey.generate()
    priv_hex = binascii.hexlify(priv.private_bytes_raw()).decode()
    pub_hex = binascii.hexlify(
        priv.public_key().public_bytes(encoding=Encoding.Raw,
                                       format=PublicFormat.Raw)).decode()
    return priv_hex, pub_hex


def record(priv_hex: str, digest: str = DIGEST, signer: str = "gitlab-build",
           workflow: str = WORKFLOW) -> ProvenanceRecord:
    rec = ProvenanceRecord(
        subject_digest=digest,
        source_revision=SOURCE_REV,
        build_workflow=workflow,
        signer=signer,
        signature="",
    )
    return ProvenanceRecord(**{**rec.__dict__,
                               "signature": sign_payload(rec, priv_hex)})


class VerificationTests(unittest.TestCase):
    """glf-image-prov-01: the cryptographic binding."""

    def setUp(self):
        self.priv, self.pub = keypair()
        self.trust = ApprovedTrust(
            signer_keys={"gitlab-build": self.pub},
            approved_build_workflows=frozenset({WORKFLOW}),
        )

    def test_verified_without_a_pull_claim(self):
        rec = record(self.priv)
        result = verify_provenance(DIGEST, rec, self.trust)
        self.assertEqual(result["status"], "verified")
        self.assertIsNone(result["reason"])

    def test_unapproved_signer_is_identified(self):
        rec = record(self.priv, signer="rogue-build")
        result = verify_provenance(DIGEST, rec, self.trust)
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["reason"], REASON_SIGNER)

    def test_bad_signature_is_a_trust_failure(self):
        rec = record(self.priv)
        tampered = ProvenanceRecord(**{**rec.__dict__,
                                       "signature": "cd" * 64})
        result = verify_provenance(DIGEST, tampered, self.trust)
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["reason"], REASON_TRUST)

    def test_digest_mismatch_without_a_malicious_claim(self):
        rec = record(self.priv, digest="sha256:" + "ef" * 32)
        result = verify_provenance(DIGEST, rec, self.trust)
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["reason"], REASON_DIGEST)

    def test_missing_provenance(self):
        result = verify_provenance(DIGEST, None, self.trust)
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["reason"], REASON_MISSING)

    def test_unapproved_workflow_is_an_identity_failure(self):
        rec = record(self.priv, workflow="other-workflow")
        result = verify_provenance(DIGEST, rec, self.trust)
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["reason"], "identity-policy-mismatch")


class PreflightTests(unittest.TestCase):
    """glf-image-prov-02: the offline preflight."""

    def test_preflight_reports_per_reference_without_reachability(self):
        priv, pub = keypair()
        trust = ApprovedTrust(signer_keys={"gitlab-build": pub},
                              approved_build_workflows=frozenset({WORKFLOW}))
        good = record(priv)
        refs = {
            "registry.local/runner:good": (good.subject_digest, good),
            "registry.local/runner:mismatch": (good.subject_digest,
                                               record(priv, digest="sha256:" + "11" * 32)),
            "registry.local/runner:naked": (DIGEST, None),
        }
        out = offline_preflight(refs, trust)
        self.assertEqual(out["registry.local/runner:good"]["status"],
                         "verified")
        self.assertEqual(out["registry.local/runner:mismatch"]["reason"],
                         REASON_DIGEST)
        self.assertEqual(out["registry.local/runner:naked"]["reason"],
                         REASON_MISSING)
        # The preflight never claims a fetch or reachability — and a digest
        # syntax alone never passes (the naked reference has valid syntax
        # and is unverified).
        for result in out.values():
            self.assertIn("no registry pull or reachability claim",
                          result["claim"])

    def test_canonical_payload_is_transport_free(self):
        rec = record("aa" * 32)
        payload = canonical_payload(rec)
        obj = json.loads(payload)
        self.assertEqual(sorted(obj), ["build_workflow", "signer",
                                       "source_revision", "subject_digest"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

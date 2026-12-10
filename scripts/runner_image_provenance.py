#!/usr/bin/env python3
# spec: glf-image-prov-01, glf-image-prov-02
"""runner_image_provenance.py — GitLab runner image provenance (dg10).

Traceable provenance for runner container images used by GitLab CI mirrors:

- **glf-image-prov-01** — an image is VERIFIED only when signed provenance
  binds its immutable digest to the reviewed source revision and authorized
  build workflow identity, and the signature verifies against the approved
  trust key and identity policy. Verification makes no claim about a registry
  pull or live availability.
- **glf-image-prov-02** — the offline preflight rejects a missing provenance
  record or a digest mismatch and reports unverifiable local provenance as
  UNVERIFIED; it never claims the image was fetched or is reachable, and a
  digest SYNTAX alone never passes.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

# spec: glf-image-prov-01, glf-image-prov-02

STATUS_VERIFIED = "verified"
STATUS_UNVERIFIED = "unverified"

# The failure identities (never a "malicious" or "absent" claim):
REASON_MISSING = "missing-provenance"
REASON_DIGEST = "digest-binding-mismatch"
REASON_IDENTITY = "identity-policy-mismatch"
REASON_SIGNER = "signer-not-approved"
REASON_TRUST = "trust-key-failure"


@dataclass(frozen=True)
class ProvenanceRecord:
    """The signed provenance record for one image reference."""
    subject_digest: str          # the immutable digest the record binds
    source_revision: str         # the reviewed source revision
    build_workflow: str          # the authorized build workflow identity
    signer: str                  # the signing identity
    signature: str               # hex ed25519 over the canonical payload


@dataclass(frozen=True)
class ApprovedTrust:
    """The approved trust material: signer -> public key (hex), and the
    identity policy's approved build workflows."""
    signer_keys: dict[str, str]
    approved_build_workflows: frozenset[str]


def canonical_payload(record: ProvenanceRecord) -> bytes:
    """The canonical bytes the signature commits to: the bound fields,
    sorted-key JSON, no transport metadata."""
    obj = {
        "subject_digest": record.subject_digest,
        "source_revision": record.source_revision,
        "build_workflow": record.build_workflow,
        "signer": record.signer,
    }
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def sign_payload(record: ProvenanceRecord, private_key_hex: str) -> str:
    """Sign a record (the build side — for the fixtures and the issuer)."""
    import binascii

    from cryptography.exceptions import InvalidSignature  # noqa: F401
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )
    priv = Ed25519PrivateKey.from_private_bytes(
        binascii.unhexlify(private_key_hex))
    return binascii.hexlify(priv.sign(canonical_payload(record))).decode()


def verify_provenance(image_digest: str,
                      record: ProvenanceRecord | None,
                      trust: ApprovedTrust) -> dict:
    """The glf-image-prov-01/02 verification. Returns the status and — when
    unverified — the identified failure. No claim about a registry pull or
    live availability is ever made."""
    if record is None:
        return {"status": STATUS_UNVERIFIED, "reason": REASON_MISSING}
    # The digest binding: the record binds the image's immutable digest.
    if record.subject_digest != image_digest:
        return {"status": STATUS_UNVERIFIED, "reason": REASON_DIGEST}
    # The identity policy: the build workflow is approved.
    if record.build_workflow not in trust.approved_build_workflows:
        return {"status": STATUS_UNVERIFIED, "reason": REASON_IDENTITY}
    # The signer is approved...
    pub = trust.signer_keys.get(record.signer)
    if pub is None:
        return {"status": STATUS_UNVERIFIED, "reason": REASON_SIGNER}
    # ...and the signature verifies against the approved trust key.
    import binascii
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PublicKey,
    )
    try:
        key = Ed25519PublicKey.from_public_bytes(binascii.unhexlify(pub))
        key.verify(binascii.unhexlify(record.signature),
                   canonical_payload(record))
    except (InvalidSignature, ValueError, binascii.Error):
        return {"status": STATUS_UNVERIFIED, "reason": REASON_TRUST}
    return {"status": STATUS_VERIFIED, "reason": None}


def offline_preflight(references: dict[str, tuple[str, ProvenanceRecord | None]],
                      trust: ApprovedTrust) -> dict[str, dict]:
    """The offline preflight (glf-image-prov-02): every reference is
    verified or reported UNVERIFIED with its identified failure. The
    preflight never fetches and never claims reachability — a digest syntax
    alone never passes."""
    out: dict[str, dict] = {}
    for ref, (digest, record) in references.items():
        result = verify_provenance(digest, record, trust)
        out[ref] = {**result, "digest": digest,
                    "claim": "no registry pull or reachability claim"}
    return out

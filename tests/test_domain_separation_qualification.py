# // spec: coh-id-05
"""DG02-U-022 row-bound behavioral control for coh-id-05 (domain-separated
digests).

The sealed disposition recorded "the referenced compute_golden.py fixture
script was not run as a row-specific behavioral test; aggregate
canonicalization suite is only contextual" — the generator is a fixture, not
a row-bound behavioral receipt. This control exercises the REAL canon seam and
the REAL read-time verification seam over the requirement's clauses and its
scenario ("role confusion attempt"):

- every distinct artifact kind named by the requirement (subject manifest,
  package, policy bundle, evaluation context, evidence manifest, canonical
  decision) uses its own domain-separated, versioned digest input: identical
  crafted bytes in different roles produce distinct identities (all pairs);
- no cross-role substitution verifies: a recorded identity from one role is
  rejected by the real verification seam when recomputed in another role,
  while the same role verifies;
- the role vocabulary is versioned and closed: unversioned, differently
  versioned and unknown role tags are refused.

All fixtures synthetic (R9). No mocks: every call is the shipped code path.
"""
import hashlib
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import canon, manifest

# Bytes crafted so a policy file equals a subject file (the scenario's
# attacker): the SAME content in every role.
CRAFTED = b'{"crafted":"one payload in every role"}\n'

NAMED_KINDS = {
    "subject manifest": "subject-manifest/v1",
    "package": "package/v1",
    "policy bundle": "policy/v1",
    "evaluation context": "context/v1",
    "evidence manifest": "evidence-manifest/v1",
    "canonical decision": "decision/v1",
}


class TestRoleSeparatedIdentities(unittest.TestCase):

    def test_identical_bytes_get_distinct_identities_in_every_role(self):
        identities = {role: canon.digest(role, CRAFTED)
                      for role in canon.ROLE_TAGS}
        roles = sorted(identities)
        for i, a in enumerate(roles):
            for b in roles[i + 1:]:
                self.assertNotEqual(
                    identities[a], identities[b],
                    f"identical bytes collided across roles {a} and {b}")
        # Every kind the requirement names is a declared role.
        for kind, role in NAMED_KINDS.items():
            self.assertIn(role, canon.ROLE_TAGS, kind)
            self.assertEqual(identities[role], canon.digest(role, CRAFTED))

    def test_a_cross_role_substitution_does_not_verify(self):
        # The role confusion attempt at a REAL verification seam: the subject
        # file's bytes are the crafted payload, and a policy-role identity of
        # those same bytes must never stand in for the file-role identity the
        # read-time check recomputes (and vice versa).
        with tempfile.TemporaryDirectory() as td:
            fp = Path(td) / "crafted.json"
            fp.write_bytes(CRAFTED)
            manifest.verify_read(fp, manifest._digest_file(fp))  # same role
            inner = hashlib.sha256(CRAFTED).digest()
            for forged in (
                    canon.digest("policy/v1", inner),
                    canon.digest("subject-manifest/v1", inner),
                    canon.digest("decision/v1", inner),
                    canon.digest("policy/v1", CRAFTED)):
                with self.assertRaises(manifest.SubjectError):
                    manifest.verify_read(fp, forged)

    def test_the_subject_identity_cannot_be_forged_from_another_role(self):
        # End to end over a real built subject manifest: the recorded subject
        # identity is reproducible ONLY under its own role, and the strongest
        # forgery — the identical payload digested under another role — never
        # verifies as the subject identity.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            subj.mkdir()
            (subj / "crafted.json").write_bytes(CRAFTED)
            built = manifest.build(str(subj))
            payload = {k: v for k, v in built.items() if k != "subject_digest"}
            same_role = canon.digest_obj("subject-manifest/v1", payload)
            self.assertEqual(built["subject_digest"], same_role)
            entry_digest = built["entries"][0]["digest"]
            self.assertNotEqual(entry_digest, built["subject_digest"],
                                "entry identity and subject identity are "
                                "different roles")
            for role in ("policy/v1", "package/v1", "context/v1",
                         "evidence-manifest/v1", "decision/v1", "file/v1"):
                self.assertNotEqual(canon.digest_obj(role, payload),
                                    built["subject_digest"],
                                    f"the {role} identity of the identical "
                                    "payload must not verify as the subject "
                                    "identity")

    def test_the_role_vocabulary_is_versioned_and_closed(self):
        for role in canon.ROLE_TAGS:
            self.assertRegex(role, re.compile(r"^.+/v[0-9]+$"),
                             f"digest role {role} is not versioned")
        for bad in ("file", "file/v2", "evil/v1", "policy/v", ""):
            with self.assertRaises(canon.CanonError):
                canon.digest(bad, CRAFTED)
        # digest_obj carries the same separation over canonical objects.
        obj = {"x": 1}
        self.assertNotEqual(canon.digest_obj("policy/v1", obj),
                            canon.digest_obj("context/v1", obj))


if __name__ == "__main__":
    unittest.main()

# // spec: coh-id-03
"""DG02-U-020 row-bound behavioral control for coh-id-03 (package normative
digest).

The sealed disposition recorded "no requirement-specific behavioral test
reference discovered under tests/". This control drives the REAL package
resolver and the REAL detached-approval hook over the requirement's clauses:

- the conformance package digest covers exactly the normalized manifest and
  the normative file closure: ONE byte of normative content changes the
  identity (scenario: "normative edit changes identity");
- prior approvals no longer bind once the identity moves — the detached
  control-plane approval is checked against the EXACT resolved digest;
- informative content is digestible SEPARATELY as the archive digest and
  never moves the normative identity (negative control).

All fixtures synthetic (R9). No mocks: every call is the shipped code path.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import canon, package, package_rules
from tests.fixtures.coherence import fixtures as fx


def _package_root(td: Path) -> Path:
    req, _ = fx.build_root(td)
    return Path(json.loads(req.read_text(encoding="utf-8"))["openspec"]["root"])


def _approval(bound_digest: str) -> dict:
    return {
        "package_digest": bound_digest, "authority": "fleet-policy-owner",
        "repository_scope": "com.test.widget",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": "2027-01-01T00:00:00Z",
    }


def _normative_edit(root: Path) -> str:
    """Change exactly one byte of one normative file and honestly update the
    inventory digest (the manifest records content identity; the edit is the
    thing under test, not a stale-digest rejection)."""
    mp = root / "package.json"
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    entry = manifest["normative_inventory"][0]
    fp = root / entry["path"]
    content = fp.read_bytes()
    fp.write_bytes(content + b" ")  # one byte of normative content
    entry["digest"] = canon.digest_bytes("file/v1", fp.read_bytes())
    mp.write_text(json.dumps(manifest), encoding="utf-8")
    return entry["path"]


class TestPackageNormativeDigest(unittest.TestCase):

    def test_a_single_byte_normative_edit_changes_the_package_digest(self):
        with tempfile.TemporaryDirectory() as td:
            root = _package_root(Path(td))
            before = package.resolve(str(root))
            _normative_edit(root)
            after = package.resolve(str(root))
        self.assertNotEqual(before["package_digest"], after["package_digest"],
                            "one byte of normative content must move the "
                            "conformance package digest")
        self.assertEqual(before["package_id"], after["package_id"])

    def test_a_prior_approval_no_longer_binds_after_the_normative_edit(self):
        with tempfile.TemporaryDirectory() as td:
            root = _package_root(Path(td))
            before = package.resolve(str(root))
            # The approval binds the exact pre-edit digest and verifies.
            bound = package_rules.verify_detached_approval(
                _approval(before["package_digest"]), before["package_digest"],
                evaluation_time=fx.FIXED_TIME)
            self.assertEqual(bound, before["package_digest"])
            _normative_edit(root)
            after = package.resolve(str(root))
            with self.assertRaises(package_rules.PackageRuleError) as ctx:
                package_rules.verify_detached_approval(
                    _approval(before["package_digest"]), after["package_digest"],
                    evaluation_time=fx.FIXED_TIME)
        msg = str(ctx.exception)
        self.assertIn(before["package_digest"], msg,
                      "the stale bound digest is named")
        self.assertIn(after["package_digest"], msg,
                      "the resolved digest is named")
        # Negative control: an approval bound to the NEW digest verifies.
        with tempfile.TemporaryDirectory() as td2:
            root2 = _package_root(Path(td2))
            d = package.resolve(str(root2))["package_digest"]
            self.assertEqual(
                package_rules.verify_detached_approval(
                    _approval(d), d, evaluation_time=fx.FIXED_TIME),
                d)

    def test_informative_content_digests_separately_without_moving_the_identity(self):
        with tempfile.TemporaryDirectory() as td:
            root = _package_root(Path(td))
            before = package.resolve(str(root))
            (root / "COMMENTARY.md").write_text(
                "informative note, synthetic (R9)\n", encoding="utf-8")
            after = package.resolve(str(root))
        self.assertEqual(before["package_digest"], after["package_digest"],
                         "informative content must never move the normative "
                         "identity")
        self.assertNotEqual(before["archive_digest"], after["archive_digest"],
                            "informative content is digestible separately as "
                            "the archive digest")


if __name__ == "__main__":
    unittest.main()

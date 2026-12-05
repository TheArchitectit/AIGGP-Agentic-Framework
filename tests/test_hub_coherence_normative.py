# // spec: coh-pkg-03
"""Normative-boundary tests (coh-pkg-03, round-8 spec audit): the package
digests only the normative closure — informative commentary (outside the
inventory or as an informative inventory entry) never moves it, and
reclassifying an inventory entry (a kind flip) is itself a digest change.
All fixtures synthetic (R9)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import canon, package
from tests.fixtures.coherence import fixtures as fx


class TestNormativeBoundary(unittest.TestCase):
    def _package_root(self, td):
        req, _ = fx.build_root(Path(td))
        r = json.loads(req.read_text(encoding="utf-8"))
        return r["openspec"]["root"]

    def test_informative_only_change_leaves_normative_digest_stable(self):
        # Spec scenario: only informative text changes -> the normative
        # package digest remains stable.
        with tempfile.TemporaryDirectory() as td:
            root = self._package_root(td)
            before = package.resolve(root)["package_digest"]
            # Commentary outside the authenticated normative inventory.
            (Path(root) / "COMMENTARY.md").write_text(
                "informative note, synthetic (R9)\n", encoding="utf-8")
            (Path(root) / "specs" / "NOTES.md").write_text(
                "design commentary beside the normative closure\n", encoding="utf-8")
            after = package.resolve(root)["package_digest"]
            self.assertEqual(before, after)

    def test_reclassification_changes_package_digest(self):
        # Re-CLASSIFYING an inventory entry is a manifest change that moves the
        # package digest (the authenticated inventory, not the caller,
        # classifies). A requirement-bearing file cannot take this path at all
        # — that is the classifier's rejection (coh-pkg-05, covered below) —
        # so the digest-move claim is measured on a non-requirement-bearing
        # normative entry.
        with tempfile.TemporaryDirectory() as td:
            root = self._package_root(td)
            mp = Path(root) / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            entry = {"path": "specs/POLICY.md", "kind": "normative",
                     "digest": canon.digest_bytes("file/v1", b"prose policy note\n")}
            (Path(root) / "specs" / "POLICY.md").write_bytes(b"prose policy note\n")
            manifest["normative_inventory"].append(entry)
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            before = package.resolve(root)["package_digest"]
            entry["kind"] = "informative"
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            after = package.resolve(root)["package_digest"]
            self.assertNotEqual(before, after)

    def test_requirement_bearing_file_declared_informative_is_rejected(self):
        # coh-pkg-05's scenario: a file containing normative requirements
        # declared informative is a structural violation with the offending
        # file named — not a quiet digest move.
        with tempfile.TemporaryDirectory() as td:
            root = self._package_root(td)
            mp = Path(root) / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            manifest["normative_inventory"][0]["kind"] = "informative"
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(root)
            self.assertIn("informative", str(ctx.exception))
            self.assertIn(manifest["normative_inventory"][0]["path"],
                          str(ctx.exception))

    def test_informative_entry_content_change_leaves_digest_stable(self):
        # An informative inventory entry is load-verified but excluded from
        # the canonical identity: rewriting its content (with the recorded
        # digest honestly updated) is an informative-only change, so the
        # normative package digest must not move. The entry is
        # non-requirement-bearing prose (a requirement-bearing file may not be
        # declared informative at all — that rejection has its own control).
        with tempfile.TemporaryDirectory() as td:
            root = self._package_root(td)
            mp = Path(root) / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            entry = {"path": "specs/NOTES-entry.md", "kind": "informative",
                     "digest": canon.digest_bytes(
                         "file/v1", b"design commentary, synthetic (R9)\n")}
            (Path(root) / "specs" / "NOTES-entry.md").write_bytes(
                b"design commentary, synthetic (R9)\n")
            manifest["normative_inventory"].append(entry)
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            before = package.resolve(root)["package_digest"]
            content = b"informative rewrite, synthetic (R9)"
            (Path(root) / entry["path"]).write_bytes(content)
            entry["digest"] = canon.digest_bytes("file/v1", content)
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            after = package.resolve(root)["package_digest"]
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()

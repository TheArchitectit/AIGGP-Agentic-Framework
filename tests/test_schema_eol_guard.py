"""Checkout-normalization guard for pinned canonical schemas (NEXT-328).

The frozen schema SHA-256 pins are taken over LF bytes. A CRLF checkout would
silently change the digest. Two assertions: .gitattributes resolves eol=lf for
every tracked canonical schema, and no committed blob contains a CR byte.
"""
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def git(*args):
    return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True,
                          check=True).stdout


def schemas():
    out = git("ls-files", "-z", "hub/coherence/schemas/*.schema.json")
    return [p for p in out.decode().split("\0") if p]


class TestSchemaEolGuard(unittest.TestCase):
    def test_schemas_are_found(self):
        self.assertGreater(len(schemas()), 0, "vacuous: no schemas tracked")

    def test_gitattributes_pins_lf(self):
        for path in schemas():
            with self.subTest(path=path):
                out = git("check-attr", "eol", "--", path).decode().strip()
                self.assertTrue(out.endswith(": eol: lf"), out)

    def test_committed_bytes_have_no_cr(self):
        for path in schemas():
            with self.subTest(path=path):
                blob = git("show", f"HEAD:{path}")
                self.assertNotIn(b"\r", blob)


if __name__ == "__main__":
    unittest.main()

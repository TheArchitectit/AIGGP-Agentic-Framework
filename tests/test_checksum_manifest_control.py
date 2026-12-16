# // spec: fw-ci-05
"""The checksum manifest's behavioral controls (fw-ci-05).

CHECKSUMS.sha256 lists the current SHA-256 digest for each supported
tracked script under scripts/ and hub/ — no untracked or removed entries.
The real generator/verifier (scripts/gen-checksums.py) runs against a
synthetic git repo in tmp: a delivered change that adds or modifies a
supported script, the corruption-review scanners' coverage, the stale and
incomplete manifest, and the verifier reporting the underlying mismatch.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GEN = REPO / "scripts" / "gen-checksums.py"

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "cs-fixture", "GIT_AUTHOR_EMAIL": "cs@example.invalid",
    "GIT_COMMITTER_NAME": "cs-fixture", "GIT_COMMITTER_EMAIL": "cs@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
}


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(cwd), *args], env=GIT_ENV,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout


def gen(repo: Path, mode: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GEN), mode, "--repo", str(repo)],
                          capture_output=True, text=True, timeout=120,
                          cwd=str(repo))


class ChecksumManifest(unittest.TestCase):
    def setUp(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="fwci05-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        self.repo = d
        (d / "scripts").mkdir()
        (d / "hub").mkdir()
        (d / "scripts" / "alpha.py").write_text("A = 1\n", encoding="utf-8")
        (d / "hub" / "beta.py").write_text("B = 2\n", encoding="utf-8")
        # The corruption-review scanners: the change family fw-ci-05 names.
        (d / "scripts" / "check_corruption.py").write_text("C = 3\n",
                                                           encoding="utf-8")
        (d / "scripts" / "corruption_review.py").write_text("D = 4\n",
                                                            encoding="utf-8")
        git(d, "init", "-q", "-b", "main")
        git(d, "add", "-A")
        git(d, "commit", "-q", "-m", "base")

    def test_a_tracked_script_added_or_changed_is_covered(self) -> None:
        """Scenario: a tracked script is added or changed; the corruption
        review scanner changes are covered.

        The manifest is regenerated for the FINAL tracked tree: every
        supported script — including both corruption-review scanners —
        carries its current digest, and the verifier accepts every entry.
        An untracked script on disk is NOT in the manifest (tracked, not
        present).
        """
        (self.repo / "scripts" / "gamma.py").write_text("G = 5\n",
                                                        encoding="utf-8")
        (self.repo / "scripts" / "loose.py").write_text("untracked\n",
                                                        encoding="utf-8")
        git(self.repo, "add", "scripts/gamma.py")
        git(self.repo, "commit", "-q", "-m", "the delivered change")
        r = gen(self.repo, "generate")
        self.assertEqual(r.returncode == 0, True, r.stdout + r.stderr)
        manifest = (self.repo / "CHECKSUMS.sha256").read_text(encoding="utf-8")
        for name in ("scripts/alpha.py", "hub/beta.py", "scripts/gamma.py",
                     "scripts/check_corruption.py",
                     "scripts/corruption_review.py"):
            self.assertIn(name, manifest, name)
        self.assertNotIn("scripts/loose.py", manifest,
                         "an untracked script is not a supported entry")
        v = gen(self.repo, "verify")
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)

    def test_the_manifest_is_stale_or_incomplete(self) -> None:
        """Scenario: the manifest is stale or incomplete.

        A changed script (stale digest), a tracked script missing from the
        manifest (incomplete), and a removed script's leftover entry (extra)
        — each fails the verifier, and the failure names the script: the CI
        verifier reports the underlying manifest mismatch, never a bare red.
        """
        r = gen(self.repo, "generate")
        self.assertEqual(r.returncode == 0, True, r.stdout + r.stderr)
        self.assertEqual(gen(self.repo, "verify").returncode, 0)

        # Stale: the script's bytes changed under the manifest.
        (self.repo / "scripts" / "alpha.py").write_text("A = 11\n",
                                                        encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "the change landed")
        v = gen(self.repo, "verify")
        self.assertEqual(v.returncode, 1, v.stdout + v.stderr)
        self.assertIn("alpha.py", v.stdout + v.stderr)

        # Incomplete: a tracked script the manifest never listed.
        (self.repo / "scripts" / "alpha.py").write_text("A = 1\n",
                                                        encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "revert")
        (self.repo / "scripts" / "delta.py").write_text("E = 6\n",
                                                        encoding="utf-8")
        git(self.repo, "add", "scripts/delta.py")
        git(self.repo, "commit", "-q", "-m", "a script with no entry")
        v = gen(self.repo, "verify")
        self.assertEqual(v.returncode, 1, v.stdout + v.stderr)
        self.assertIn("delta.py", v.stdout + v.stderr)

        # Extra: the manifest lists a script the tree no longer tracks.
        r = gen(self.repo, "generate")  # a fresh manifest over the tracked tree
        self.assertEqual(r.returncode == 0, True, r.stdout + r.stderr)
        git(self.repo, "rm", "-q", "hub/beta.py")
        git(self.repo, "commit", "-q", "-m", "the script left the tree")
        v = gen(self.repo, "verify")
        self.assertEqual(v.returncode, 1, v.stdout + v.stderr)
        self.assertIn("beta.py", v.stdout + v.stderr)


class ChecksumManifestBinding(unittest.TestCase):
    """The committed manifest describes THIS checkout (FAIL-a02abcc8 recurrence).

    The synthetic-repo controls above exercise the tool against tmp trees, so
    they stayed green while the committed manifest rotted: nothing bound the
    inventory to the tree under test. This one does. A post-regeneration edit
    that forgets to regenerate fails a test, not only the CI step.
    """

    def test_committed_manifest_matches_this_checkout(self) -> None:
        v = gen(REPO, "verify")
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)


if __name__ == "__main__":
    unittest.main()
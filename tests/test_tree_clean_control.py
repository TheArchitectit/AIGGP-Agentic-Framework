# // spec: tc-01, tc-02
"""The tree-clean gate's controls (tc-01, tc-02) — split from
test_open_item_gates.py when the suite crossed the hard file-size limit:
the gate is its own script (tree_clean_check.py) with its own fixture
class, and the thousands-of-dirty-files control (tc-01) lives here with
them — the gate names the three real entries and reports the generated
count separately.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
PYTHON = sys.executable

EXIT_OK, EXIT_VIOLATION, EXIT_USAGE, EXIT_EMPTY = 0, 1, 2, 3

# A deterministic git identity: the fixtures must run on a machine that has no
# global git config at all (CI runners do), so every invocation carries its own
# and ignores both global config files.
GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "open-item-fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "open-item-fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
}


def run(script: str, *args: object) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PYTHON, str(SCRIPTS / script), *(str(a) for a in args)],
        capture_output=True, text=True, timeout=180, env=GIT_ENV,
    )


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(cwd), env=GIT_ENV,
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed in {cwd}: {r.stderr}")
    return r.stdout


def make_repo(root: Path, name: str, remote: Path | None = None) -> Path:
    d = root / name
    d.mkdir(parents=True)
    git(d, "init", "-q", "-b", "main")
    if remote is not None:
        git(d, "remote", "add", "origin", str(remote))
    (d / "tracked.txt").write_text("one\n", encoding="utf-8")
    git(d, "add", "tracked.txt")
    git(d, "commit", "-q", "-m", "initial")
    return d




class TreeClean(unittest.TestCase):
    """tree_clean_check.py — unclassified dirt is a failure, generated churn is not."""

    def setUp(self) -> None:
        import tempfile
        d = tempfile.mkdtemp(prefix="tc-fixture-")
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        self.root = Path(d)
        self.repo = make_repo(self.root, "repo")

    def _run(self) -> subprocess.CompletedProcess:
        return run("tree_clean_check.py", "--root", self.root, "--max-depth", "1")

    def test_clean_tree_passes(self) -> None:
        r = self._run()
        self.assertEqual(r.returncode, EXIT_OK, r.stdout + r.stderr)

    def test_untracked_source_file_fails_and_is_named(self) -> None:
        (self.repo / "stray.py").write_text("print('x')\n", encoding="utf-8")
        r = self._run()
        self.assertEqual(r.returncode, EXIT_VIOLATION, r.stdout + r.stderr)
        self.assertIn("stray.py", r.stdout)

    def test_generated_churn_is_classified_not_failed(self) -> None:
        # The human report names generated churn only for offending repos, so
        # this asserts the classification itself via --json: the entry must be
        # counted as generated (not merely tolerated as zero dirt).
        (self.repo / "bytecode.pyc").write_text("binary-ish\n", encoding="utf-8")
        r = run("tree_clean_check.py", "--root", self.root, "--max-depth", "1", "--json")
        self.assertEqual(r.returncode, EXIT_OK, r.stdout + r.stderr)
        result = json.loads(r.stdout)["results"][0]
        self.assertEqual(result["generated"], 1)
        self.assertEqual(result["real_count"], 0)

    def test_repository_free_root_is_not_green(self) -> None:
        empty = self.root / "empty"
        empty.mkdir()
        r = run("tree_clean_check.py", "--root", empty, "--max-depth", "1")
        self.assertEqual(r.returncode, EXIT_EMPTY, r.stdout + r.stderr)

    def test_thousands_of_dirty_files_name_the_three_real_entries(self) -> None:
        """tc-01 scenario: thousands of dirty files.

        A repository reports thousands of entries of which all but three
        match generated patterns: the gate names the three real entries and
        reports the generated count separately rather than failing on the
        total — the classification happens before the judgment, at scale.
        """
        import os
        for i in range(3):
            (self.repo / f"work-{i}.txt").write_text("v1\n", encoding="utf-8")
        # the module's git() carries GIT_ENV (fixture identity +
        # GIT_CONFIG_GLOBAL/SYSTEM=/dev/null): a bare subprocess.run inherits
        # the runner's git config, and a runner whose config differs (no
        # identity, signing on, ownership rules) failed this control with
        # exit 128 on every CI push (measured 2026-12-12 at b8e0b20 and at
        # 1a96d9e).
        git(self.repo, "add", "work-0.txt", "work-1.txt", "work-2.txt")
        git(self.repo, "commit", "-q", "-m", "seed")
        for i in range(3):  # the three real entries: modified tracked work
            (self.repo / f"work-{i}.txt").write_text("v2\n", encoding="utf-8")
        for i in range(3000):  # the generated churn: build output at scale
            (self.repo / f"build-{i}.pyc").write_bytes(b"\x00binary-ish")
        r = run("tree_clean_check.py", "--root", self.root, "--max-depth", "1",
                "--json")
        result = json.loads(r.stdout)["results"][0]
        self.assertEqual(result["real_count"], 3, result)
        named = {entry["path"] for entry in result["real"]}
        self.assertEqual(named, {"work-0.txt", "work-1.txt", "work-2.txt"}, named)
        self.assertGreaterEqual(result["generated"], 3000, result)
        # The judgment names the three, not the total: the failure output
        # carries the real paths, the generated count rides along separate.
        self.assertEqual(r.returncode, EXIT_VIOLATION, r.stdout + r.stderr)
        self.assertIn("work-0.txt", r.stdout)
        self.assertIn("work-2.txt", r.stdout)



if __name__ == "__main__":
    unittest.main()

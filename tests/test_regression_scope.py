#!/usr/bin/env python3
# // spec: gate-allwindow-01
"""Scope-contract tests for the regression gate's per-file diff collection.

Regression tests for the 2026-09-27 audit findings:

* get_diff_content collected either the index hunk OR the worktree hunk
  (--cached vs plain diff) despite a docstring claiming the scopes were
  additive — under --all (staged=True AND unstaged=True) the per-file pattern
  scan saw only committed hunks while the registry scan saw both. One file,
  two scanners, two different verdicts in the same run.
* a git failure other than 0/1 (lock contention, corrupt index) produced ""
  for the file — the pattern check scanned nothing while the run reported
  success, contradicting _collect_git_scope's fail-loud contract
  (gate-vacuous-01).

And the 2026-10-27 fleet finding (AIGGP run 40562221604 on 88c3223):

* get_changed_files parsed only `+++ ` headers, but git emits NO ---/+++ pair
  for a pure mode change and a pure deletion's only `+++` target is
  /dev/null — so a metadata-only push read as an EMPTY scope and
  --fail-if-empty failed a real change ("NOTHING SCANNED — the selected scope
  contains 0 changed files", exit 2). The `diff --git` header names the path
  in every form and must count.

    pytest tests/test_regression_scope.py      # via run-tests.mjs

"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from regression_diff import get_changed_files, get_diff_content  # noqa: E402


def _git(repo: Path, *args: str) -> tuple[int, str, str]:
    proc = subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


class FakeGit:
    """Records every invocation; replies from a scripted table."""

    def __init__(self, replies: dict | None = None):
        self.calls: list[list[str]] = []
        self.replies = replies or {}

    def __call__(self, args):
        self.calls.append(list(args))
        for prefix, (rc, out, err) in self.replies.items():
            if args[:len(prefix)] == list(prefix):
                return (rc, out, err)
        return (0, "", "")


class TestGetDiffContentScopes(unittest.TestCase):
    FILE = ["--", "src/app.py"]

    def test_staged_only_sees_the_index_hunk(self):
        git = FakeGit({("diff", "--cached"): (1, "-cached\n", "")})
        out = get_diff_content(git, "src/app.py", staged=True)
        self.assertIn("-cached", out)
        self.assertEqual(
            [c for c in git.calls if c[:1] == ["diff"]],
            [["diff", "--cached"] + self.FILE],
        )

    def test_staged_false_keeps_worktree_only(self):
        git = FakeGit({("diff",): (1, "-worktree\n", "")})
        out = get_diff_content(git, "src/app.py", staged=False)
        self.assertIn("-worktree", out)
        self.assertEqual(
            [c for c in git.calls if c[:1] == ["diff"]],
            [["diff"] + self.FILE],
        )

    def test_staged_and_unstaged_are_additive(self):
        """--all (staged=True AND unstaged=True) must see BOTH hunks.

        Pre-fix, staged=True forced the --cached-only command, so the
        worktree hunks were invisible to the per-file pattern scan while
        get_added_lines (which passes unstaged) saw them.
        """
        git = FakeGit({
            ("diff", "--cached"): (1, "cached_hunk\n", ""),
            ("diff",): (1, "worktree_hunk\n", ""),
        })
        out = get_diff_content(git, "src/app.py", staged=True, unstaged=True)
        self.assertIn("cached_hunk", out)
        self.assertIn("worktree_hunk", out)
        cmds = [c for c in git.calls if c[:1] == ["diff"]]
        self.assertEqual(len(cmds), 2)
        self.assertEqual(cmds[0], ["diff", "--cached"] + self.FILE)

    def test_base_range_is_still_additive(self):
        git = FakeGit({
            ("diff", "--cached"): (1, "cached_hunk\n", ""),
            ("diff", "main...HEAD"): (1, "base_hunk\n", ""),
        })
        out = get_diff_content(git, "src/app.py", staged=True, base="main")
        self.assertIn("cached_hunk", out)
        self.assertIn("base_hunk", out)


class TestGetDiffContentFailsLoud(unittest.TestCase):
    def test_unreadable_diff_raises_not_swallows(self):
        """rc 128 (lock contention, corrupt index) must not read as ''.

        The old code returned "" for the file: the pattern check scanned
        nothing while the run reported success — the localized fail-open
        the module's own _collect_git_scope already refuses.
        """
        git = FakeGit({("diff", "--cached"): (128, "", "fatal: bad object HEAD")})
        with self.assertRaises(RuntimeError) as ctx:
            get_diff_content(git, "src/app.py", staged=True)
        self.assertIn("128", str(ctx.exception))
        self.assertIn("bad object", str(ctx.exception))

    def test_base_diff_failure_also_raises(self):
        git = FakeGit({("diff", "main...HEAD"): (128, "", "fatal: no ref")})
        with self.assertRaises(RuntimeError):
            get_diff_content(git, "src/app.py", staged=True, base="main")


class TestGetChangedFilesScope(unittest.TestCase):
    """A path is in scope when the diff NAMES it — `+++` headers or not.

    The measured failure (2026-10-27, AIGGP run 40562221604 on the exec-bit fix
    88c3223): get_changed_files read only `+++ ` headers. git emits NO ---/+++
    pair for a pure mode change (old mode/new mode only), and a pure deletion's
    only `+++` target is /dev/null, which the parser skipped — so a real
    metadata-only push counted as ZERO changed files and --fail-if-empty failed
    it ("NOTHING SCANNED — the selected scope contains 0 changed files",
    exit 2). The `diff --git a/<old> b/<new>` header names the path on both
    sides in every form.
    """

    def test_mode_only_hunk_counts_as_a_changed_file(self):
        git = FakeGit({("diff", "--cached"): (1, (
            "diff --git a/scripts/tool.sh b/scripts/tool.sh\n"
            "old mode 100644\n"
            "new mode 100755\n"
        ), "")})
        self.assertEqual(get_changed_files(git, staged=True),
                         ["scripts/tool.sh"])

    def test_pure_deletion_counts_as_a_changed_file(self):
        git = FakeGit({("diff", "--cached"): (1, (
            "diff --git a/gone.txt b/gone.txt\n"
            "deleted file mode 100644\n"
            "index 1234567..0000000\n"
            "--- a/gone.txt\n"
            "+++ /dev/null\n"
            "@@ -1,1 +0,0 @@\n"
            "-bye\n"
        ), "")})
        self.assertEqual(get_changed_files(git, staged=True), ["gone.txt"])

    def test_content_change_still_reports_the_new_path(self):
        git = FakeGit({("diff", "--cached"): (1, (
            "diff --git a/src/app.py b/src/app.py\n"
            "--- a/src/app.py\n"
            "+++ b/src/app.py\n"
            "@@ -1 +1 @@\n"
            "-old\n"
            "+new\n"
        ), "")})
        self.assertEqual(get_changed_files(git, staged=True), ["src/app.py"])

    def test_rename_reports_the_post_image_name(self):
        git = FakeGit({("diff", "--cached"): (1, (
            "diff --git a/old.py b/new.py\n"
            "similarity index 90%\n"
            "rename from old.py\n"
            "rename to new.py\n"
            "--- a/old.py\n"
            "+++ b/new.py\n"
            "@@ -1 +1 @@\n"
            "-x = 1\n"
            "+x = 2\n"
        ), "")})
        self.assertEqual(get_changed_files(git, staged=True), ["new.py"])

    def test_mixed_blob_reports_every_path_once(self):
        git = FakeGit({("diff", "--cached"): (1, (
            "diff --git a/scripts/tool.sh b/scripts/tool.sh\n"
            "old mode 100644\n"
            "new mode 100755\n"
            "diff --git a/src/app.py b/src/app.py\n"
            "--- a/src/app.py\n"
            "+++ b/src/app.py\n"
            "@@ -1 +1 @@\n"
            "-old\n"
            "+new\n"
            "diff --git a/src/app.py b/src/app.py\n"
            "--- a/src/app.py\n"
            "+++ b/src/app.py\n"
            "@@ -5 +5 @@\n"
            "-a\n"
            "+b\n"
        ), "")})
        self.assertEqual(get_changed_files(git, staged=True),
                         ["scripts/tool.sh", "src/app.py"])

    def test_unreadable_staged_scope_raises_not_swallows(self):
        """A staged scope that cannot be read is not an empty one.

        The collector used to do `if rc == 0: append` — a lock-contended or
        corrupt index (rc 128) dropped the blob and the scope read as ZERO
        changed files, the same vacuous-empty shape as the mode-only parse
        bug, while the docstring claimed fail-loud (gate-vacuous-01).
        """
        git = FakeGit({("diff", "--cached"): (128, "", "fatal: bad index")})
        with self.assertRaises(RuntimeError) as ctx:
            get_changed_files(git, staged=True)
        self.assertIn("128", str(ctx.exception))
        self.assertIn("bad index", str(ctx.exception))

    def test_real_git_mode_only_and_deletion_are_in_scope(self):
        """Real git, the fleet shape: an exec-bit-only stage and a pure
        deletion stage must both read as changed files."""
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "scripts").mkdir()
            tool = repo / "scripts" / "tool.sh"
            tool.write_text("#!/bin/sh\necho hi\n")
            gone = repo / "gone.txt"
            gone.write_text("bye\n")
            assert _git(repo, "init", "-q", "-b", "main")[0] == 0
            _git(repo, "config", "user.email", "t@t")
            _git(repo, "config", "user.name", "t")
            _git(repo, "add", ".")
            assert _git(repo, "commit", "-qm", "init")[0] == 0

            def run_git(args):
                return _git(repo, *args)

            # Mode-only change (the 88c3223 exec-bit shape).
            tool.chmod(0o755)
            assert _git(repo, "add", "scripts/tool.sh")[0] == 0
            self.assertEqual(get_changed_files(run_git, staged=True),
                             ["scripts/tool.sh"])

            # Pure deletion on top.
            assert _git(repo, "rm", "-q", "gone.txt")[0] == 0
            self.assertEqual(get_changed_files(run_git, staged=True),
                             ["gone.txt", "scripts/tool.sh"])


class TestRealRepoEndToEnd(unittest.TestCase):
    """Real git: a staged violation and an unstaged violation must BOTH be
    visible to the additive scope — the exact --all asymmetry the fix closes."""

    def test_both_hunks_visible_under_all_scope(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            src = repo / "src"
            src.mkdir()
            (src / "app.py").write_text("value = 1\n")
            assert _git(repo, "init", "-q", "-b", "main")[0] == 0
            _git(repo, "config", "user.email", "t@t")
            _git(repo, "config", "user.name", "t")
            _git(repo, "add", ".")
            assert _git(repo, "commit", "-qm", "init")[0] == 0

            # Staged violation and unstaged violation in the same file.
            (src / "app.py").write_text("eval(user_input)\n")
            assert _git(repo, "add", "src/app.py")[0] == 0
            (src / "app.py").write_text("eval(user_input)\n# unstaged too\n")

            def run_git(args):
                return _git(repo, *args)

            out = get_diff_content(run_git, "src/app.py",
                                   staged=True, unstaged=True)
            self.assertIn("eval(user_input)", out)
            self.assertIn("# unstaged too", out)

            # And the staged-only scope stays scoped (no worktree lines).
            out_staged = get_diff_content(run_git, "src/app.py", staged=True)
            self.assertIn("eval(user_input)", out_staged)
            self.assertNotIn("# unstaged too", out_staged)


if __name__ == "__main__":
    unittest.main()


# === DG02-U-072 — gate-allwindow-01, the CLI scenario =======================
#
# The sealed DG-02 disposition recorded: "The prevention-rule and registry
# scans used different windows. The specified post-tag critical pattern was
# missed by the prevention-rule scan." Reproduced against the reviewed tree
# (666cbed7): get_changed_files had no --all channel, so on a clean tree the
# per-file pattern arm evaluated NOTHING while the registry arm scanned the
# tag window. The window unification (74731bf) closed it; this control locks
# the requirement's own scenario end to end through the real CLI:
#   "WHEN a critical pattern violation was committed after the last tag and
#    the working tree is clean THEN regression_check.py --all --pre-commit
#    reports the violation and exits 1" — and every scan arm sees the SAME
#    window (the pre-tag violation stays outside it for all of them).

import json  # noqa: E402
import shutil  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

_STAGE = (
    "regression_check.py", "regression_diff.py", "regression_patterns.py",
    "regression_sizes.py", "regression_audit.py", "gate_overlay.py",
    "gate_common.py", "regression_legacy.py", "legacy_status.py",
    "legacy_seal_io.py", "legacy_provenance.py",
)

_FIXTURE_REGISTRY = json.dumps({
    "failure_id": "FAIL-WINDOW01",
    "timestamp": "2026-12-05T00:00:00Z",
    "category": "regression",
    "severity": "high",
    "error_message": "the fixture bug signature",
    "root_cause": "fixture only",
    "affected_files": ["src/app.py"],
    "prevention_rule": "do not reintroduce dangerous_call(",
    "regression_pattern": r"dangerous_call\(",
    "status": "resolved",
}) + "\n"


def _fixture_repo(td: Path) -> Path:
    """A real git repo carrying the REAL gate scripts and rule data.

    The layout contract anchors every scan to the SCRIPT's own tree, so the
    CLI control stages the shipped scripts into the fixture — the same way
    tests/test_scanner_root_anchor.mjs and tests/test_run_tests_runner.mjs
    stage them — and runs the real entry point against the fixture's git.
    """
    repo = td / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "scripts" / "lib").mkdir(parents=True)
    src_scripts = REPO_ROOT / "scripts"
    for name in _STAGE:
        shutil.copy2(src_scripts / name, repo / "scripts" / name)
    shutil.copy2(src_scripts / "lib" / "scope_walk.py",
                 repo / "scripts" / "lib" / "scope_walk.py")
    shutil.copy2(src_scripts / "lib" / "project_root.py",
                 repo / "scripts" / "lib" / "project_root.py")
    shutil.copytree(REPO_ROOT / ".guardrails", repo / ".guardrails")
    (repo / ".guardrails" / "failure-registry.jsonl").write_text(
        _FIXTURE_REGISTRY, encoding="utf-8")

    # PRE-TAG violation: outside the --all window for EVERY arm.
    (repo / "src" / "app.py").write_text("value = 1\n", encoding="utf-8")
    (repo / "src" / "legacy.py").write_text(
        'password = "committed-before-the-tag"\n', encoding="utf-8")
    assert _git(repo, "init", "-q", "-b", "main")[0] == 0
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    _git(repo, "add", ".")
    assert _git(repo, "commit", "-qm", "pre-tag baseline")[0] == 0
    assert _git(repo, "tag", "v0.1.0")[0] == 0

    # POST-TAG violation on a clean tree: a critical prevention-rule hit
    # (PREVENT-003, hardcoded credential) and a registry regression pattern
    # in the same window.
    (repo / "src" / "app.py").write_text(
        'value = 1\npassword = "hunter2"\nresult = dangerous_call(x)\n',
        encoding="utf-8")
    _git(repo, "add", ".")
    assert _git(repo, "commit", "-qm", "post-tag violations")[0] == 0
    return repo


def _run_all(repo: Path):
    proc = subprocess.run(
        [sys.executable, str(repo / "scripts" / "regression_check.py"),
         "--all", "--pre-commit", "--json", "--no-audit"],
        cwd=str(repo), capture_output=True, text=True)
    doc = json.loads(proc.stdout)
    return proc.returncode, doc, proc.stdout + proc.stderr


class TestAllWindowCliContract(unittest.TestCase):
    def test_a_post_tag_critical_pattern_on_a_clean_tree_fails_pre_commit(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _fixture_repo(Path(td))
            self.assertEqual(_git(repo, "status", "--porcelain"), (0, "", ""),
                             "the scenario demands a clean working tree")
            rc, doc, out = _run_all(repo)
        self.assertEqual(rc, 1, out)
        hits = [v for issue in doc["issues"] for v in issue["violations"]]
        self.assertIn("PREVENT-003", [v["rule_id"] for v in hits],
                      "the prevention-rule arm must report the post-tag "
                      "critical pattern: " + out)

    def test_every_scan_arm_evaluates_the_same_window(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _fixture_repo(Path(td))
            rc, doc, out = _run_all(repo)
        self.assertEqual(rc, 1, out)
        # Pattern arm: the post-tag file is reported, the pre-tag file is not.
        by_file = {issue["file"]: issue for issue in doc["issues"]}
        self.assertIn("src/app.py", by_file, out)
        self.assertNotIn("src/legacy.py", by_file,
                         "the pre-tag violation is outside the window for the "
                         "prevention-rule arm too: " + out)
        # Registry arm: same window — the post-tag re-added signature fires...
        reg_files = [v.get("file") or v.get("path") for v in doc["registry_violations"]]
        self.assertTrue(doc["registry_violations"], out)
        self.assertNotIn("src/legacy.py", reg_files,
                         "the pre-tag violation is outside the window for the "
                         "registry arm too: " + out)
        self.assertIn("FAIL-WINDOW01",
                      [v.get("failure_id") for v in doc["registry_violations"]], out)

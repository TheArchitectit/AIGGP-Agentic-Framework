# spec: fw-ci-09, rel-fixcommit-02, audit-impl-06, rule-proof-08
"""Four detector defects the fleet reported, each with a control that is red
on drift (2026-12-13):

  * `gen-checksums.py` crashed with a traceback when a manifest-listed file
    had been deleted (RADCA) — it must report a NAMED failure (fw-ci-09).
  * bundled failure-registry rows cited SHAs a rebase had orphaned; every
    consumer's gate failed on another repository's data, and the local check
    said "yes" because the object was still in the developer's odb
    (rel-fixcommit-02).
  * `implementation_audit.py` read "pytest missing" as "collects no tests"
    (RADCA) — a missing runner became a false TEST-MISSING; it must be
    NOT_RUN for that file with the reason (audit-impl-06).
  * the acceptance claim's independence is a label; the claim must at least
    be RE-DERIVABLE — it records the bindings and the commands a later
    auditor re-runs, and `--check` re-runs them (rule-proof-08).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
PYTHON = sys.executable

sys.path.insert(0, str(SCRIPTS))


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {r.stderr}")
    return r.stdout


def git_repo(base: Path) -> Path:
    git(base, "init", "-q")
    git(base, "config", "user.email", "t@example.com")
    git(base, "config", "user.name", "t")
    git(base, "config", "commit.gpgsign", "false")
    return base


class TestChecksumsNamesADeletedFile(unittest.TestCase):
    """fw-ci-09: a deleted manifest-listed file is a named FAIL, not a crash."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git_repo(self.repo)
        (self.repo / "scripts").mkdir()
        (self.repo / "hub").mkdir()
        for name in ("a.py", "b.py"):
            (self.repo / "scripts" / name).write_text("# script\n", encoding="utf-8")
        (self.repo / "hub" / "mod.py").write_text("# module\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "seed")
        # The tool under test is the SHIPPED one, copied into the fixture repo.
        for name in ("gen-checksums.py", "gate_report.py", "gate_common.py"):
            shutil.copy(SCRIPTS / name, self.repo / "scripts")
        shutil.copytree(SCRIPTS / "lib", self.repo / "scripts" / "lib")
        # The reporter commits the tree through hub.coherence (the shipped
        # layout carries it); a partial copy is a different defect class.
        shutil.copytree(REPO / "hub" / "coherence", self.repo / "hub" / "coherence")
        (self.repo / "hub" / "__init__.py").write_text("", encoding="utf-8")
        # The scope contract ships with the framework (fw-scope-01); a tree
        # without it cannot be scoped, and the reporter says so instead of
        # hashing whatever it finds.
        (self.repo / ".guardrails").mkdir()
        shutil.copy(REPO / ".guardrails" / "scope.json",
                    self.repo / ".guardrails" / "scope.json")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "ship the reporter")

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, *args):
        return subprocess.run([PYTHON, str(self.repo / "scripts" / "gen-checksums.py"),
                               *args, "--repo", str(self.repo)],
                              capture_output=True, text=True, cwd=str(self.repo))

    def test_verify_on_a_clean_tree_passes(self):
        self.assertEqual(self._run("generate").returncode, 0)
        r = self._run("verify")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("VERIFY OK", r.stdout)

    def test_deleted_manifest_file_is_named_not_a_traceback(self):
        self.assertEqual(self._run("generate").returncode, 0)
        # Still in the index (git ls-files sees it), gone from the working tree
        # — the exact shape RADCA hit.
        (self.repo / "scripts" / "b.py").unlink()
        r = self._run("verify")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr,
                         "a deleted file is a finding about the tree, never a "
                         "crash in the tool")
        self.assertIn("scripts/b.py", r.stdout + r.stderr)
        self.assertIn("absent from", r.stdout + r.stderr)

    def test_generate_refuses_to_ship_a_hole(self):
        (self.repo / "hub" / "mod.py").unlink()
        r = self._run("generate")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("hub/mod.py", r.stdout + r.stderr)
        manifest = self.repo / "CHECKSUMS.sha256"
        self.assertFalse(
            manifest.exists() and "hub/mod.py" in manifest.read_text(encoding="utf-8"),
            "a manifest that names a file it could not digest is the hole "
            "this mode must refuse")


class TestFixCommitReachability(unittest.TestCase):
    """rel-fixcommit-02: present is not reachable, and the consumer is told so
    instead of being failed for another repository's row."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "owner").mkdir()
        self.owner = git_repo(self.root / "owner")
        (self.owner / ".guardrails").mkdir()
        (self.owner / "a.py").write_text("# x\n", encoding="utf-8")
        git(self.owner, "add", "-A")
        git(self.owner, "commit", "-q", "-m", "seed")
        head = git(self.owner, "rev-parse", "HEAD").strip()
        # A dangling commit: an object no ref carries — the rebase orphan.
        tree = git(self.owner, "rev-parse", "HEAD^{tree}").strip()
        self.dangling = subprocess.run(
            ["git", "commit-tree", tree, "-p", head, "-m", "orphaned fix"],
            cwd=str(self.owner), capture_output=True, text=True,
            check=True).stdout.strip()
        self.consumer = self.root / "consumer"
        self.consumer.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def _row(self, sha: str) -> dict:
        return {
            "failure_id": "FAIL-test0001", "timestamp": "2026-12-13T00:00:00Z",
            "category": "runtime", "severity": "medium",
            "error_message": "x", "root_cause": "y",
            "affected_files": ["a.py"], "fix_commit": sha,
            "regression_pattern": "", "prevention_rule": "z",
            "status": "resolved",
        }

    def _registry(self, sha: str) -> Path:
        path = self.owner / ".guardrails" / "failure-registry.jsonl"
        path.write_text(json.dumps(self._row(sha)) + "\n", encoding="utf-8")
        return path

    def test_a_dangling_object_is_not_verification(self):
        import failure_registry_check as F
        self.assertEqual(F._sha_state(self.owner, git(self.owner, "rev-parse",
                                                      "HEAD").strip()), "verified")
        self.assertEqual(F._sha_state(self.owner, self.dangling), "unreachable")
        self.assertEqual(F._sha_state(self.owner, "0" * 40), "absent")

    def test_the_owner_must_rebase_an_orphaned_row(self):
        import failure_registry_check as F
        self._registry(self.dangling)
        code, findings = F.check(None, devgate_root=self.owner,
                                 project_root=self.owner)
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("no ref carries it" in f for f in findings), findings)

    def test_a_consumer_reports_not_run_not_fail(self):
        import failure_registry_check as F
        self._registry(self.dangling)
        scope: dict = {}
        code, findings = F.check(None, devgate_root=self.owner,
                                 project_root=self.consumer, scope=scope)
        self.assertEqual(code, 3,
                         "a bundled row this checkout cannot repair is NOT_RUN "
                         f"(never a consumer FAIL): {findings}")
        self.assertEqual(len(scope["not_run"]), 1)
        self.assertIn("bundled row", scope["not_run"][0])

    def test_a_verified_row_is_green(self):
        import failure_registry_check as F
        head = git(self.owner, "rev-parse", "HEAD").strip()
        self._registry(head)
        code, findings = F.check(None, devgate_root=self.owner,
                                 project_root=self.owner)
        self.assertEqual(code, 0, findings)


class TestAuditRunnerMissingIsNotRun(unittest.TestCase):
    """audit-impl-06: a missing runner is NOT_RUN, never a false TEST-MISSING."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        spec = self.root / "openspec" / "specs" / "demo"
        spec.mkdir(parents=True)
        (spec / "spec.md").write_text(
            "# demo Specification\n\n## Purpose\n\nA demo capability.\n\n"
            "## Requirements\n\n### Requirement: Demo works\n"
            "<!-- id: demo-01 -->\nThe demo SHALL work.\n\n"
            "#### Scenario: the demo runs\n- **WHEN** it runs\n"
            "- **THEN** it works\n\n"
            "| Requirement | Status | Implementation | Verification |\n"
            "| --- | --- | --- | --- |\n"
            "| `demo-01` (Demo works) | **EXERCISED** | `scripts/impl.py` | "
            "`tests/test_demo.py` |\n", encoding="utf-8")
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "impl.py").write_text("# impl demo-01\n",
                                                       encoding="utf-8")
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_demo.py").write_text(
            "def test_demo_01():\n    assert True\n", encoding="utf-8")
        # The shadow: `python -m pytest` imports this and dies, which is what a
        # consumer without pytest installed looks like to the audit.
        self.shadow = self.root / "_shadow"
        self.shadow.mkdir()
        (self.shadow / "pytest.py").write_text(
            'raise ImportError("pytest is not installed in this environment")\n',
            encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _audit(self, shadow: bool):
        sys.path.insert(0, str(SCRIPTS))
        import implementation_audit as A
        A.reset_test_cache()
        env = dict(os.environ)
        if shadow:
            env["PYTHONPATH"] = str(self.shadow)
        old = os.environ.get("PYTHONPATH")
        os.environ["PYTHONPATH"] = env.get("PYTHONPATH", "")
        try:
            return A.audit(self.root)
        finally:
            if old is None:
                os.environ.pop("PYTHONPATH", None)
            else:
                os.environ["PYTHONPATH"] = old
            A.reset_test_cache()

    def test_missing_runner_is_not_run_with_a_reason(self):
        findings, stats = self._audit(shadow=True)
        kinds = [(k, why) for _cap, _rid, k, why in findings]
        not_run = [w for k, w in kinds if k == "TEST-NOT-RUN"]
        self.assertEqual(stats["not_run"], 1, findings)
        self.assertTrue(not_run, findings)
        self.assertIn("test runner", not_run[0])
        self.assertIn("pytest is not installed", not_run[0])
        self.assertFalse([w for k, w in kinds if k == "TEST-MISSING"],
                         "the runner's absence was charged to the test file")

    def test_a_working_runner_binds_the_test(self):
        findings, stats = self._audit(shadow=False)
        self.assertEqual(stats["not_run"], 0)
        self.assertGreater(stats["tests"], 0, findings)
        self.assertFalse([k for _c, _r, k, _w in findings
                          if k in ("TEST-MISSING", "TEST-NOT-RUN")], findings)


class TestAcceptanceClaimIsRederivable(unittest.TestCase):
    """rule-proof-08: the claim records what it bound and how to re-check it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / ".guardrails").mkdir()
        (self.root / "impl.md").write_text("the demo-01 artifact\n", encoding="utf-8")
        import hashlib
        digest = hashlib.sha256((self.root / "impl.md").read_bytes()).hexdigest()
        (self.root / ".guardrails" / "gap-features.json").write_text(json.dumps({
            "schema": "devgate.gap-features/v1",
            "features": [{"id": "demo-01",
                          "implementation": {"path": "impl.md", "sha256": digest}}],
        }), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _seal(self, *args):
        return subprocess.run(
            [PYTHON, str(SCRIPTS / "seal-gap-acceptance.py"),
             "--root", str(self.root), *args],
            capture_output=True, text=True)

    def test_no_seal_is_not_run(self):
        r = subprocess.run(
            [PYTHON, str(SCRIPTS / "seal-gap-acceptance.py"),
             "--root", str(self.root), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_the_claim_records_its_bindings_and_the_auditor_commands(self):
        self.assertEqual(self._seal("--verifier", "audit-agent").returncode, 0)
        claim = json.loads((self.root / ".guardrails" /
                            "gap-acceptance.claim.json").read_text(encoding="utf-8"))
        self.assertEqual(claim["independence_scope"], "process-label",
                         "the label must stay honest: independence is the "
                         "audit role's, not this record's")
        self.assertEqual([b["id"] for b in claim["bindings"]], ["demo-01"])
        self.assertTrue(claim["bindings"][0]["sha256"])
        commands = " ".join(claim["audit_commands"])
        self.assertIn("seal-gap-acceptance.py --root . --check", commands)
        self.assertIn("openspec_proof_gate.py --root . --gaps", commands)

    def test_check_re_derives_and_catches_drift(self):
        self.assertEqual(self._seal("--verifier", "audit-agent").returncode, 0)
        ok = self._seal("--check")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("RE-DERIVABLE", ok.stdout)
        (self.root / "impl.md").write_text("changed after the seal\n",
                                           encoding="utf-8")
        drifted = self._seal("--check")
        self.assertEqual(drifted.returncode, 1, drifted.stdout + drifted.stderr)
        self.assertIn("sha256 drift", drifted.stdout)


if __name__ == "__main__":
    unittest.main()

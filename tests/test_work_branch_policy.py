"""Work branch policy: generated names, compare-and-delete retirement and the gate.

Every remote is a disposable local bare repository. The claim-state stub stands
in for the claim ledger; no live ledger or hosted service is touched.
"""
import datetime
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RETIRE = ROOT / "scripts" / "retire-work.sh"
SPEC = importlib.util.spec_from_file_location(
    "check_work_branches", ROOT / "scripts" / "check-work-branches.py")
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)
STUB = """import json, sys
from pathlib import Path
state = json.loads(Path("claim-state.json").read_text()) if Path("claim-state.json").exists() else {}
print(json.dumps({"status": state.get(sys.argv[-1], {"state": "proposed", "claim": None})}))
"""
TODAY = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
HANDLE = "87ae2e9e8cb2"


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


def retire(cwd, *args):
    return subprocess.run(["bash", str(RETIRE), *args], cwd=cwd, capture_output=True, text=True)


class WorkBranchPolicy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="work-branch-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        git(self.root, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(self.root, "clone", "-q", "origin.git", "client")
        self.client = self.root / "client"
        git(self.client, "config", "user.email", "fixture@example.invalid")
        git(self.client, "config", "user.name", "Fixture")
        git(self.client, "commit", "-q", "--allow-empty", "-m", "base")
        git(self.client, "push", "-q", "origin", "main", "main:refs/claims/ledger")
        (self.client / "scripts").mkdir()
        (self.client / "scripts" / "collaboration.py").write_text(STUB)
        self.base = self.head("main")

    def head(self, ref):
        return git(self.client, "rev-parse", ref).stdout.strip()

    def branch(self, name, land=False):
        """Push one work branch; a landed tip is the commit main already has."""
        git(self.client, "switch", "-q", "--detach", "origin/main")
        if not land:
            git(self.client, "commit", "-q", "--allow-empty", "-m", "work on " + name)
        tip = self.head("HEAD")
        git(self.client, "push", "-q", "origin", "HEAD:refs/heads/" + name)
        return tip

    def remote_heads(self):
        return {row.split("\t")[1] for row in
                git(self.client, "ls-remote", "--heads", "origin").stdout.splitlines()}

    def gate(self):
        return GATE.check(self.client)

    def test_a_claim_name_encodes_its_unit_and_handle(self):
        self.assertEqual(GATE.claim_name("pt-0001-" + HANDLE), ("PT-0001", HANDLE))
        self.assertIsNone(GATE.claim_name("sl-0006-" + HANDLE))
        self.assertIsNone(GATE.claim_name("pt-0001"))
        self.assertIsNone(GATE.claim_name("docs-2026-01-01"))

    def test_landed_branch_is_retired_and_main_kept(self):
        tip = self.branch("work/2026-01-01-docs", land=True)
        git(self.client, "tag", "-a", "v1.2.3", "-m", "documented release", tip)
        git(self.client, "push", "origin", "v1.2.3")
        done = retire(self.client, "work/2026-01-01-docs", tip)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("refs/heads/work/2026-01-01-docs", self.remote_heads())
        self.assertIn("refs/heads/main", self.remote_heads())
        self.assertIn("refs/heads/preserve/2026-01-01-docs/" + tip, self.remote_heads())
        self.assertIn("landed in origin/main " + self.base, done.stdout)
        git(self.root, "clone", "--quiet", "origin.git", "release-reader")
        self.assertEqual(git(self.root / "release-reader", "describe", "--tags", "--abbrev=0",
                             "origin/main").stdout.strip(), "v1.2.3")
        self.assertEqual(git(self.root / "release-reader", "tag", "--list").stdout.splitlines(), ["v1.2.3"])

    def test_unlanded_tip_needs_explicit_abandon(self):
        tip = self.branch("work/" + TODAY + "-docs")
        kept = retire(self.client, "work/" + TODAY + "-docs", tip)
        self.assertNotEqual(kept.returncode, 0)
        self.assertIn("pass --abandon", kept.stderr)
        self.assertIn("refs/heads/work/" + TODAY + "-docs", self.remote_heads())
        done = retire(self.client, "work/" + TODAY + "-docs", tip, "--abandon")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("refs/heads/work/" + TODAY + "-docs", self.remote_heads())
        self.assertIn("abandoned", done.stdout)
        self.assertIn(tip, done.stdout)
        self.assertEqual(self.head("origin/main"), self.base)

    def test_retired_tip_is_available_in_a_fresh_clone(self):
        """collab-recover-01 keeps a clonable tip and a review receipt naming it."""
        name = "work/" + TODAY + "-retain"
        tip = self.branch(name)
        done = retire(self.client, name, tip, "--preserve", "preserve/maintenance")
        self.assertEqual(done.returncode, 0, done.stderr)
        ref = "preserve/maintenance/" + name.removeprefix("work/") + "/" + tip
        self.assertIn("refs/heads/" + ref, done.stdout)
        git(self.root, "clone", "--quiet", "origin.git", "reader")
        self.assertEqual(git(self.root / "reader", "rev-parse", "origin/" + ref).stdout.strip(), tip)
        self.assertNotIn("refs/heads/" + name, self.remote_heads())
        record_ref = done.stdout.split("review record ", 1)[1].splitlines()[0]
        fetched = "refs/remotes/origin/" + record_ref.removeprefix("refs/heads/")
        self.assertEqual(git(self.root / "reader", "rev-parse", fetched + "^").stdout.strip(), tip)
        record = git(self.root / "reader", "show", "-s", "--format=%B", fetched).stdout
        self.assertIn("Source: refs/heads/" + name, record)
        self.assertIn("Preservation ref: refs/heads/" + ref, record)

    def test_atomic_retirement_refusal_retains_source_when_review_ref_is_rejected(self):
        name = "work/" + TODAY + "-held"
        tip = self.branch(name)
        hook = self.root / "origin.git/hooks/update"
        hook.write_text('#!/bin/sh\ncase "$1" in refs/heads/retirement-review/*) exit 1;; esac\n')
        hook.chmod(0o755)
        result = retire(self.client, name, tip, "--abandon")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("atomic retirement refused", result.stderr)
        self.assertEqual(git(self.client, "ls-remote", "origin", "refs/heads/" + name).stdout.split()[0], tip)
        self.assertFalse(any(ref.startswith("refs/heads/preserve/") for ref in self.remote_heads()))

    def test_recovery_finds_raw_body_until_a_durable_branch_contains_it(self):
        raw = git(self.client, "commit-tree", "HEAD^{tree}", "-p", "HEAD",
                  "-m", "orphaned body").stdout.strip()
        code, problems, report = GATE.recover(self.client, [])
        self.assertEqual(code, 1, report)
        self.assertTrue(any(raw in problem for problem in problems))
        child = git(self.client, "commit-tree", "HEAD^{tree}", "-p", raw,
                    "-m", "preserved follow-up").stdout.strip()
        git(self.client, "push", "origin", child + ":refs/heads/preserve/body")
        code, problems, report = GATE.recover(self.client, [raw])
        self.assertEqual((code, problems), (0, []), report)

    def test_preservation_ref_conflict_keeps_original_branch(self):
        name = "work/" + TODAY + "-retain"
        tip = self.branch(name)
        ref = "refs/heads/preserve/" + name.removeprefix("work/") + "/" + tip
        git(self.client, "push", "origin", self.base + ":" + ref)
        refused = retire(self.client, name, tip, "--abandon")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("preservation readback mismatch", refused.stderr)
        self.assertEqual(git(self.client, "ls-remote", "origin", ref).stdout.split()[0], self.base)
        self.assertEqual(git(self.client, "ls-remote", "origin", "refs/heads/" + name).stdout.split()[0], tip)

    def test_live_claim_refuses_abandon_until_released(self):
        name = "work/" + TODAY + "-pt-0001-" + HANDLE
        tip = self.branch(name)
        (self.client / "claim-state.json").write_text(
            json.dumps({"PT-0001": {"state": "claimed", "claim": HANDLE}}))
        refused = retire(self.client, name, tip, "--abandon")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("PT-0001 is claimed", refused.stderr)
        self.assertIn("refs/heads/" + name, self.remote_heads())
        (self.client / "claim-state.json").write_text(
            json.dumps({"PT-0001": {"state": "proposed", "claim": None}}))
        done = retire(self.client, name, tip, "--abandon")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("refs/heads/" + name, self.remote_heads())

    def test_abandon_is_allowed_when_the_live_claim_is_a_different_handle(self):
        # The stale-branch shape the liveness guard exists for: the branch
        # carries an old handle while a different claim is live (PT-0022's
        # scope rebind), so the branch is not that claim's work and must be
        # retirable. Only a live claim equal to the branch handle refuses.
        name = "work/" + TODAY + "-pt-0001-" + HANDLE
        tip = self.branch(name)
        (self.client / "claim-state.json").write_text(
            json.dumps({"PT-0001": {"state": "claimed", "claim": "b1c2d3e4f5a6"}}))
        done = retire(self.client, name, tip, "--abandon")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("refs/heads/" + name, self.remote_heads())
        self.assertIn("abandoned", done.stdout)
        self.assertIn(tip, done.stdout)

    def test_a_slice_label_is_plain_work_not_a_claim(self):
        # Slice claims are retired; an sl- label names no live claim.
        self.branch("work/" + TODAY + "-sl-0006-" + HANDLE)
        code, findings, report = self.gate()
        self.assertEqual((code, findings), (0, []), report)
        self.assertIn("0 open with a live claim", report)

    def test_other_dated_labels_are_plain_work_not_claims(self):
        # Only a partition (PT) id makes a name a claim branch.
        self.branch("work/" + TODAY + "-manifest-0001-" + HANDLE)
        code, findings, report = self.gate()
        self.assertEqual((code, findings), (0, []), report)
        self.assertIn("work-branches OK — 1 checked; 0 open with a live claim", report)
        tip = self.branch("work/2026-01-01-docs")
        other = "0" * 40
        for name, sha in (("work/2026-01-01-docs", other), ("main", tip),
                          ("feature/x", tip)):
            done = retire(self.client, name, sha)
            self.assertNotEqual(done.returncode, 0)
        self.assertIn("refs/heads/work/2026-01-01-docs", self.remote_heads())
        self.assertEqual(self.head("origin/main"), self.base)

    def test_gate_passes_for_live_claim_and_open_dated_work(self):
        self.branch("work/" + TODAY + "-pt-0001-" + HANDLE)
        self.branch("work/" + TODAY + "-docs")
        (self.client / "claim-state.json").write_text(
            json.dumps({"PT-0001": {"state": "in_review", "claim": HANDLE}}))
        code, findings, report = self.gate()
        self.assertEqual((code, findings), (0, []), report)
        self.assertIn("work-branches OK — 2 checked; 1 open with a live claim", report)

    def test_gate_reports_every_kind_of_leftover(self):
        self.branch("work/pt-0001")
        self.branch("work/2026-01-01-landed", land=True)
        self.branch("work/2026-01-01-stale")
        self.branch("work/" + TODAY + "-pt-0002-" + HANDLE)
        (self.client / "claim-state.json").write_text(
            json.dumps({"PT-0002": {"state": "proposed", "claim": None}}))
        code, findings, report = self.gate()
        self.assertEqual(code, 1)
        self.assertEqual(len(findings), 4, findings)
        # Findings come in branch-name order: dated names sort before undated ones.
        self.assertIn("landed in origin/main and still open", findings[0])
        self.assertIn("unlanded for more than 10 days", findings[1])
        self.assertIn("claim " + HANDLE + " on PT-0002 is proposed, not live", findings[2])
        self.assertIn("undated name", findings[3])
        self.assertIn("work-branches FAIL — 4 checked; 4 finding(s), 0 open with a live claim", report)

    def test_gate_is_not_run_without_a_reachable_origin(self):
        git(self.client, "remote", "set-url", "origin", str(self.root / "absent.git"))
        code, findings, report = self.gate()
        self.assertEqual((code, findings), (3, []))
        self.assertIn("gate-report: work-branches NOT_RUN — 0 checked; origin unreachable", report)

    def test_gate_passes_when_no_work_branch_is_open(self):
        code, findings, report = self.gate()
        self.assertEqual((code, findings), (0, []), report)
        self.assertIn("work-branches OK — 0 checked", report)


if __name__ == "__main__":
    unittest.main()

"""Public collaboration CLI: setup, two writers, child traces and derived slice state.

All remotes are disposable local bare repositories. Reviewer README files are
fixture content, not claims of a real project review. No live ledger or hosted
service is touched by these tests.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = (
    "slice_ledger.py", "slice_bridge.py", "slice_routing.py", "slice_partition_store.py",
    "slice_partition_replay.py", "slice_partitions.py", "collaboration_view.py",
    "slice_sessions.py", "slice_session_state.py", "slice_status.py", "collaboration.py",
    "collaboration_sessions.py", "collaboration_claim.sh",
)


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


class CollaborationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="collaboration-e2e-")
        root = Path(self.temp.name)
        seed = root / "seed"
        self.origin = root / "origin.git"
        git(root, "init", "-q", "--bare", "-b", "main", self.origin.name)
        git(root, "clone", "-q", self.origin.name, "seed")
        demo = ROOT / "templates" / "collaborative-slices" / "demo"
        shutil.copytree(demo, seed, dirs_exist_ok=True)
        generated = subprocess.run([
            sys.executable, str(ROOT / "scripts" / "collaborative_slices_setup.py"),
            str(ROOT / "templates" / "collaborative-slices" / "manifest.example.json"),
            "--root", str(seed), "--write"], capture_output=True, text=True)
        self.assertEqual(generated.returncode, 0, generated.stdout + generated.stderr)
        (seed / ".devgate" / "scripts").mkdir(parents=True)
        for name in TOOLS:
            shutil.copy(ROOT / "scripts" / name, seed / ".devgate" / "scripts" / name)
        (seed / ".gitignore").write_text(".devgate/\n", encoding="utf-8")
        (seed / "evidence").mkdir()
        (seed / "evidence" / "review.md").write_text(
            "Disposable lifecycle fixture. Merger and reviewer roles are separate here.\n",
            encoding="utf-8")
        self.identify(seed)
        git(seed, "add", ".")
        git(seed, "commit", "-qm", "publish declared partition scopes")
        git(seed, "push", "-q", "origin", "main")
        for name in ("a", "b", "reviewer", "child"):
            git(root, "clone", "-q", self.origin.name, name)
            self.identify(root / name)
            # Tooling is deliberately ignored in a consumer; install it locally.
            shutil.copytree(seed / ".devgate", root / name / ".devgate")
        self.a, self.b, self.reviewer, self.child = [root / name for name in
                                                      ("a", "b", "reviewer", "child")]
        self.command(self.a, "init")
        self.branches = {}

    def tearDown(self):
        self.temp.cleanup()

    def identify(self, directory):
        git(directory, "config", "user.name", "Fixture")
        git(directory, "config", "user.email", "fixture@example.invalid")

    def raw(self, cwd, *args):
        return subprocess.run([sys.executable, *args], cwd=cwd,
                              capture_output=True, text=True, check=False)

    def command(self, cwd, operation, *args, trusted=True):
        result = subprocess.run([
            sys.executable, str(cwd / ".devgate" / "scripts" / "collaboration.py"),
            operation, *args], cwd=cwd, capture_output=True, text=True, check=False)
        if not trusted:
            return result
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["schema"], "devgate.collaboration.result/v1")
        return data

    def failure(self, cwd, operation, *args):
        result = self.command(cwd, operation, *args, trusted=False)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertFalse(data["ok"])
        return data

    def append_event(self, directory, unit, event):
        git(self.reviewer, "fetch", "-q", "origin",
            "+refs/claims/ledger:refs/claims/ledger")
        git(self.reviewer, "checkout", "-q", "-B", "audit-holder", "refs/claims/ledger")
        path = self.reviewer / directory / (unit + ".jsonl")
        path.parent.mkdir(exist_ok=True)
        event.setdefault("ts", datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"))
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event) + "\n")
        git(self.reviewer, "commit", "-qam", "append adversarial ledger fixture")
        git(self.reviewer, "push", "-q", "origin", "HEAD:refs/claims/ledger")

    def checkout(self, writer, pt, agent):
        result = self.command(writer, "checkout", pt, "--agent", agent, "--job", "fixture")
        self.assertEqual(result["unit"], pt)
        self.assertEqual(result["partition"]["scope_commit"],
                         git(writer, "rev-parse", "origin/main").stdout.strip())
        self.assertFalse((writer / "one.txt").exists())
        # The branch name is generated from the claim: dated, the claimed id and
        # the claim handle, so two claims of one unit never share a branch.
        claim = result["partition"]["claim"]
        today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        self.assertEqual(result["branch"], "work/%s-%s-%s" % (today, pt.lower(), claim))
        self.assertEqual(git(writer, "branch", "--show-current").stdout.strip(), result["branch"])
        self.branches[pt] = result["branch"]
        return claim

    def write_and_checkin(self, writer, pt, agent):
        filename = "writer-" + pt.lower() + ".txt"
        (writer / filename).write_text("source from " + agent + "\n", encoding="utf-8")
        git(writer, "add", filename)
        git(writer, "commit", "-qm", "work on " + pt)
        return self.command(writer, "check-in", pt, "--agent", agent,
                            "--evidence", "evidence/review.md")

    def merge_work(self, branch):
        git(self.reviewer, "checkout", "-q", "main")
        git(self.reviewer, "fetch", "-q", "origin")
        git(self.reviewer, "merge", "--ff-only", "origin/main")
        git(self.reviewer, "merge", "--no-edit", "origin/" + branch)
        git(self.reviewer, "push", "-q", "origin", "HEAD:refs/heads/main")
        return git(self.reviewer, "rev-parse", "origin/main").stdout.strip()

    def accept(self, pt):
        git(self.reviewer, "fetch", "-q", "origin", "+refs/heads/*:refs/remotes/origin/*",
            "+refs/claims/ledger:refs/claims/ledger")
        where = "partitions/%s.jsonl" % pt
        last = git(self.reviewer, "show", "refs/claims/ledger:" + where).stdout.splitlines()[-1]
        submitted = json.loads(last)["commit"]
        merge = self.merge_work(self.branches[pt])
        self.assertEqual(git(self.reviewer, "merge-base", "--is-ancestor", submitted, merge).returncode, 0)
        result = self.command(self.reviewer, "accept", pt, "--agent", "independent-reviewer",
                              "--note", "evidence/review.md")
        self.assertEqual(result["operation"], "accept")
        return merge

    def two_accepted(self):
        self.checkout(self.a, "PT-0001", "writer-a")
        self.checkout(self.b, "PT-0002", "writer-b")
        for writer, pt, agent in ((self.a, "PT-0001", "writer-a"),
                                  (self.b, "PT-0002", "writer-b")):
            submitted = self.write_and_checkin(writer, pt, agent)
            self.assertEqual(submitted["state"], "in_review")
            self.assertFalse(submitted["merged"])
            self.assertTrue(submitted["pushed_ref_verified"])
            self.assertEqual(git(Path(self.temp.name) / "origin.git", "rev-parse",
                                 "heads/" + submitted["branch"]).stdout.strip(), submitted["commit"])
            self.accept(pt)
        self.command(self.a, "check")

    def test_wrong_branch_never_pushed(self):
        self.checkout(self.a, 'PT-0001', 'writer-a')
        git(self.a, 'switch', '-qc', 'work/unrelated')
        result = self.failure(self.a, 'check-in', 'PT-0001', '--agent', 'writer-a',
                              '--evidence', 'evidence/review.md')
        self.assertIn('branch does not match', str(result))
        self.assertFalse(git(self.a, 'ls-remote', 'origin', 'refs/heads/work/unrelated').stdout)

    def test_scoped_writers_and_submission(self):
        path = self.a / 'openspec/slices/partitions.jsonl'
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        for row in rows[:2]:
            row.update(write_paths=['src/'], shared_paths=['shared.txt'])
        path.write_text(''.join(json.dumps(row) + '\n' for row in rows))
        git(self.a, 'commit', '-qam', 'declare paths')
        git(self.a, 'push', 'origin', 'main')
        self.checkout(self.a, 'PT-0001', 'writer-a')
        self.failure(self.b, 'checkout', 'PT-0002', '--agent', 'writer-b')
        (self.a / 'unrelated').write_text('outside')
        git(self.a, 'add', 'unrelated')
        git(self.a, 'commit', '-qm', 'outside scope')
        result = self.failure(self.a, 'check-in', 'PT-0001', '--agent', 'writer-a',
                              '--evidence', 'evidence/review.md')
        self.assertIn('outside declared paths', str(result))
        git(self.a, 'mv', 'unrelated', 'shared.txt')
        git(self.a, 'commit', '-qm', 'restore scope')
        result = self.command(self.a, 'check-in', 'PT-0001', '--agent', 'writer-a',
                              '--evidence', 'evidence/review.md')
        self.assertEqual(self.accept('PT-0001'), result['commit'])

    def test_setup_two_writers_child_trace_and_derived_slice(self):
        found = self.command(self.a, "next")
        self.assertEqual({row["id"] for row in found["claimable"]}, {"PT-0001", "PT-0002"})
        self.assertNotIn("PT-0003", json.dumps(found))
        parent_claim = self.checkout(self.a, "PT-0001", "writer-a")
        self.checkout(self.b, "PT-0002", "writer-b")
        b = self.write_and_checkin(self.b, "PT-0002", "writer-b")
        self.assertEqual(self.accept("PT-0002"), b["commit"])
        child_tasks = self.command(self.a, "session-status", "PT-0001")
        self.assertEqual(child_tasks["holder"], "writer-a")
        scope = self.command(self.a, "status", "PT-0001")["status"]
        child = self.command(self.a, "session-checkout", "PT-0001", "--holder", "writer-a",
                             "--worker", "subagent-a", "--tasks", scope["task_ids"][0])
        session = child["session"]
        self.command(self.a, "session-checkpoint", "PT-0001", "--holder", "writer-a",
                     "--worker", "subagent-a", "--session", session["session_id"],
                     "--summary", "Child work unit started")
        escaped = self.failure(self.a, "session-checkout", "PT-0001", "--holder", "writer-a",
                               "--worker", "subagent-b", "--tasks", "TK-9999")
        self.assertIn("escape parent scope", escaped["message"])
        filename = "writer-pt-0001.txt"
        (self.a / filename).write_text("parent writer integration\n", encoding="utf-8")
        git(self.a, "add", filename)
        git(self.a, "commit", "-qm", "parent writer work")
        blocked = self.failure(self.a, "check-in", "PT-0001", "--agent", "writer-a",
                               "--evidence", "evidence/review.md")
        self.assertIn("active work sessions", blocked["message"])
        git(self.child, "fetch", "-q", "origin")
        git(self.child, "switch", "-qc", "work/child-one", "origin/main")
        (self.child / "child.txt").write_text("real child revision\n", encoding="utf-8")
        git(self.child, "add", "child.txt")
        git(self.child, "commit", "-qm", "complete assigned work unit")
        child_sha = git(self.child, "rev-parse", "HEAD").stdout.strip()
        self.command(self.child, "session-check-in", "PT-0001", "--holder", "writer-a",
                     "--worker", "subagent-a", "--session", session["session_id"],
                     "--claim", parent_claim, "--summary", "Assigned child unit committed",
                     "--evidence", "evidence/review.md", "--push")
        traced = self.command(self.a, "session-status", "PT-0001", "--worker", "subagent-a")
        self.assertEqual(traced["sessions"][0]["state"], "completed")
        self.assertEqual(traced["sessions"][0]["commit"], child_sha)
        git(self.a, "fetch", "-q", "origin")
        git(self.a, "merge", "--no-edit", "origin/main")
        git(self.a, "merge", "--no-edit", "origin/work/child-one")
        submitted = self.write_and_checkin(self.a, "PT-0001", "writer-a")
        merge = self.merge_work(submitted["branch"])
        self.assertEqual(merge, submitted["commit"])
        for commit in (b["commit"], child_sha):
            self.assertEqual(git(self.reviewer, "merge-base", "--is-ancestor", commit, merge).returncode, 0)
        rejected = self.failure(self.reviewer, "accept", "PT-0001", "--agent", "subagent-a",
                                "--note", "evidence/review.md")
        self.assertIn("participated", rejected["message"])
        self.command(self.reviewer, "accept", "PT-0001", "--agent", "independent-reviewer",
                     "--note", "evidence/review.md")
        final = self.command(self.b, "status")["status"]
        # A slice is never claimed: its state is derived from its partitions.
        self.assertEqual(final["slices"]["SL-0001"]["state"], "accepted")
        self.assertEqual(final["partitions"]["PT-0001"]["sessions"][session["session_id"]]["state"],
                         "completed")
        landed = git(self.reviewer, "rev-parse", "origin/main").stdout.strip()
        for pt, commit in (("PT-0002", b["commit"]), ("PT-0001", merge)):
            self.assertEqual(git(self.reviewer, "merge-base", "--is-ancestor", commit,
                                 landed).returncode, 0, pt)
        board = git(self.reviewer, "show", "refs/claims/ledger:PARTITIONS.md").stdout
        self.assertIn("Last activity (UTC)", board)
        self.assertEqual(self.raw(self.reviewer, ".devgate/scripts/slice_ledger.py", "check").returncode, 0)
        self.assertEqual(self.raw(self.reviewer, ".devgate/scripts/slice_partitions.py", "check").returncode, 0)
        missing = self.failure(self.a, "status", "PT-9999")
        self.assertIn("no partition PT-9999", missing["message"])
        self.assertNotIn("Traceback", missing["message"])
        self.assertEqual(self.command(self.a, "next")["claimable"], [])

    def test_status_before_partition_metadata_was_published(self):
        """collab-status-01 rejects a missing partition catalog."""
        git(self.a, "rm", "openspec/slices/partitions.jsonl")
        git(self.a, "commit", "-qm", "fixture without published partition metadata")
        git(self.a, "push", "-q", "origin", "main")
        for operation in ("next", "status"):
            result = self.failure(self.b, operation)
            self.assertIn("no partition scopes published", result["message"])

    def publish_report_dependency(self, blocked_on):
        catalog = self.a / "openspec/slices/partitions.jsonl"
        partitions = [json.loads(line) for line in catalog.read_text().splitlines()]
        report = next(row for row in partitions if row["id"] == "PT-0002")
        report["depends_on"] = ["PT-0001"]
        report["blocked_on"] = blocked_on
        catalog.write_text("".join(json.dumps(row) + "\n" for row in partitions), encoding="utf-8")
        git(self.a, "add", catalog)
        git(self.a, "commit", "-qm", "declare report dependency and checkout holds")
        git(self.a, "push", "-q", "origin", "main")

    def test_checkout_allows_a_proposed_coordination_dependency(self):
        self.publish_report_dependency(blocked_on=[])
        self.checkout(self.b, "PT-0002", "report-writer")
        self.checkout(self.a, "PT-0001", "core-writer")

    def test_checkout_refuses_a_named_hold_without_claiming(self):
        reason = "BLOCKER-REVIEW-REQUIRED"
        self.publish_report_dependency(blocked_on=[reason])
        ledger = git(self.origin, "rev-parse", "refs/claims/ledger").stdout
        branches = git(self.b, "for-each-ref", "refs/heads").stdout
        refusal = self.failure(self.b, "checkout", "PT-0002", "--agent", "report-writer")
        self.assertIn(reason, refusal["message"])
        self.assertEqual(git(self.origin, "rev-parse", "refs/claims/ledger").stdout, ledger)
        self.assertEqual(git(self.b, "for-each-ref", "refs/heads").stdout, branches)

    def test_a_caller_chooses_a_branch_slug(self):
        before = git(self.a, "for-each-ref", "refs/heads").stdout
        ledger = git(self.origin, "rev-parse", "refs/claims/ledger").stdout
        result = self.failure(self.a, "checkout", "PT-0001", "--agent", "writer-a", "--slug", "custom")
        self.assertIn("--slug", result["message"])
        self.assertEqual(git(self.a, "for-each-ref", "refs/heads").stdout, before)
        self.assertEqual(git(self.origin, "rev-parse", "refs/claims/ledger").stdout, ledger)

    def test_session_ends_unfinished(self):
        """collab-sessions-01 preserves the abandonment reason without blocking handoff."""
        unit = "PT-0001"
        claim = self.checkout(self.a, unit, "writer-a")
        task = self.command(self.a, "status", unit)["status"]["task_ids"][0]
        worker = ("--holder", "writer-a", "--worker", "worker")
        session = self.command(self.a, "session-checkout", unit, *worker, "--tasks", task)["session"]
        git(self.child, "switch", "-qc", "work/unfinished")
        git(self.child, "commit", "--allow-empty", "-qm", "unfinished child revision")
        unfinished = git(self.child, "rev-parse", "HEAD").stdout.strip()
        git(self.child, "push", "-q", "origin", "work/unfinished")
        self.command(self.child, "session-checkpoint", unit, *worker, "--claim", claim,
                     "--session", session["session_id"], "--commit", unfinished,
                     "--summary", "Partial work")
        self.command(self.a, "session-release", unit, *worker, "--session", session["session_id"],
                     "--reason", "Work returned to the parent")
        row = self.command(self.b, "session-status", unit, "--session", session["session_id"])["sessions"][0]
        self.assertEqual((row["state"], row["reason"]), ("abandoned", "Work returned to the parent"))
        self.assertEqual(row["commit"], unfinished)
        submission = self.write_and_checkin(self.a, unit, "writer-a")
        self.assertEqual(submission["state"], "in_review")
        self.assertEqual(git(self.origin, "merge-base", "--is-ancestor", unfinished,
                             submission["commit"], check=False).returncode, 1)

    def test_acceptance_refuses_a_missing_completed_session(self):
        partition = "PT-0001"
        claim = self.checkout(self.a, partition, "writer-a")
        scope = self.command(self.a, "status", partition)["status"]
        session = self.command(self.a, "session-checkout", partition, "--holder", "writer-a",
                               "--worker", "worker", "--tasks", scope["task_ids"][0])["session"]
        sid = session["session_id"]
        git(self.child, "switch", "-qc", "work/child")
        git(self.child, "commit", "--allow-empty", "-qm", "child-only revision")
        self.command(self.child, "session-check-in", partition, "--holder", "writer-a",
                     "--worker", "worker", "--session", sid, "--claim", claim, "--push",
                     "--summary", "Child work finished", "--evidence", "evidence/review.md")
        # Exercise the independent acceptance boundary even if a faulty writer
        # published a submit event that bypassed its normal check-in guard.
        landing = git(self.a, "rev-parse", "origin/main").stdout.strip()
        self.append_event("partitions", partition, {
            "type": "submit", "partition": partition, "slice": partition, "agent": "writer-a",
            "claim": claim, "commit": landing, "evidence": ["evidence/review.md"]})
        before = git(self.origin, "rev-parse", "refs/claims/ledger").stdout.strip()
        result = self.failure(self.reviewer, "accept", partition, "--agent", "reviewer",
                              "--note", "evidence/review.md")
        self.assertIn("does not contain completed session commits", result["message"])
        self.assertIn(sid, result["message"])
        self.assertEqual(git(self.origin, "rev-parse", "refs/claims/ledger").stdout.strip(), before)

    def test_remote_moved_after_the_push(self):
        """collab-checkin-01 rejects a branch that moved before readback."""
        partition = "PT-0001"
        self.checkout(self.a, partition, "writer-a")
        git(self.a, "commit", "--allow-empty", "-qm", "advance the work branch")
        ref = "refs/heads/" + self.branches[partition]
        base = git(self.origin, "rev-parse", "main").stdout.strip()
        hook = self.origin / "hooks/post-receive"
        hook.write_text(f'#!/bin/sh\ngit update-ref {ref} {base}\n', encoding="utf-8")
        hook.chmod(0o755)
        before = git(self.origin, "rev-parse", "refs/claims/ledger").stdout.strip()
        result = self.failure(self.a, "check-in", partition, "--agent", "writer-a",
                              "--evidence", "evidence/review.md")
        self.assertIn("remote work branch verification failed", result["message"])
        self.assertEqual(git(self.origin, "rev-parse", ref).stdout.strip(), base)
        self.assertEqual(git(self.origin, "rev-parse", "refs/claims/ledger").stdout.strip(), before)

    def test_forged_accept_cannot_replace_submitted_revision(self):
        self.checkout(self.a, "PT-0001", "writer-a")
        submitted = self.write_and_checkin(self.a, "PT-0001", "writer-a")
        self.append_event("partitions", "PT-0001", {
            "type": "accept", "slice": "PT-0001", "partition": "PT-0001", "agent": "intruder",
            "commit": "0" * 40, "note": "evidence/review.md"})
        check = self.raw(self.a, ".devgate/scripts/slice_partitions.py", "check")
        self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
        self.assertIn("accepted commit differs from submitted commit", check.stderr)
        events = git(self.reviewer, "show", "refs/claims/ledger:partitions/PT-0001.jsonl").stdout
        self.assertEqual(json.loads(events.splitlines()[1])["commit"], submitted["commit"])

    def test_slice_level_lifecycle_is_refused(self):
        self.two_accepted()
        for operation, extra in (("integrate", []),
                                 ("check-in", ["--evidence", "evidence/review.md"])):
            result = self.command(self.a, operation, "SL-0001", "--agent", "writer-a",
                                  *extra, trusted=False)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

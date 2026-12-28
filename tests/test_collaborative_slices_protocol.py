"""Two-clone tests for partition claims against disposable local Git remotes.

No test touches the live protected ledger. Fixtures include genuine legacy
parent events, two-writer scopes, integration completion and adversarial
append-only event streams. Copies of the command-line tools under test are
committed to each fixture so extracted/piped commands resolve their sibling.
"""
import json
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART = str(ROOT / "scripts" / "slice_partitions.py")
LEDGER = str(ROOT / "scripts" / "slice_ledger.py")
REG = [
    {"id": "SL-0001", "alias": "A", "change": "pkg-a", "depends_on": []},
    {"id": "SL-0002", "alias": "B", "change": "pkg-b", "depends_on": []},
]
PARTS = [
    {"id": "PT-0001", "slice": "SL-0001", "change": "pkg-a",
     "requirements": ["pkg-a:r1"], "tasks": ["TK-0001"], "depends_on": [],
     "title": "scope one"},
    {"id": "PT-0002", "slice": "SL-0001", "change": "pkg-a",
     "requirements": ["pkg-a:r2"], "tasks": ["TK-0002"], "depends_on": [],
     "title": "scope two"},
    {"id": "PT-0003", "slice": "SL-0002", "change": "pkg-b",
     "requirements": ["pkg-b:r1"], "tasks": ["TK-0003"], "depends_on": [],
     "title": "scope three"},
]
DISPOS = [
    {"change": "pkg-a", "slice": "SL-0001", "disposition": "active", "note": "test"},
    {"change": "pkg-b", "slice": "SL-0002", "disposition": "record-only", "note": "test"},
]


def sh(cwd, *cmd, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          env=dict(os.environ, **(env or {})))


class PartitionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        sh(t, "git", "init", "-q", "--bare", "-b", "main", "origin.git")
        self.a, self.b = str(t / "a"), str(t / "b")
        sh(t, "git", "clone", "-q", "origin.git", "a")
        self.ident(self.a)
        sh(self.a, "git", "checkout", "-q", "-b", "main")
        sl = t / "a/openspec/slices"
        sl.mkdir(parents=True)
        for name, rows in (("registry", REG), ("partitions", PARTS), ("dispositions", DISPOS)):
            (sl / (name + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows))
        tasks, bindings = [], []
        for p in PARTS:
            for tk in p["tasks"]:
                tasks.append({"tk": tk, "change": p["change"], "task": None,
                              "section": p["title"], "checked": False,
                              "text_sha256": hashlib.sha256(tk.encode()).hexdigest(),
                              "summary": "fixture task"})
            for req in p["requirements"]:
                bindings.append({"requirement": req, "reqid": req.split(":")[-1],
                                 "change": p["change"], "title": "fixture requirement",
                                 "tasks": p["tasks"], "resolved": True,
                                 "binding": "traceability", "sources": {tk: "fixture-traceability" for tk in p["tasks"]},
                                 "spec_path": "fixture/spec.md",
                                 "spec_sha256": hashlib.sha256(req.encode()).hexdigest(),
                                 "partition": p["id"], "slice": p["slice"], "binding_complete": True})
        for name, rows in (("task-map", tasks), ("requirement-tasks", bindings)):
            (sl / (name + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows))
        (t / "a/note.md").write_text("PASS\n")
        scripts = t / "a/scripts"
        scripts.mkdir()
        for name in ("slice_ledger.py", "slice_partitions.py", "slice_bridge.py",
                     "slice_routing.py", "slice_partition_store.py", "slice_partition_replay.py",
                     "collaboration_view.py", "slice_sessions.py", "slice_session_state.py"):
            shutil.copy(ROOT / "scripts" / name, scripts / name)
        sh(self.a, "git", "add", ".")
        sh(self.a, "git", "commit", "-qm", "registry")
        sh(self.a, "git", "push", "-q", "origin", "main")
        sh(t, "git", "clone", "-q", "origin.git", "b")
        self.ident(self.b)
        self.ok(self.both(self.a, "init"))

    def tearDown(self):
        self.tmp.cleanup()

    def ident(self, d):
        sh(d, "git", "config", "user.name", "t")
        sh(d, "git", "config", "user.email", "t@example.invalid")

    def both(self, d, *args, env=None):
        return sh(d, sys.executable, PART, *args, env=env)

    def ledger(self, d, *args, env=None):
        return sh(d, sys.executable, LEDGER, *args, env=env)

    def ok(self, p):
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def push_a(self):
        self.ok(sh(self.a, "git", "add", "."))
        self.ok(sh(self.a, "git", "commit", "--allow-empty", "-qm", "work"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))

    def accept_partition(self, pt, writer, reviewer):
        self.ok(self.both(writer, "claim", pt, "--agent", "writer-" + pt))
        self.ok(self.both(writer, "submit", pt, "--agent", "writer-" + pt,
                          "--evidence", "note.md"))
        self.ok(self.both(reviewer, "accept", pt, "--agent", "reviewer-" + pt,
                          "--note", "note.md"))

    def complete_parent(self):
        self.accept_partition("PT-0001", self.a, self.b)
        self.accept_partition("PT-0002", self.b, self.a)
        self.ok(self.both(self.a, "integration", "SL-0001", "--agent", "lead"))
        self.ok(self.ledger(self.a, "submit", "SL-0001", "--agent", "lead",
                            "--evidence", "note.md"))
        self.ok(self.ledger(self.b, "accept", "SL-0001", "--agent", "reviewer",
                            "--note", "note.md"))

    def legacy_hold(self, agent="legacy"):
        """Create an actual v1 claim while this fixture has no partition map."""
        path = Path(self.a, "openspec/slices/partitions.jsonl")
        text = path.read_text()
        self.ok(sh(self.a, "git", "rm", "-q", "openspec/slices/partitions.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "before partition adoption"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        self.ok(self.ledger(self.a, "claim", "SL-0001", "--agent", agent))
        path.write_text(text)
        self.ok(sh(self.a, "git", "add", "openspec/slices/partitions.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "adopt partitions"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))

    def append_event(self, directory, key, event):
        """Append-only adversarial fixture: no force push or history mutation."""
        self.ok(sh(self.b, "git", "fetch", "-q", "origin"))
        self.ok(sh(self.b, "git", "checkout", "-q", "-B", "audit-holder",
                   "origin/slice-ledger"))
        path = Path(self.b, directory, key + ".jsonl")
        path.parent.mkdir(exist_ok=True)
        event.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        with path.open("a") as f:
            f.write(json.dumps(event) + "\n")
        self.ok(sh(self.b, "git", "add", str(path.relative_to(self.b))))
        self.ok(sh(self.b, "git", "commit", "-qm", "adversarial event"))
        self.ok(sh(self.b, "git", "push", "-q", "origin", "HEAD:slice-ledger"))

    def test_distinct_partitions_claim_concurrently(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.b, "claim", "PT-0002", "--agent", "two"))
        out = self.both(self.b, "status").stdout
        self.assertIn("PT-0001", out)
        self.assertIn("PT-0002", out)
        self.ok(self.both(self.b, "check"))

    def test_duplicate_holder_refused(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.assertEqual(self.both(self.b, "claim", "PT-0001", "--agent", "two").returncode, 10)
        self.ok(self.both(self.b, "check"))

    def test_release_returns_proposed(self):
        out = self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        cid = out.stdout.rsplit(" ", 1)[-1].rstrip(")\n")
        env = Path(self.a, ".git/slice-claims/PT-0001.env").read_text()
        self.assertIn("PARTITION_ID=PT-0001", env)
        self.assertIn("SLICE_ID=SL-0001", env)
        self.assertIn("SLICE_CLAIM=" + cid, env)
        self.ok(self.both(self.a, "release", "PT-0001", "--agent", "one", "--reason", "stop"))
        self.assertIn("PT-0001 scope one proposed",
                      self.both(self.b, "status", "PT-0001").stdout)

    def test_accept_requires_other_agent_and_pushed_evidence(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.a, "submit", "PT-0001", "--agent", "one",
                          "--evidence", "note.md"))
        self.assertEqual(self.both(self.a, "accept", "PT-0001", "--agent", "one",
                                   "--note", "note.md").returncode, 1)
        self.ok(self.both(self.b, "accept", "PT-0001", "--agent", "rev", "--note", "note.md"))
        self.ok(self.both(self.b, "check"))

    def test_accept_pins_submitted_commit_not_reviewer_head(self):
        self.push_a()
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.a, "submit", "PT-0001", "--agent", "one",
                          "--evidence", "note.md"))
        submitted = self.ok(sh(self.a, "git", "rev-parse", "HEAD")).stdout.strip()
        self.ok(sh(self.b, "git", "commit", "--allow-empty", "-qm", "unrelated local review head"))
        reviewer_head = self.ok(sh(self.b, "git", "rev-parse", "HEAD")).stdout.strip()
        self.assertNotEqual(submitted, reviewer_head)
        self.assertEqual(self.both(self.b, "accept", "PT-0001", "--agent", "rev",
                                   "--note", "note.md", "--commit", reviewer_head).returncode, 1)
        self.ok(self.both(self.b, "accept", "PT-0001", "--agent", "rev", "--note", "note.md"))
        lines = self.ok(sh(self.b, "git", "show",
                           "origin/slice-ledger:partitions/PT-0001.jsonl")).stdout.splitlines()
        accepted = json.loads(lines[-1])
        self.assertEqual(accepted["commit"], submitted)
        self.ok(self.both(self.b, "check"))

    def test_parent_integration_completes_and_updates_boards(self):
        self.accept_partition("PT-0001", self.a, self.b)
        self.assertEqual(self.both(self.a, "integration", "SL-0001", "--agent", "lead").returncode, 11)
        self.accept_partition("PT-0002", self.b, self.a)
        self.ok(self.both(self.a, "integration", "SL-0001", "--agent", "lead"))
        handle = Path(self.a, ".git/slice-claims/SL-0001").read_text().strip()
        self.assertRegex(handle, r"^[0-9a-f]{12}$")
        self.ok(self.ledger(self.a, "submit", "SL-0001", "--agent", "lead",
                            "--evidence", "note.md"))
        self.ok(self.ledger(self.b, "accept", "SL-0001", "--agent", "reviewer",
                            "--note", "note.md"))
        board = self.ok(sh(self.b, "git", "show", "origin/slice-ledger:BOARD.md")).stdout
        self.assertRegex(board, r"SL-0001\s+\| A\s+\| accepted")
        self.assertIn("PT-0001", sh(self.b, "git", "show",
                                    "origin/slice-ledger:PARTITIONS.md").stdout)
        self.ok(self.both(self.b, "check"))
        self.assertEqual(self.both(self.a, "claim", "PT-0002", "--agent", "late").returncode, 10)
        self.assertNotIn("PT-0002", self.both(self.a, "next").stdout)
        self.assertEqual(self.both(self.a, "integration", "SL-0001", "--agent", "late").returncode, 10)

    def test_legacy_held_parent_refuses_partition_claim(self):
        self.legacy_hold()
        self.assertEqual(self.both(self.b, "claim", "PT-0001", "--agent", "two").returncode, 10)
        self.ok(self.both(self.b, "check"))

    def test_legacy_events_still_replay(self):
        self.legacy_hold("one")
        self.ok(self.ledger(self.a, "submit", "SL-0001", "--agent", "one",
                            "--evidence", "note.md"))
        self.ok(self.ledger(self.b, "accept", "SL-0001", "--agent", "rev", "--note", "note.md"))
        self.ok(self.both(self.b, "check"))
        self.assertEqual(self.both(self.b, "claim", "PT-0001", "--agent", "late").returncode, 10)

    def test_check_catches_rewritten_partition_history(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.append_event("partitions", "PT-0001", {
            "type": "accept", "slice": "PT-0001", "partition": "PT-0001", "agent": "x",
            "note": "note.md", "commit": "HEAD"})
        self.assertEqual(self.both(self.a, "check").returncode, 1)

    def test_unknown_partition_status_is_a_clean_refusal(self):
        result = self.both(self.b, "status", "PT-9999", "--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("no partition PT-9999", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_non_active_package_not_offered(self):
        out = self.ok(self.both(self.b, "next")).stdout
        self.assertIn("PT-0001", out)
        self.assertNotIn("PT-0003", out)

    def test_unknown_dependency_is_reported_not_a_traceback(self):
        path = Path(self.a, "openspec/slices/partitions.jsonl")
        rows = [json.loads(l) for l in path.read_text().splitlines()]
        rows[0]["depends_on"] = ["PT-9999"]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.ok(sh(self.a, "git", "add", "openspec/slices/partitions.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "bad dependency fixture"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        for args in (("next",), ("board",), ("claim", "PT-0001", "--agent", "one")):
            p = self.both(self.b, *args)
            self.assertNotIn("KeyError", p.stderr)
        self.assertEqual(self.both(self.b, "claim", "PT-0001", "--agent", "one").returncode, 11)
        self.assertIn("unknown partition PT-9999", self.both(self.b, "check").stderr)

    def test_hand_pushed_partition_under_held_parent_fails_check(self):
        self.legacy_hold()
        self.append_event("partitions", "PT-0001", {
            "type": "claim", "slice": "PT-0001", "partition": "PT-0001",
            "agent": "intruder", "claim": "aaaaaaaaaaaa"})
        p = self.both(self.a, "check")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("claimed while ineligible", p.stderr)

    def test_hand_pushed_premature_integration_fails_check(self):
        self.accept_partition("PT-0001", self.a, self.b)
        self.append_event("events", "SL-0001", {
            "type": "claim", "slice": "SL-0001", "agent": "intruder",
            "claim": "aaaaaaaaaaaa", "workflow": "partitioned", "job": "integration"})
        p = self.both(self.a, "check")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("before every partition accepted", p.stderr)

    def test_v1_routes_partition_claim_and_lifecycle(self):
        self.ok(self.ledger(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(self.ledger(self.a, "heartbeat", "PT-0001", "--agent", "one"))
        self.ok(self.ledger(self.a, "submit", "PT-0001", "--agent", "one",
                            "--evidence", "note.md"))
        self.ok(self.ledger(self.b, "accept", "PT-0001", "--agent", "two", "--note", "note.md"))
        alias = self.ledger(self.b, "claim", "A", "--agent", "bypass")
        self.assertEqual(alias.returncode, 11, alias.stdout + alias.stderr)
        self.ok(self.both(self.b, "check"))

    def test_v1_run_inherits_partition_environment_and_submits(self):
        p = self.ledger(self.a, "run", "PT-0001", "--agent", "one", "--job", "fixture",
                        "--evidence", "note.md", "--on-success", "submit", "--",
                        sys.executable, "-c",
                        "import os; assert os.environ['PARTITION_ID'] == 'PT-0001'; "
                        "assert os.environ['SLICE_ID'] == 'SL-0001'")
        self.ok(p)
        self.assertIn('"state": "in_review"', self.both(self.b, "status").stdout)

    def test_piped_v2_and_raw_v1_next_find_the_helper(self):
        # Use the exact documented stdin form; no temporary sibling exists here.
        p = subprocess.run([sys.executable, "-", "board"], cwd=self.a,
                           input=Path(PART).read_text(), capture_output=True, text=True)
        self.ok(p)
        self.assertIn("PT-0001", p.stdout)
        out = self.ok(self.ledger(self.a, "next")).stdout
        self.assertIn("PT-0001", out)
        self.assertNotIn("PT-0003", out)
        out = self.ok(subprocess.run(
            [sys.executable, str(ROOT / "scripts/slice_status.py")], cwd=self.a,
            capture_output=True, text=True)).stdout
        self.assertIn("PT-0001", out)
        self.assertIn("SL-0001", out)

    def test_complete_parent_fixture_covers_final_state(self):
        self.complete_parent()
        self.assertIn("SL-0001 A accepted", self.ledger(self.a, "status", "SL-0001").stdout)
        self.assertIn("slice-partitions OK", self.both(self.a, "check").stdout)
    def test_unrelated_main_commit_does_not_invalidate_claim(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        before = self.ok(sh(self.a, "git", "rev-parse", "origin/main")).stdout.strip()
        self.ok(sh(self.a, "git", "commit", "--allow-empty", "-qm", "unrelated"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        self.ok(self.both(self.a, "heartbeat", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.a, "check"))
        event = json.loads(self.ok(sh(self.a, "git", "show",
                                      "origin/slice-ledger:partitions/PT-0001.jsonl")).stdout.splitlines()[0])
        self.assertEqual(event["scope_commit"], before)
        self.assertRegex(event["scope_sha256"], r"^[0-9a-f]{64}$")

    def test_scope_change_blocks_until_release_and_revalidation(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        original = json.loads(self.ok(sh(self.a, "git", "show",
                                         "origin/slice-ledger:partitions/PT-0001.jsonl")).stdout.splitlines()[0])
        path = Path(self.a, "openspec/slices/task-map.jsonl")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        rows[0]["text_sha256"] = "0" * 64
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.ok(sh(self.a, "git", "add", "openspec/slices/task-map.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "scope change fixture"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        heartbeat = self.both(self.a, "heartbeat", "PT-0001", "--agent", "one")
        self.assertEqual(heartbeat.returncode, 1, heartbeat.stdout + heartbeat.stderr)
        self.assertIn("scope changed", heartbeat.stderr)
        self.assertEqual(self.both(self.a, "accept", "PT-0001", "--agent", "two",
                                   "--note", "note.md").returncode, 1)
        self.assertIn("claimed scope changed", self.both(self.a, "check").stderr)
        self.ok(self.both(self.a, "release", "PT-0001", "--agent", "one", "--reason", "scope changed"))
        self.ok(self.both(self.a, "check"))
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        fresh = json.loads(self.ok(sh(self.a, "git", "show",
                                      "origin/slice-ledger:partitions/PT-0001.jsonl")).stdout.splitlines()[-1])
        self.assertNotEqual(fresh["scope_sha256"], original["scope_sha256"])
        self.ok(self.both(self.a, "check"))

    def test_named_scope_blocker_is_visible_and_not_claimable(self):
        path = Path(self.a, "openspec/slices/partitions.jsonl")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        rows[0]["blocked_on"] = ["BLOCKER-TEST-SCOPE"]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.ok(sh(self.a, "git", "add", "openspec/slices/partitions.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "blocked fixture"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        self.assertEqual(self.both(self.b, "claim", "PT-0001", "--agent", "two").returncode, 11)
        self.assertNotIn("PT-0001", self.both(self.b, "next").stdout)
        self.assertIn("BLOCKER-TEST-SCOPE", self.both(self.b, "board").stdout)


if __name__ == "__main__":
    unittest.main()

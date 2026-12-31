"""Two-clone tests for partition claims against disposable local Git remotes.

No test touches the live protected ledger. Fixtures include genuine legacy
parent events, two-writer scopes, derived slice state and adversarial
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

    def append_event(self, directory, key, event):
        """Append-only adversarial fixture: no force push or history mutation."""
        self.ok(sh(self.b, "git", "fetch", "-q", "origin",
                   "+refs/claims/ledger:refs/claims/ledger"))
        self.ok(sh(self.b, "git", "checkout", "-q", "-B", "audit-holder",
                   "refs/claims/ledger"))
        path = Path(self.b, directory, key + ".jsonl")
        path.parent.mkdir(exist_ok=True)
        event.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        with path.open("a") as f:
            f.write(json.dumps(event) + "\n")
        self.ok(sh(self.b, "git", "add", str(path.relative_to(self.b))))
        self.ok(sh(self.b, "git", "commit", "-qm", "adversarial event"))
        self.ok(sh(self.b, "git", "push", "-q", "origin", "HEAD:refs/claims/ledger"))

    def test_distinct_partitions_claim_concurrently(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.b, "claim", "PT-0002", "--agent", "two"))
        out = self.both(self.b, "status").stdout
        self.assertIn("PT-0001", out)
        self.assertIn("PT-0002", out)
        self.ok(self.both(self.b, "check"))

    def test_duplicate_holder_refused(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        # A second writer checks out a held partition.
        refusal = self.both(self.b, "claim", "PT-0001", "--agent", "two")
        self.assertEqual(refusal.returncode, 10)
        self.assertIn("claimed by one", refusal.stderr)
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

    def test_another_agent_cannot_release_a_fresh_claim(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        refused = self.both(self.b, "release", "PT-0001", "--agent", "two",
                            "--reason", "not yours")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("not yours and not stale", refused.stderr)

    def test_lead_override_releases_a_fresh_claim_and_records_it(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.b, "release", "PT-0001", "--agent", "two",
                          "--override", "--reason", "lead override"))
        self.assertIn("PT-0001 scope one proposed",
                      self.both(self.b, "status", "PT-0001").stdout)
        self.ok(sh(self.b, "git", "fetch", "-q", "origin",
                   "+refs/claims/ledger:refs/claims/ledger"))
        event = json.loads(sh(self.b, "git", "show",
                              "refs/claims/ledger:partitions/PT-0001.jsonl").stdout.splitlines()[-1])
        self.assertTrue(event["override"])
        self.assertEqual(event["reason"], "lead override")
        self.assertEqual(event["agent"], "two")

    def test_a_claim_is_stale_after_24_hours(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        first = json.loads(sh(self.a, "git", "show",
                              "refs/claims/ledger:partitions/PT-0001.jsonl").stdout.splitlines()[0])
        old = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 25 * 3600))
        self.append_event("partitions", "PT-0001", {
            "type": "heartbeat", "slice": "PT-0001", "partition": "PT-0001",
            "agent": "one", "claim": first["claim"], "ts": old,
        })
        self.ok(self.both(self.b, "release", "PT-0001", "--agent", "two",
                          "--reason", "stale after 24 hours"))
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
        """A reviewer accepts with a different HEAD from the submitted revision."""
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
                           "refs/claims/ledger:partitions/PT-0001.jsonl")).stdout.splitlines()
        accepted = json.loads(lines[-1])
        self.assertEqual(accepted["commit"], submitted)
        self.ok(self.both(self.b, "check"))

    def test_slice_state_is_derived_when_every_partition_is_accepted(self):
        """collab-derived-01 records the accepted parent on the last partition event."""
        self.accept_partition("PT-0001", self.a, self.b)
        self.accept_partition("PT-0002", self.b, self.a)
        self.ok(sh(self.b, "git", "fetch", "-q", "origin",
                   "+refs/claims/ledger:refs/claims/ledger"))
        board = self.ok(sh(self.b, "git", "show", "refs/claims/ledger:BOARD.md")).stdout
        self.assertRegex(board, r"SL-0001\s+\| A\s+\| accepted")
        self.assertIn("PT-0001", sh(self.b, "git", "show",
                                    "refs/claims/ledger:PARTITIONS.md").stdout)
        self.ok(self.both(self.b, "check"))
        self.assertEqual(self.both(self.a, "claim", "PT-0002", "--agent", "late").returncode, 10)
        self.assertNotIn("PT-0002", self.both(self.a, "next").stdout)

    def test_legacy_events_replay_without_blocking_partition_claims(self):
        self.append_event("events", "SL-0001", {
            "type": "claim", "slice": "SL-0001", "agent": "legacy", "claim": "aaaaaaaaaaaa"})
        self.ok(self.both(self.b, "check"))
        self.ok(self.both(self.b, "claim", "PT-0001", "--agent", "new"))
        self.ok(self.both(self.b, "check"))

    def archive_accepted_slice(self, sid):
        """Append the slice-level events a slice accepted before partitions existed."""
        commit = sh(self.b, "git", "rev-parse", "origin/main").stdout.strip()
        for event in (
                {"type": "claim", "slice": sid, "agent": "legacy-holder", "claim": "bbbbbbbbbbbb"},
                {"type": "submit", "slice": sid, "agent": "legacy-holder", "claim": "bbbbbbbbbbbb",
                 "commit": commit, "evidence": ["note.md"]},
                {"type": "accept", "slice": sid, "agent": "legacy-reviewer", "claim": "bbbbbbbbbbbb",
                 "commit": commit, "note": "note.md"}):
            self.append_event("events", sid, event)

    def test_a_slice_accepted_by_archived_events_stays_accepted_and_satisfies_a_dependency(self):
        path = Path(self.a, "openspec/slices/registry.jsonl")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        rows[1]["depends_on"] = ["SL-0001"]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        path = Path(self.a, "openspec/slices/dispositions.jsonl")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        rows[1]["disposition"] = "active"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.push_a()
        self.ok(sh(self.b, "git", "fetch", "-q", "origin"))
        # depends_on is route metadata, not a claim gate.
        self.ok(self.both(self.b, "claim", "PT-0003", "--agent", "early"))

        self.archive_accepted_slice("SL-0001")
        self.ok(sh(self.b, "git", "fetch", "-q", "origin", "+refs/claims/ledger:refs/claims/ledger"))
        board = self.ok(self.ledger(self.b, "board")).stdout
        self.assertRegex(board, r"SL-0001\s+\| A\s+\| accepted")
        self.assertRegex(board, r"SL-0002\s+\| B\s+\| proposed")
        self.ok(self.both(self.b, "release", "PT-0003", "--agent", "early",
                          "--reason", "dependency metadata is not a claim gate"))
        self.ok(self.both(self.b, "claim", "PT-0003", "--agent", "late"))
        self.ok(self.both(self.b, "check"))

    def test_a_missing_claim_ref_does_not_leave_the_branches_stale(self):
        # Clone before the branch moves, so a fetch that skipped the branches
        # would leave the clone's origin/main behind.
        c = str(Path(self.a).parent / "c")
        self.ok(sh(Path(self.a).parent, "git", "clone", "-q", "origin.git", "c"))
        self.ident(c)
        self.push_a()
        self.ok(sh(self.a, "git", "push", "-q", "origin", "--delete", "refs/claims/ledger"))
        result = self.ledger(c, "board")
        self.assertEqual(result.returncode, 12, result.stdout + result.stderr)
        self.assertIn("claim ref", result.stderr)
        self.assertEqual(sh(c, "git", "rev-parse", "origin/main").stdout.strip(),
                         sh(self.a, "git", "rev-parse", "HEAD").stdout.strip())

    def test_a_consumer_migrates_a_slice_ledger_branch(self):
        # Recreate the documented migration using real persisted claim history.
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "holder"))
        path = "refs/claims/ledger"
        sha = self.ok(sh(self.a, "git", "rev-parse", path)).stdout.strip()
        self.ok(sh(self.a, "git", "push", "origin", sha + ":refs/heads/slice-ledger", ":" + path))
        self.ok(sh(self.b, "git", "fetch", "origin", "refs/heads/slice-ledger:refs/heads/slice-ledger"))
        self.ok(sh(self.b, "git", "update-ref", path, "refs/heads/slice-ledger"))
        self.ok(sh(self.b, "git", "push", "origin", path + ":" + path))
        self.ok(sh(self.b, "git", "push", "origin", ":refs/heads/slice-ledger"))
        self.assertEqual(self.ok(sh(self.a, "git", "ls-remote", "origin", path)).stdout.split()[0], sha)
        self.assertIn("by holder", self.ok(self.both(self.a, "status", "PT-0001")).stdout)

    def test_a_push_on_a_stale_tip_is_rejected_and_claims_nothing(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(sh(self.b, "git", "fetch", "-q", "origin", "+refs/claims/ledger:refs/claims/ledger"))
        old = sh(self.b, "git", "rev-parse", "refs/claims/ledger").stdout.strip()
        self.ok(self.both(self.a, "claim", "PT-0002", "--agent", "one"))
        tree = sh(self.b, "git", "rev-parse", old + "^{tree}").stdout.strip()
        late = sh(self.b, "git", "commit-tree", tree, "-p", old, "-m", "built on a stale tip").stdout.strip()
        result = sh(self.b, "git", "push", "-q", "origin", late + ":refs/claims/ledger")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("rejected", result.stderr)
        self.assertEqual(sh(self.b, "git", "ls-remote", "origin", "refs/claims/ledger").stdout.split()[0],
                         sh(self.a, "git", "ls-remote", "origin", "refs/claims/ledger").stdout.split()[0])
        self.assertIn("PT-0002", self.ok(self.both(self.a, "status")).stdout)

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

    def test_dependent_partitions_are_claimable_in_either_order(self):
        path = Path(self.a, "openspec/slices/partitions.jsonl")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        rows[1]["depends_on"] = ["PT-0001"]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.ok(sh(self.a, "git", "add", "openspec/slices/partitions.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "dependency metadata fixture"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        self.ok(self.both(self.b, "claim", "PT-0002", "--agent", "two"))
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))

    def test_unknown_dependency_is_reported_not_a_traceback(self):
        path = Path(self.a, "openspec/slices/partitions.jsonl")
        rows = [json.loads(l) for l in path.read_text().splitlines()]
        rows[0]["depends_on"] = ["PT-9999"]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.ok(sh(self.a, "git", "add", "openspec/slices/partitions.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "bad dependency fixture"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        for args in (("next",), ("board",)):
            p = self.both(self.b, *args)
            self.assertNotIn("KeyError", p.stderr)
        self.ok(self.both(self.b, "claim", "PT-0001", "--agent", "one"))
        self.assertIn("unknown partition PT-9999", self.both(self.b, "check").stderr)

    def test_hand_pushed_partition_under_a_blocked_parent_fails_check(self):
        path = Path(self.a, "openspec/slices/registry.jsonl")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        rows[0]["blocked_on"] = ["BLOCKER-PARENT"]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.ok(sh(self.a, "git", "add", "openspec/slices/registry.jsonl"))
        self.ok(sh(self.a, "git", "commit", "-qm", "blocked parent fixture"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        self.append_event("partitions", "PT-0001", {
            "type": "claim", "slice": "PT-0001", "partition": "PT-0001",
            "agent": "intruder", "claim": "aaaaaaaaaaaa"})
        p = self.both(self.a, "check")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("claimed while ineligible", p.stderr)

    def test_partition_lifecycle_and_slice_alias_refusal(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.a, "heartbeat", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.a, "submit", "PT-0001", "--agent", "one",
                          "--evidence", "note.md"))
        self.ok(self.both(self.b, "accept", "PT-0001", "--agent", "two", "--note", "note.md"))
        alias = self.both(self.b, "claim", "A", "--agent", "bypass")
        self.assertEqual(alias.returncode, 2, alias.stdout + alias.stderr)
        self.ok(self.both(self.b, "check"))

    def test_slice_level_ids_are_refused_everywhere(self):
        for sub in ("claim", "submit", "release"):
            p = self.ledger(self.a, sub, "SL-0001", "--agent", "one")
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn('"state": "proposed"', self.both(self.b, "status").stdout)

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

    def test_derived_slice_status_and_gate_report(self):
        self.accept_partition("PT-0001", self.a, self.b)
        self.accept_partition("PT-0002", self.b, self.a)
        self.assertIn("SL-0001 A accepted", self.ledger(self.a, "status", "SL-0001").stdout)
        self.assertIn("gate-report: claim-ledger OK", self.both(self.a, "check").stdout)
    def test_unrelated_main_commit_does_not_invalidate_claim(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        before = self.ok(sh(self.a, "git", "rev-parse", "origin/main")).stdout.strip()
        self.ok(sh(self.a, "git", "commit", "--allow-empty", "-qm", "unrelated"))
        self.ok(sh(self.a, "git", "push", "-q", "origin", "main"))
        self.ok(self.both(self.a, "heartbeat", "PT-0001", "--agent", "one"))
        self.ok(self.both(self.a, "check"))
        event = json.loads(self.ok(sh(self.a, "git", "show",
                                      "refs/claims/ledger:partitions/PT-0001.jsonl")).stdout.splitlines()[0])
        self.assertEqual(event["scope_commit"], before)
        self.assertRegex(event["scope_sha256"], r"^[0-9a-f]{64}$")

    def test_scope_change_blocks_until_release_and_revalidation(self):
        self.ok(self.both(self.a, "claim", "PT-0001", "--agent", "one"))
        original = json.loads(self.ok(sh(self.a, "git", "show",
                                         "refs/claims/ledger:partitions/PT-0001.jsonl")).stdout.splitlines()[0])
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
                                      "refs/claims/ledger:partitions/PT-0001.jsonl")).stdout.splitlines()[-1])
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

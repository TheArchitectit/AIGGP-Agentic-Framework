# spec: gate-report-04, evc-08, rule-truth-02
"""The three gates that ignored `.guardrails/scope.json` (2026-12-13).

Reported by openmcp, RADCA and mc, each measured on a real tree:

  * `gate_report.py`'s tree subject hashed the whole root INCLUDING `target/`
    — 146,786 files / 88 GB on a Rust consumer, 2-10 minutes per gate against
    38 s without it (the local reproduction ran 2m25s for one `--subject-tree`
    report). A build artifact is not part of the tree a gate evaluated.
  * `evidence_claim_check.py` read build artifacts as source: 71+ "unevidenced
    markers" inside `target/`, i.e. findings about generated code.
  * `rules_check.py` spent its hard-coded 30 s `--list-checkers` budget before
    the checkers were listed (the scanner's query hashed the tree too: 2m37s
    on the same consumer), so it reported CANNOT VERIFY on a working scanner.

Each control drives the REAL code path and is red on drift: a revert to the
unscoped walk moves the subject count, and a revert of the query to
`--subject-tree` moves the report's evaluated-input count off the registry.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
PYTHON = sys.executable

sys.path.insert(0, str(SCRIPTS))
import gate_report  # noqa: E402


def make_tree(base: Path, files: dict[str, str], skip: list[str]) -> Path:
    """A fixture tree declaring its own scope contract."""
    for rel, text in files.items():
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    scope = base / ".guardrails"
    scope.mkdir(parents=True, exist_ok=True)
    (scope / "scope.json").write_text(
        json.dumps({"api_version": "devgate.scope/v1", "skip_dirs": skip}),
        encoding="utf-8")
    return base


def first_party_files(root: Path, skip: list[str]) -> list[str]:
    """Every fixture file the scope contract keeps (the assertion's baseline)."""
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in skip for part in rel.parts):
            continue
        out.append(rel.as_posix())
    return out


class TestTreeSubjectHonorsScope(unittest.TestCase):
    """gate-report-04: the subject is the tree the gate EVALUATED."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.skip = ["target", ".git"]
        make_tree(self.root, {
            "src/main.rs": "fn main() {}\n",
            "src/lib.rs": "pub fn a() {}\n",
            "Cargo.toml": "[package]\nname = 'demo'\n",
            "target/debug/build/out.rs": "// generated\n",
            "target/debug/deps/a.bin": "x" * 4096,
        }, skip=self.skip)

    def tearDown(self):
        self.tmp.cleanup()

    def test_subject_counts_only_first_party_files(self):
        digest, count = gate_report.subject_digest(self.root, True, [])
        self.assertEqual(count, len(first_party_files(self.root, self.skip)),
                         "the subject must be the scoped tree (src/ + "
                         "Cargo.toml + the scope contract), not the build "
                         "artifacts under target/")
        self.assertLessEqual(count, 4, f"unexpected subject size {count}")
        self.assertTrue(digest.startswith("sha256:"))

    def test_editing_a_build_artifact_does_not_move_the_subject(self):
        before, _ = gate_report.subject_digest(self.root, True, [])
        (self.root / "target/debug/build/out.rs").write_text(
            "// regenerated differently\n", encoding="utf-8")
        after, _ = gate_report.subject_digest(self.root, True, [])
        self.assertEqual(before, after,
                         "a build artifact is not the subject: editing it must "
                         "not change the commitment")

    def test_editing_source_does_move_the_subject(self):
        before, _ = gate_report.subject_digest(self.root, True, [])
        (self.root / "src/main.rs").write_text("fn main() { }\n", encoding="utf-8")
        after, _ = gate_report.subject_digest(self.root, True, [])
        self.assertNotEqual(before, after,
                            "the commitment must still detect a source edit — "
                            "otherwise the gate is scoped into uselessness")

    def test_scope_file_excludes_a_declared_directory(self):
        """The acceptance's second clause: a scope file that excludes a
        directory keeps that directory's content out of the verdict."""
        skip = ["generated", "target", ".git"]
        make_tree(self.root, {"generated/api.rs": "pub fn g() {}\n"}, skip=skip)
        _digest, count = gate_report.subject_digest(self.root, True, [])
        self.assertEqual(count, len(first_party_files(self.root, skip)),
                         "generated/ is declared out of scope and must not be "
                         "counted; target/ likewise")
        self.assertNotIn("generated", " ".join(
            p for p in first_party_files(self.root, skip)))

    def test_unreadable_scope_contract_is_not_green(self):
        """A tree whose scope contract is unusable reports zero evaluated
        inputs (the emptiness rule turns that into NOT_RUN), never a green
        pass over a tree nobody scoped."""
        (self.root / ".guardrails/scope.json").write_text("{not json", encoding="utf-8")
        digest, count = gate_report.subject_digest(self.root, True, [])
        self.assertEqual((digest, count), ("sha256:unavailable", 0))


class TestEvidenceClaimScanHonorsScope(unittest.TestCase):
    """evc-08: the marker scan reads first-party source, not build output."""

    def _run(self, root: Path):
        return subprocess.run(
            [PYTHON, str(SCRIPTS / "evidence_claim_check.py"), "--root", str(root)],
            capture_output=True, text=True)

    def test_build_artifact_markers_never_reach_the_verdict(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            make_tree(root, {
                # The consumer's shape: generated code carrying marker text.
                "target/debug/build/generated.rs": "// TODO: regenerate me\n",
                "target/debug/deps/x.rs": "/* FIXME: generated */\n",
                "src/lib.rs": "pub fn real() -> i32 { 1 }\n",
            }, skip=["target", ".git"])
            r = self._run(root)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            scanned = int(r.stdout.split("files scanned: ")[1].split()[0])
            self.assertEqual(scanned, len(first_party_files(root, ["target", ".git"])),
                             "only the first-party files are scanned")
            self.assertIn("unevidenced markers: 0", r.stdout)

    def test_a_real_marker_outside_scope_still_fails(self):
        """Scope must not mute the gate: the same marker in scope is a red."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            make_tree(root, {
                "target/debug/build/generated.rs": "// TODO: regenerate me\n",
                "src/lib.rs": "// TODO: implement\npub fn real() -> i32 { 1 }\n",
            }, skip=["target", ".git"])
            r = self._run(root)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("src/lib.rs", r.stdout)
            self.assertNotIn("target/", r.stdout)


class TestCheckerListingIsAQuery(unittest.TestCase):
    """rule-truth-02: `--list-checkers` evaluates the registry, not the tree."""

    def _run(self, env=None):
        return subprocess.run(
            ["node", str(SCRIPTS / "semantic-scan.mjs"), "--list-checkers"],
            capture_output=True, text=True, env=env)

    def test_stdout_is_the_json_payload_alone(self):
        r = self._run()
        self.assertEqual(r.returncode, 0, r.stderr)
        ids = json.loads(r.stdout)  # must parse as the payload, nothing else
        self.assertIn("SEMANTIC-001", ids)

    def test_the_report_counts_the_registry_not_the_tree(self):
        r = self._run()
        report = [l for l in r.stderr.splitlines() if l.startswith("gate-report: ")]
        self.assertTrue(report, "the query still reports through gate_report "
                                "(on stderr: stdout is the machine interface)")
        ids = json.loads(r.stdout)
        self.assertIn(f" {len(ids)} checked", report[0],
                      "a query's evaluated inputs are the checkers it "
                      "enumerated; counting the tree here is the defect")
        self.assertNotIn("subject-tree", report[0])
        self.assertIn("checker registry", report[0])

    def test_the_listing_completes_inside_the_gate_budget(self):
        import time
        start = time.monotonic()
        r = self._run()
        elapsed = time.monotonic() - start
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(elapsed, 30,
                        f"the listing took {elapsed:.1f}s — a --list-* query "
                        f"must not walk/hash the project tree")


class TestRulesCheckNamesTheRealCause(unittest.TestCase):
    """rule-truth-02: three failure causes, three messages — the old gate said
    'node or semantic-scan.mjs unavailable' for all of them."""

    def test_missing_node_is_named(self):
        env = dict(os.environ)
        env["PATH"] = "/nonexistent"  # no node, no python
        r = subprocess.run([PYTHON, str(SCRIPTS / "rules_check.py")],
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("CANNOT VERIFY", r.stdout)
        self.assertIn("node is not on PATH", r.stdout,
                      "the message must name the cause it actually hit")

    def test_registered_checkers_answers_a_pair(self):
        import rules_check
        checkers, why = rules_check.registered_checkers()
        self.assertIsInstance(checkers, list)
        self.assertEqual(why, "")
        self.assertIn("SEMANTIC-001", checkers)


if __name__ == "__main__":
    unittest.main()

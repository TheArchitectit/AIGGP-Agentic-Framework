# // spec: coh-assert-04, coh-assert-02, coh-eval-04
"""Repo-marker traceability tests, split out of test_hub_coherence.py when
that file crossed its 600-line hard limit (2026-09-26). Dual-runnable.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import evaluators


class TestTraceabilityMarkerScan(unittest.TestCase):
    """Repo-marker half of traceability_completeness (coh-assert-04,
    coh-eval-04): parameters.marker_scan consumes the repo's `// spec:`
    convention, mirroring scripts/spec_traceability.py."""

    PKG = {"normative_requirements": {
        "r1": {"testable": True, "assertion_ids": ["trace.coverage"]},
        "r2": {"testable": True, "assertion_ids": ["trace.coverage"]},
        "r3": {"testable": False},
    }}

    @staticmethod
    def _assertion():
        return {
            "id": "trace.coverage", "version": 1,
            "requirement_refs": ["r1"], "owner": "o", "requirement": "r",
            "subjects": [{"kind": "file", "path": "src/app.py"}],
            "evaluator": {"id": "devgate.builtin.traceability-completeness",
                          "digest": "sha256:" + "c" * 64},
            "parameters": {"marker_scan": True}, "severity": "medium",
            "dependencies": [], "finding_key": ["a", "l", "v"],
            "evidence": {"retention_days": 1},
        }

    def test_multi_id_marker_line_covers_all(self):
        # One comma-separated marker line claims both ids; the trailing
        # comment stays out of the captured ids.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "src").mkdir(parents=True)
            (subj / "src" / "app.py").write_text("// spec: r1, r2 -- why\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(fs, [])

    def test_unmarked_requirement_reported_with_distinct_key(self):
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "src").mkdir(parents=True)
            (subj / "src" / "app.py").write_text("// spec: r1\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(len(fs), 1)
            self.assertEqual(fs[0]["violation_class"], "unmarked-requirement")
            self.assertEqual(fs[0]["subject_locations"], ["r2"])
            self.assertIn("r2", fs[0]["finding_key"])

    def test_hash_marker_covers_per_gate_grammar(self):
        # The gate's documented convention is `(?://|#) spec:` — `#` alone so
        # Python/shell can carry markers (spec_traceability.py's H6 fix). The
        # evaluator claimed to mirror that grammar but matched `//` only, so a
        # repo covered by the gate read UNMARKED to the evaluator. Both forms
        # must mean the same thing — the divergence was silent either way.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "src").mkdir(parents=True)
            (subj / "src" / "app.py").write_text("# spec: r1\n# spec: r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(fs, [])

    def test_shell_and_zig_markers_cover(self):
        # Shell and Zig markers exercise the shared prefix grammar over their
        # own source extensions.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "scripts").mkdir(parents=True)
            (subj / "src").mkdir(parents=True)
            (subj / "scripts" / "ctl.sh").write_text("# spec: r1\n", encoding="utf-8")
            (subj / "src" / "main.zig").write_text("// spec: r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(fs, [])

    def test_uppercase_id_is_covered(self):
        # `add-gitlab-forge-support` writes requirement IDs as GLF-01..GLF-13
        # and marks them `// spec: GLF-..`. The evaluator's ID class was
        # lowercase-only, so the same drift the gate had (fixed in
        # scripts/lib/spec_discovery.py, v1.3.23) made covered requirements
        # read UNMARKED here — seven false findings for one change package.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "src").mkdir(parents=True)
            (subj / "src" / "app.py").write_text("// spec: GLF-01, GLF-02\n", encoding="utf-8")
            pkg = {"normative_requirements": {
                "GLF-01": {"testable": True, "assertion_ids": ["trace.coverage"]},
                "GLF-02": {"testable": True, "assertion_ids": ["trace.coverage"]},
            }}
            fs = evaluators.traceability_completeness(
                self._assertion(), pkg, str(subj))
            self.assertEqual(fs, [])

    def test_sql_and_tsx_markers_cover(self):
        # SQL and TSX markers exercise the shared prefix grammar over their
        # own source extensions.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "db").mkdir(parents=True)
            (subj / "web").mkdir(parents=True)
            (subj / "db" / "schema.sql").write_text("-- spec: r1\n", encoding="utf-8")
            (subj / "web" / "Router.tsx").write_text("// spec: r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(fs, [])

    def test_go_implementation_and_test_markers_cover(self):
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "src").mkdir(parents=True)
            (subj / "tests").mkdir(parents=True)
            (subj / "src" / "router.go").write_text(
                "package src\n// spec: r1\n", encoding="utf-8")
            (subj / "tests" / "router_test.go").write_text(
                "package tests\n// spec: r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(fs, [])

    def test_marker_grammar_is_in_lockstep_with_the_gate(self):
        """The evaluator duplicates the gate's marker grammar on purpose (the
        hub ships without scripts/), and the comment claiming they are "kept
        in lockstep" was wrong three times: prefix, extension list, and ID
        case. Pin the two to each other structurally so a fourth drift fails
        here instead of reading green."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "lib"))
        import spec_discovery  # noqa: E402

        samples = [
            "// spec: r1, r2 -- why",
            "# spec: GLF-01",
            "-- spec: sql-01",
            "// spec: r1_not",
            "// spec: r1 -- why r2",
            "# // spec: a-01, B-02",
        ]

        def ids(pattern, id_re, text):
            return {m for group in pattern.findall(text)
                    for m in id_re.findall(group)}

        for text in samples:
            self.assertEqual(
                ids(spec_discovery.MARKER, spec_discovery.ID, text),
                ids(evaluators.MARKER_RE, evaluators.MARKER_ID_RE, text),
                f"marker grammars disagree on {text!r}",
            )
        self.assertEqual(evaluators.MARKER_EXTS, spec_discovery.SCAN_EXTS)
        self.assertEqual(evaluators.MARKER_SKIP, spec_discovery.SCAN_SKIP)

    def test_trailing_prose_cannot_fake_coverage(self):
        # The id grammar is comma-anchored: `-- why r2` after the marker
        # must not be read as covering r2.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "src").mkdir(parents=True)
            (subj / "src" / "app.py").write_text("// spec: r1 -- why r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual([f["subject_locations"][0] for f in fs], ["r2"])

    def test_skip_dirs_do_not_cover(self):
        # node_modules/.git/etc. are skipped: a marker only in vendored
        # code does not count (same convention as spec_traceability.py).
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            (subj / "node_modules").mkdir(parents=True)
            (subj / "node_modules" / "dep.py").write_text("// spec: r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            # r2's only marker sits in a skipped dir, so both ids are
            # reported unmarked — vendored coverage does not count.
            self.assertEqual(sorted(f["subject_locations"][0] for f in fs),
                             ["r1", "r2"])

    def test_claude_worktree_copy_does_not_cover(self):
        """Dedicated behavior test for the `.claude` skip (not list equality).

        A developer checkout carries untracked agent worktrees under
        `.claude/worktrees/<agent>/`, each a full copy of the tree. Their
        markers are not implementation sources and must not cover a
        requirement.
        """
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            copy = subj / ".claude" / "worktrees" / "agent" / "src"
            copy.mkdir(parents=True)
            (copy / "app.py").write_text("// spec: r1, r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(sorted(f["subject_locations"][0] for f in fs),
                             ["r1", "r2"])

    def test_worktree_rooted_scan_finds_markers(self):
        """A root INSIDE an agent worktree still scans its own tree.

        Matching skip names against absolute parts skipped every file when
        the subject root itself lived under `.claude/worktrees/...`; the
        scan found zero markers and reported every requirement unmarked.
        Relative parts make the root's own ancestors out of scope.
        """
        with tempfile.TemporaryDirectory() as td:
            subj = (Path(td) / ".claude" / "worktrees" / "agent" / "subject")
            (subj / "src").mkdir(parents=True)
            (subj / "src" / "app.py").write_text(
                "// spec: r1, r2\n", encoding="utf-8")
            fs = evaluators.traceability_completeness(
                self._assertion(), dict(self.PKG), str(subj))
            self.assertEqual(fs, [])

    def test_off_by_default(self):
        a = self._assertion()
        a["parameters"] = {}
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            subj.mkdir()
            fs = evaluators.traceability_completeness(a, dict(self.PKG), str(subj))
            self.assertEqual(fs, [])

    def test_missing_subject_root_unresolved(self):
        # A missing tree would report every requirement unmarked; that is
        # an unresolvable input (coh-assert-02), never a violation.
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(evaluators.Unresolved) as c:
                evaluators.traceability_completeness(
                    self._assertion(), dict(self.PKG), str(Path(td) / "nope"))
            self.assertIn("subject-root-missing", str(c.exception))


if __name__ == "__main__":
    unittest.main()

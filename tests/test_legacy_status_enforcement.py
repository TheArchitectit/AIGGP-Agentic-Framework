#!/usr/bin/env python3
"""Enforcement and provenance controls for the historical `open` seal.

Split from `tests/test_legacy_status_seal.py` (the 600-line test cap). These
tests prove the other half of base-open-01 — a sealed row is READ AS active and
its pattern still blocks — and the base-open-02 provenance refusals, including
the end-to-end CLI on a disposable consumer.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
for _p in (SCRIPTS, SCRIPTS / "lib", Path(__file__).resolve().parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import gate_overlay  # noqa: E402
import legacy_provenance  # noqa: E402
import legacy_status  # noqa: E402
from failure_registry_check import check  # noqa: E402
from legacy_seal_fixture import (  # noqa: E402
    Consumer, GIT_ENV, LEGACY_PATTERN, REGISTRY_REL, REVIEWED, _digest, _entry,
    _line, _row,
)

ADDED = [("src/legacy.py", 7, "    legacy_open_helper(user_input)")]


# --- 4. enforcement: the sealed row's pattern still blocks -------------------

class TestSealedRowIsStillEnforced(unittest.TestCase):
    def test_duplicate_in_either_registry_snapshot_cannot_bind(self):
        incident = _entry("FAIL-LEG-1", "open")
        for historical in (True, False):
            with self.subTest(historical=historical):
                c = Consumer.build(overlay=[incident] * (2 if historical else 1))
                c.seal([incident])
                c.write_overlay([incident] * (1 if historical else 2))
                self.assertFalse(c.evaluate()["sealed"])
                self.assertEqual(c.hygiene()[0], 1)

    def test_self_layout_is_not_a_project_overlay(self):
        from unittest.mock import patch
        incident = _entry("FAIL-LEG-1", "open")
        c = Consumer.build(overlay=[incident])
        c.seal([incident])
        with patch.object(gate_overlay, "devgate_root", return_value=c.proj):
            from regression_diff import load_failure_registry
            rows, _ = gate_overlay.resolve_registry(c.proj, statuses=("active",))
            self.assertEqual(load_failure_registry(c.overlay, project_root=c.proj), [])
        self.assertEqual(rows, [])

    def test_changed_pattern_cannot_inherit_a_reviewed_id(self):
        incident = _entry("FAIL-LEG-1", "open")
        c = Consumer.build(overlay=[incident])
        c.seal([incident])
        altered = dict(incident, regression_pattern="different")
        self.assertFalse(legacy_status.is_sealed(c.evaluate(), altered, c.overlay_ids()))

    def test_status_filter_uses_only_verified_annotations(self):
        legacy = _entry("FAIL-LEG-1", "open")
        active = dict(_entry("FAIL-ACT-2", "active"), _effective_status="deprecated")
        forged = dict(_entry("FAIL-NEW-3", "open"), _effective_status="active")
        c = Consumer.build(overlay=[legacy, active, forged])
        c.seal([legacy])
        scanned, _, _ = c.merged(statuses=("active",))
        self.assertEqual({e["failure_id"] for e in scanned}, {"FAIL-LEG-1", "FAIL-ACT-2"})
        self.assertEqual(c.merged(statuses=("resolved",))[0], [])
        self.assertEqual(c.merged(statuses=())[0], [])
        self.assertEqual(c.hygiene()[0], 1)

    def test_sealed_row_pattern_blocks_added_code(self):
        """base-open-01: compatibility that fixes only the verdict leaves the
        pattern dead. The sealed row must compile and fire."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        violations, warnings = c.enforced(ADDED)
        self.assertEqual(warnings, [], warnings)
        self.assertEqual(len(violations), 1, violations)
        self.assertEqual(violations[0]["failure_id"], "FAIL-LEG-1")
        self.assertEqual(violations[0]["line"], 7)

    def test_unsealed_row_pattern_is_dead_without_the_seal(self):
        """The control for the above: the SAME row, no seal, matches nothing.
        This is the silent-enforcement defect, asserted."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        violations, _warnings = c.enforced(ADDED)
        self.assertEqual(violations, [], violations)

    def test_sealed_row_is_an_active_failure_for_the_advisory(self):
        """A sealed row is READ AS active, so the file it names carries known
        bug history when that file changes."""
        from regression_diff import load_active_failures, load_failure_registry
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        scanned = load_failure_registry(c.overlay, project_root=c.proj)
        self.assertEqual([e["failure_id"] for e in scanned], ["FAIL-LEG-1"], scanned)
        active = [e["failure_id"] for e in load_active_failures(scanned)]
        self.assertEqual(active, ["FAIL-LEG-1"], active)
        self.assertEqual(scanned[0].get("_effective_status"), "active", scanned[0])
        self.assertEqual(scanned[0]["status"], "open", "the raw row is untouched")

    def test_single_file_read_carries_no_exemption(self):
        """base-open-03: an explicitly named registry is the caller's own
        source, so the seal is inert there."""
        from regression_diff import load_failure_registry
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        self.assertEqual(load_failure_registry(c.overlay), [],
                         "the seal leaked into a single-file read")
        code, findings = check(c.overlay, devgate_root=c.dg, project_root=c.proj)
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("invalid status 'open'" in f for f in findings), findings)

    def test_merged_read_tags_the_sealed_row(self):
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open"),
                                    _entry("FAIL-OK-2", "resolved")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        entries, owner, legacy = c.merged(statuses=("active", "resolved"))
        by_id = {e["failure_id"]: e for e in entries}
        self.assertEqual(set(by_id), {"FAIL-LEG-1", "FAIL-OK-2"}, entries)
        self.assertEqual(by_id["FAIL-LEG-1"].get("_effective_status"), "active")
        self.assertEqual(by_id["FAIL-LEG-1"]["status"], "open")
        self.assertEqual(owner["FAIL-LEG-1"], c.proj, owner)
        self.assertEqual(legacy["sealed"], {"FAIL-LEG-1": REVIEWED}, legacy)


# --- 5. no vacuous green ----------------------------------------------------

class TestNoVacuousGreen(unittest.TestCase):
    def test_a_seal_that_covers_nothing_is_never_green(self):
        """A declared seal whose entries match nothing is a manifest finding:
        the run FAILS, it does not report a clean scan it never performed.
        (There is no "declared and silently zero" green: every declared entry
        is either bound or stale.)"""
        c = Consumer.build(overlay=[_entry("FAIL-OK-1", "resolved")])
        gone = _entry("FAIL-GONE-1", "open")
        c.seal_manifest([_row(gone, _line(gone))])
        c.git_init()
        base = c.commit("rows")
        blob = subprocess.run(["git", "-C", str(c.proj), "show",
                               f"{base}:{REGISTRY_REL}"],
                              capture_output=True, check=True).stdout
        doc = c.read_manifest()
        doc["rows"][0]["base_commit"] = base
        doc["rows"][0]["blob_sha256"] = _digest(blob.decode("utf-8", "replace"))
        c.write_manifest(doc)
        c.commit("seal")
        seal = c.evaluate()
        self.assertEqual(seal["problems"], [], seal)
        self.assertEqual(seal["sealed"], {}, seal)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, (code, findings))
        self.assertTrue(any("does not carry" in f for f in findings), findings)

    def test_a_seal_with_a_live_row_is_green(self):
        """The positive control: same shape, live row, exit 0."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 0, findings)

    def test_zero_declared_rows_is_the_framework_registry(self):
        """No seal, no claim: the strict path is the normal one (this repo
        ships 166 rows, none `open`), and the gate is green, not NOT_RUN."""
        code, findings = check(registry_path=None, devgate_root=REPO,
                               project_root=REPO, scope={})
        self.assertEqual(code, 0, findings)


# --- 6. reviewed source provenance (base-open-02) ---------------------------

class TestReviewedSourceProvenance(unittest.TestCase):
    """base-open-02: the seal names bytes that HISTORY contains."""

    def _pinned(self, *, rows: list[dict] | None = None) -> Consumer:
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")] if rows is None else rows)
        c.pin_provenance()
        return c

    def _edit_manifest(self, c: Consumer, mutate) -> None:
        doc = c.read_manifest()
        mutate(doc["rows"])
        c.write_manifest(doc)

    def test_provenance_is_read_from_history_and_the_row_stays_exempt(self):
        c = self._pinned()
        seal = c.evaluate()
        self.assertEqual(seal["problems"], [], seal)
        self.assertEqual(seal["provenance"]["FAIL-LEG-1"], "verified", seal)
        self.assertIn("FAIL-LEG-1", seal["sealed"], seal)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 0, findings)

    def test_a_seal_naming_head_is_refused(self):
        """The seal cannot be written in the commit that introduces the row it
        exempts — `base_commit` must be a strict prior ancestor."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        c.git_init()
        head = c.commit("row and seal together")
        blob = subprocess.run(["git", "-C", str(c.proj), "show",
                               f"{head}:{REGISTRY_REL}"],
                              capture_output=True, check=True).stdout
        self._edit_manifest(c, lambda rows: rows[0].update(
            base_commit=head,
            blob_sha256=_digest(blob.decode("utf-8", "replace"))))
        state = legacy_provenance.verify(
            c.proj, c.read_manifest()["rows"][0], Path(REGISTRY_REL))
        self.assertIn("is HEAD", state, state)
        seal = c.evaluate()
        self.assertTrue(any("is HEAD" in p for p in seal["problems"]), seal)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)

    def test_a_blob_history_does_not_carry_is_reported(self):
        """A digest the named commit does not produce is a red on the manifest,
        not a silent pass."""
        c = self._pinned()
        self._edit_manifest(c, lambda rows: rows[0].update(
            blob_sha256="sha256:" + "ab" * 32))
        seal = c.evaluate()
        self.assertTrue(any("blob-mismatch" in p for p in seal["problems"]), seal)
        self.assertNotIn("FAIL-LEG-1", seal["sealed"], seal)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("reviewed source not confirmed" in f for f in findings),
                        findings)

    def test_a_base_commit_absent_from_this_checkout_is_a_blocker(self):
        c = self._pinned()
        self._edit_manifest(c, lambda rows: rows[0].update(base_commit="0" * 40))
        seal = c.evaluate()
        self.assertTrue(any("not-in-checkout" in p for p in seal["problems"]), seal)
        self.assertEqual(seal["sealed"], {}, "an unverifiable seal exempts nothing")

    def test_a_short_base_commit_is_refused(self):
        c = self._pinned()
        self._edit_manifest(c, lambda rows: rows[0].update(base_commit="abc1234"))
        state = legacy_provenance.verify(
            c.proj, c.read_manifest()["rows"][0], Path(REGISTRY_REL))
        self.assertIn("full 40-hex", state, state)

    def test_a_rewritten_row_cannot_manufacture_provenance(self):
        """A NEW row sealed by writing its current bytes still has to appear in
        history at the named base commit. It does not, so the seal is red — a
        hand-edit is not a historical record."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-0", "open")])
        c.seal([_entry("FAIL-LEG-0", "open")])
        c.pin_provenance()  # history now holds FAIL-LEG-0 and the seal
        fresh = _entry("FAIL-NEW-1", "open")
        c.write_overlay([_entry("FAIL-LEG-0", "open"), fresh])
        doc = c.read_manifest()
        appended = _row(fresh, c.raw_lines()["FAIL-NEW-1"])
        appended["base_commit"] = doc["rows"][0]["base_commit"]
        appended["blob_sha256"] = doc["rows"][0]["blob_sha256"]
        doc["rows"].append(appended)
        c.write_manifest(doc)
        seal = c.evaluate()
        self.assertIn("FAIL-LEG-0", seal["sealed"], seal)
        self.assertNotIn("FAIL-NEW-1", seal["sealed"], seal)
        self.assertTrue(any("FAIL-NEW-1" in p for p in seal["problems"]),
                        seal["problems"])
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("FAIL-NEW-1" in f and "invalid status" in f
                            for f in findings), findings)


# --- 7. the CLI end to end --------------------------------------------------

class TestCliEndToEnd(unittest.TestCase):
    """The real entry point on a disposable consumer tree: the checker's own
    process, its scope line, and its gate-report line."""

    def _run(self, script: str, c: Consumer, *args: str):
        env = dict(os.environ)
        env.pop("FAILURE_REGISTRY_PATH", None)
        env.update(GIT_ENV)
        return subprocess.run(
            [sys.executable, str(c.proj / ".devgate" / "scripts" / script), *args],
            capture_output=True, text=True, env=env, cwd=str(c.proj))

    def test_cli_accepts_the_sealed_rows_and_reports_the_scope(self):
        c = Consumer.build(baseline=[_entry("FAIL-BASE-1")],
                           overlay=[_entry("FAIL-LEG-1", "open"),
                                    _entry("FAIL-LEG-2", "open")])
        c.seal([_entry("FAIL-LEG-1", "open"), _entry("FAIL-LEG-2", "open")])
        r = self._run("failure_registry_check.py", c)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("failure-registry: scope:", r.stdout, r.stdout)
        self.assertIn("2/2 legacy row(s) sealed", r.stdout, r.stdout)
        self.assertIn("gate-report: failure-registry OK", r.stdout, r.stdout)

    def test_cli_rejects_an_unsealed_row(self):
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        r = self._run("failure_registry_check.py", c)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("invalid status 'open'", r.stdout + r.stderr)
        self.assertIn("gate-report: failure-registry FAIL", r.stdout, r.stdout)

    def test_bad_seal_cannot_pass_regression_gate(self):
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        doc = c.read_manifest()
        doc["registry"] = "other.jsonl"
        c.write_manifest(doc)
        target = c.proj / "src" / "unrelated.py"
        target.write_text("value = 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(c.proj), "add", "src/unrelated.py"],
                       env=GIT_ENV, check=True)
        result = self._run("regression_check.py", c, "--pre-commit", "--no-audit", "-q")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("registry must name the project overlay", result.stdout + result.stderr)

    def test_regression_cli_blocks_on_the_sealed_row_pattern(self):
        """The regression scanner, end to end: the row's pattern re-added in
        ADDED code must block, and the run must name the seal's coverage."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        target = c.proj / "src" / "legacy.py"
        target.write_text("def helper():\n    return 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(c.proj), "add", "src/legacy.py"],
                       env=GIT_ENV, check=True)
        subprocess.run(["git", "-C", str(c.proj), "commit", "-q", "-m", "add file"],
                       env=GIT_ENV, check=True)
        target.write_text("def helper():\n    legacy_open_helper(user_input)\n"
                          "    return 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(c.proj), "add", "src/legacy.py"],
                       env=GIT_ENV, check=True)
        r = self._run("regression_check.py", c, "--pre-commit", "--no-audit",
                      "--no-file-sizes", "-q")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("FAILURE-REGISTRY REGRESSION", r.stdout, r.stdout)
        self.assertIn("FAIL-LEG-1", r.stdout, r.stdout)
        self.assertIn("gate-report: regression", r.stdout, r.stdout)
        self.assertIn("legacy-status-seal: 1/1 legacy row(s) sealed and enforced",
                      r.stdout, r.stdout)


if __name__ == "__main__":
    unittest.main()
#!/usr/bin/env python3
"""Behavioral tests for the historical `open` compatibility (base-open-01..03).

The defect: a consumer overlay carries rows whose older tool wrote
`status: "open"` with `fix_commit: "pending"`. The hub's hygiene vocabulary
has no `open` (the row was an invalid status), and `SCANNED_STATUSES` is
("active", "resolved") (the row's pattern was silently dropped). The registry
is append-only, so the compatibility is a READ through a consumer-owned,
shrink-only seal that binds the reviewed bytes and their git provenance.

This suite covers the hygiene verdict, the merge/effective-status read and the
seal's inability to grow. Enforcement and provenance live in
`tests/test_legacy_status_enforcement.py`; both import the same consumer
fixture.

Runnable two ways:
    python3 tests/test_legacy_status_seal.py
    pytest tests/test_legacy_status_seal.py
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
for _p in (SCRIPTS, SCRIPTS / "lib", Path(__file__).resolve().parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import gate_overlay  # noqa: E402
import legacy_status  # noqa: E402
from failure_registry_check import check  # noqa: E402
from legacy_seal_fixture import (  # noqa: E402
    Consumer, REVIEWED, _entry, _line, _row, _digest,
)

# --- 1. the hygiene gate reads a sealed row as legacy ------------------------

class TestHygieneReadsSealedRows(unittest.TestCase):
    def test_sealed_open_row_is_accepted_not_an_invalid_status(self):
        c = Consumer.build(baseline=[_entry("FAIL-BASE-1")],
                           overlay=[_entry("FAIL-LEG-1", "open"),
                                    _entry("FAIL-LEG-2", "resolved")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        scope: dict = {}
        code, findings = c.hygiene(scope)
        self.assertEqual(code, 0, findings)
        self.assertEqual(scope["legacy_sealed"], 1, scope)
        self.assertEqual(scope["legacy_declared"], 1, scope)
        self.assertEqual(scope["sources"], {"devgate": 1, "project": 2}, scope)
        self.assertEqual(scope["entries"], 3, scope)  # 1 bundled + 2 overlay

    def test_unsealed_open_row_is_an_invalid_status(self):
        """The strict vocabulary stands: `open` is legacy only when sealed."""
        c = Consumer.build(baseline=[_entry("FAIL-BASE-1")],
                           overlay=[_entry("FAIL-LEG-1", "open"),
                                    _entry("FAIL-LEG-2", "resolved")])
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("invalid status 'open'" in f for f in findings), findings)
        self.assertTrue(any("base-open-01" in f for f in findings), findings)

    def test_sealed_row_and_a_new_open_row_fail_side_by_side(self):
        """One sealed row does not launder the next: the new `open` row is the
        finding it always was, in the same run as the accepted one."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open"),
                                    _entry("FAIL-NEW-9", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        scope: dict = {}
        code, findings = c.hygiene(scope)
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("FAIL-NEW-9" in f and "invalid status 'open'" in f
                            for f in findings), findings)
        self.assertTrue(any("FAIL-LEG-1" not in f for f in findings
                            if "invalid status 'open'" in f), findings)
        self.assertEqual(scope["legacy_sealed"], 1, scope)
        self.assertEqual(scope["legacy_declared"], 1, scope)


# --- 2. the seal cannot expand ----------------------------------------------

class TestSealCannotExpand(unittest.TestCase):
    def test_open_row_with_a_real_fix_commit_is_not_sealed(self):
        """base-open-03: the legacy shape is `open` + `pending`. An `open` row
        carrying a commit is a vocabulary claim, not history."""
        legacy_row = _entry("FAIL-LEG-1", "open", fix_commit="0badc0d")
        c = Consumer.build(overlay=[legacy_row])
        c.seal([legacy_row])
        # The seal binds the bytes; the SHAPE is what decides.
        self.assertEqual(len(c.raw_lines()), 1)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("invalid status 'open'" in f for f in findings), findings)
        self.assertTrue(any("not an open/pending incident" in f for f in findings), findings)

    def test_open_row_in_the_baseline_is_not_sealed(self):
        """base-open-03: the exemption is keyed off the project OVERLAY. A
        bundled row is upstream data this consumer never reviewed, and an id
        the overlay does not carry is not a row the seal may exempt."""
        legacy_row = _entry("FAIL-BASE-1", "open")
        c = Consumer.build(baseline=[legacy_row])
        c.seal_manifest([_row(legacy_row, _line(legacy_row))])
        c.pin_provenance()
        self.assertNotIn("FAIL-BASE-1", c.overlay_ids(),
                      "the bundled row must not be in the overlay")
        seal = c.evaluate()
        self.assertEqual(seal["sealed"], {}, seal)
        self.assertIn("FAIL-BASE-1", seal["stale"], seal)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("invalid status 'open'" in f for f in findings), findings)
        self.assertTrue(any("devgate:" in f for f in findings), findings)

    def test_edited_row_breaks_the_digest_binding(self):
        """base-open-02: the seal binds the reviewed BYTES. Re-serialising the
        sealed row after review is an edit, and it fails."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        c.write_overlay([dict(_entry("FAIL-LEG-1", "open"),
                              error_message="edited after review")])
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("does not bind the reviewed source bytes" in f
                            for f in findings), findings)
        self.assertTrue(any("invalid status 'open'" in f for f in findings), findings)

    def test_registry_path_must_stay_inside_the_project_root(self):
        """base-open-02: the manifest cannot point at a hand-picked file."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        doc = c.read_manifest()
        doc["registry"] = "../../somewhere-else/failure-registry.jsonl"
        c.write_manifest(doc)
        seal = c.evaluate()
        self.assertTrue(any("inside the project root" in p for p in seal["problems"]),
                        seal["problems"])

    def test_unknown_duplicate_and_unreasoned_rows_fail_closed(self):
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        good = c.raw_lines()["FAIL-LEG-1"]
        good_row = _row(_entry("FAIL-LEG-1", "open"), good)
        cases = {
            "duplicate": [good_row, dict(good_row)],
            "no-reason": [{"failure_id": "FAIL-LEG-1",
                           "line_sha256": legacy_status.line_sha256(good)}],
            "bad-digest": [{"failure_id": "FAIL-LEG-1", "line_sha256": "not-a-sha",
                            "reason": "r"}],
        }
        for label, rows in cases.items():
            with self.subTest(case=label):
                c.seal_manifest(rows)
                seal = c.evaluate()
                self.assertTrue(seal["problems"], f"{label}: no problem reported")
                self.assertFalse(seal["sealed"], f"{label}: exempted anyway")

    def test_unknown_schema_is_rejected(self):
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        doc = c.read_manifest()
        doc["schema"] = "devgate.legacy-status-seal/v2"
        c.write_manifest(doc)
        seal = c.evaluate()
        self.assertTrue(any("unsupported schema" in p for p in seal["problems"]),
                        seal["problems"])


# --- 3. the ratchet: the seal may only shrink --------------------------------

class TestSealIsShrinkOnly(unittest.TestCase):
    def test_a_seal_entry_naming_a_non_legacy_row_is_stale(self):
        """base-open-02: an entry whose row is no longer legacy-shaped is a
        finding on the manifest — the row was re-based, the entry must go."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open"),
                                    _entry("FAIL-LEG-2", "open")])
        c.seal([_entry("FAIL-LEG-1", "open"), _entry("FAIL-LEG-2", "open")])
        c.pin_provenance()
        self.assertEqual(len(c.read_manifest()["rows"]), 2)
        # The owner re-bases the second row and (in the same pass) drops its
        # entry; the intermediate state is the stale one the gate must name.
        c.write_overlay([_entry("FAIL-LEG-1", "open"),
                         dict(_entry("FAIL-LEG-2", "open"), status="resolved")])
        seal = c.evaluate()
        self.assertIn("FAIL-LEG-2", seal["stale"], seal)
        self.assertEqual(seal["sealed"], {"FAIL-LEG-1": REVIEWED}, seal)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("FAIL-LEG-2" in f for f in findings), findings)

    def test_the_repaired_row_and_its_entry_shrink_together(self):
        """The other half of the ratchet: the row is re-based to `resolved` and
        its entry is dropped with it. Nothing is stale, the run is green."""
        c = Consumer.build(overlay=[_entry("FAIL-LEG-1", "open")])
        c.seal([_entry("FAIL-LEG-1", "open")])
        kept = c.read_manifest()["rows"][0]
        repaired = dict(_entry("FAIL-LEG-1", "open"), status="resolved")
        c.write_overlay([repaired])
        c.seal_manifest([kept])  # the row stopped being legacy -> stale
        self.assertIn("FAIL-LEG-1", c.evaluate()["stale"])
        # Stale is a finding on the manifest, so the verdict is FAIL — not
        # NOT_RUN (a real error outranks an unevaluated channel) and never a
        # green that quietly ignored its own manifest.
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("FAIL-LEG-1" in f for f in findings), findings)
        c.seal_manifest([])  # the entry is removed in the same pass
        seal = c.evaluate()
        self.assertEqual(seal["stale"], {}, seal)
        self.assertEqual(seal["problems"], [], seal)
        code, findings = c.hygiene(scope={})
        self.assertEqual(code, 0, findings)




if __name__ == "__main__":
    unittest.main()

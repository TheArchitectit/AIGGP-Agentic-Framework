#!/usr/bin/env python3
"""tests/test_secret_allowlist_review.py — the secret-allowlist review
(allowlist-review-01). Behavioral: real allowlists, real dates, real exit
codes."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.secret_allowlist_review import (  # noqa: E402
    entry_date,
    main,
    review,
)


def allowlist(entries: list[dict]) -> Path:
    f = Path(tempfile.mkdtemp()) / "secret-allowlist.json"
    f.write_text(json.dumps({"entries": entries}) + "\n")
    return f


class EntryDateTests(unittest.TestCase):
    def test_reviewed_wins(self):
        self.assertEqual(
            entry_date({"reviewed": "2026-12-01 checked",
                        "recorded": "2026-09-01 established"}),
            "2026-12-01")

    def test_leading_iso_of_recorded(self):
        self.assertEqual(
            entry_date({"recorded": "2026-09-24, reproduced by the scan"}),
            "2026-09-24")

    def test_undatable(self):
        self.assertIsNone(entry_date({"reason": "no dates anywhere"}))


class ReviewTests(unittest.TestCase):
    def test_current_overdue_undatable(self):
        import datetime
        entries = [
            {"rule": "r1", "path": "a.md", "reviewed": "2026-12-01"},
            {"rule": "r2", "path": "b.md", "recorded": "2026-01-01, old"},
            {"rule": "r3", "path": "c.md", "reason": "no dates"},
        ]
        result = review(entries, 180, today=datetime.date(2026, 12, 10))
        self.assertEqual(result["current"], [0])
        self.assertEqual(len(result["overdue"]), 1)
        self.assertEqual(result["overdue"][0]["rule"], "r2")
        self.assertEqual(result["overdue"][0]["index"], 1)
        self.assertEqual(result["undatable"][0]["index"], 2)


class ExitCodeTests(unittest.TestCase):
    def test_current_allowlist_passes(self):
        p = allowlist([{"rule": "r1", "path": "a.md", "reviewed": "2026-12-01"}])
        self.assertEqual(main(["--allowlist", str(p)]), 0)

    def test_undatable_exits_2(self):
        p = allowlist([{"rule": "r1", "path": "a.md", "reason": "no dates"}])
        self.assertEqual(main(["--allowlist", str(p)]), 2)

    def test_overdue_reports_and_fails_on_request(self):
        p = allowlist([
            {"rule": "r1", "path": "a.md", "reviewed": "2026-12-01"},
            {"rule": "generic-api-key", "path": "docs/x.md",
             "recorded": "2026-01-01, old"},
        ])
        # Without --fail-on-overdue: the report prints, exit 0.
        self.assertEqual(main(["--allowlist", str(p), "--window-days", "180"]), 0)
        # With it: exit 1.
        self.assertEqual(
            main(["--allowlist", str(p), "--window-days", "180",
                  "--fail-on-overdue"]), 1)

    def test_the_report_names_rule_path_index_never_a_value(self):
        p = allowlist([
            {"rule": "generic-api-key", "path": "docs/x.md",
             "recorded": "2026-01-01, old",
             "reason": "the matched secret VALUE lives here"},
        ])
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["--allowlist", str(p), "--window-days", "180"])
        out = buf.getvalue()
        self.assertIn("rule=generic-api-key", out)
        self.assertIn("path=docs/x.md", out)
        self.assertIn("[0]", out)
        # The entry's reason (its value-adjacent content) is never printed.
        self.assertNotIn("the matched secret VALUE", out)

    def test_missing_allowlist_is_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                main(["--allowlist", str(Path(tmp) / "nope.json")]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
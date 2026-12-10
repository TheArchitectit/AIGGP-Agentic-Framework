#!/usr/bin/env python3
"""tests/test_reviewer_sarif.py — the reviewer surfaces (reviewer-01/02/03).
Behavioral: real emission, real round-trip, real comment posting."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.reviewer_sarif import (  # noqa: E402
    Finding,
    MissingEvidenceLink,
    classify_divergence,
    forge_comment,
    sarif_self_check,
    to_sarif,
)

FINDINGS = [
    Finding(rule_id="PREVENT-007", severity="error",
            message="unhandled promise", artifact_uri="scripts/x.mjs",
            line=42, evidence_ref="evidence/prevent-007.json"),
    Finding(rule_id="FW-SCOPE-01", severity="warning",
            message="over soft limit", artifact_uri="src/y.rs", line=7,
            evidence_ref="evidence/scope-01.json"),
]


class SarifTests(unittest.TestCase):
    """reviewer-01: schema-valid SARIF with rule, severity, location,
    evidence reference."""

    def test_round_trip_renders_every_finding(self):
        sarif = to_sarif(FINDINGS)
        # The viewer shape: version + schema + runs.
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertTrue(sarif["$schema"])
        run = sarif["runs"][0]
        self.assertEqual(len(run["results"]), 2)
        rule_ids = {r["id"] for r in run["tool"]["driver"]["rules"]}
        self.assertEqual(rule_ids, {"PREVENT-007", "FW-SCOPE-01"})
        for result in run["results"]:
            self.assertIn(result["ruleId"], rule_ids)
            self.assertIn(result["level"], ("error", "warning", "note", "none"))
            loc = result["locations"][0]["physicalLocation"]
            self.assertTrue(loc["artifactLocation"]["uri"])
            self.assertGreaterEqual(loc["region"]["startLine"], 1)
            self.assertTrue(result["properties"]["evidence_ref"])

    def test_self_check_passes_on_emitted(self):
        self.assertEqual(sarif_self_check(to_sarif(FINDINGS)), [])

    def test_self_check_catches_a_dropped_evidence_link(self):
        sarif = to_sarif(FINDINGS)
        del sarif["runs"][0]["results"][0]["properties"]
        problems = sarif_self_check(sarif)
        self.assertTrue(any("evidence_ref" in p for p in problems))

    def test_self_check_catches_an_unruled_result(self):
        sarif = to_sarif(FINDINGS)
        sarif["runs"][0]["results"][0]["ruleId"] = "UNKNOWN-99"
        problems = sarif_self_check(sarif)
        self.assertTrue(any("not in rules" in p for p in problems))


class ParityTests(unittest.TestCase):
    """reviewer-02: local-CI parity — a divergence is a defect."""

    def test_identical_verdicts_parity(self):
        result = classify_divergence("pass", "pass", same_images=True,
                                     same_scripts=True)
        self.assertTrue(result["parity"])

    def test_divergent_verdicts_classify_as_defect(self):
        result = classify_divergence("pass", "fail", same_images=True,
                                     same_scripts=True)
        self.assertFalse(result["parity"])
        self.assertEqual(result["classification"], "defect")
        self.assertEqual(result["cause"], "verdict-defect")

    def test_image_and_script_drift_are_defects(self):
        r1 = classify_divergence("pass", "pass", same_images=False,
                                 same_scripts=True)
        self.assertEqual(r1["cause"], "image-drift")
        r2 = classify_divergence("pass", "pass", same_images=True,
                                 same_scripts=False)
        self.assertEqual(r2["cause"], "script-drift")


class CommentTests(unittest.TestCase):
    """reviewer-03: evidence-linked review comments."""

    def test_comment_carries_rule_severity_and_link(self):
        comment = forge_comment(FINDINGS[0], "evidence/prevent-007.json")
        self.assertEqual(comment["rule"], "PREVENT-007")
        self.assertEqual(comment["severity"], "error")
        self.assertEqual(comment["evidence_link"], "evidence/prevent-007.json")

    def test_comment_without_a_link_is_not_posted(self):
        with self.assertRaises(MissingEvidenceLink):
            forge_comment(FINDINGS[0], "")
        with self.assertRaises(MissingEvidenceLink):
            forge_comment(FINDINGS[0], "   ")


if __name__ == "__main__":
    unittest.main(verbosity=2)

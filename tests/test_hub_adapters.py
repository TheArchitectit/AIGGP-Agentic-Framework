#!/usr/bin/env python3
"""tests/test_hub_adapters.py — the adapters-and-loops contract
(adapter-01, adapter-02). Behavioral: real ingestion, real digests, a real
verdict contract."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.adapters import (  # noqa: E402
    LoopVerdictContract,
    evidence_for,
    ingest_tool_result,
    subject_digest,
)


class IngestionTests(unittest.TestCase):
    """adapter-01: identity-preserving ingestion."""

    def test_identity_version_and_reference_survive(self):
        finding = ingest_tool_result(
            "semgrep", "1.99.0", "evidence/semgrep-run-1.json",
            '{"results": []}')
        self.assertEqual(finding.tool, "semgrep")
        self.assertEqual(finding.version, "1.99.0")
        self.assertEqual(finding.raw_output_ref, "evidence/semgrep-run-1.json")
        self.assertEqual(finding.subject_digest, subject_digest('{"results": []}'))
        self.assertEqual(finding.origin, "external")

    def test_evidence_shows_the_original_tool_identity(self):
        finding = ingest_tool_result(
            "trivy", "0.58.0", "evidence/trivy-run-1.json", "raw")
        view = evidence_for(finding)
        self.assertEqual(view["tool"], "trivy")
        self.assertEqual(view["version"], "0.58.0")
        self.assertFalse(view["aiggp_originated"])

    def test_not_reissued_as_aiggp_originated(self):
        finding = ingest_tool_result("gitleaks", "8.30.1", "ev/g.json", "raw")
        view = evidence_for(finding)
        self.assertEqual(view["origin"], "external")
        self.assertFalse(view["aiggp_originated"])

    def test_missing_identity_or_reference_is_refused(self):
        with self.assertRaises(ValueError):
            ingest_tool_result("", "1.0", "ev/r.json", "raw")
        with self.assertRaises(ValueError):
            ingest_tool_result("semgrep", "", "ev/r.json", "raw")
        with self.assertRaises(ValueError):
            ingest_tool_result("semgrep", "1.0", "", "raw")


class LoopVerdictTests(unittest.TestCase):
    """adapter-02: the AIGGP-02 verdict contract."""

    def test_promote_and_halt_honored_against_issued_digests(self):
        contract = LoopVerdictContract()
        digest = subject_digest("aiggp finding output")
        contract.register_aiggp_finding(digest)
        self.assertEqual(contract.consume(digest, "promote")["decision"],
                         "honored")
        self.assertEqual(contract.consume(digest, "halt")["decision"],
                         "honored")

    def test_self_certification_is_refused_and_reenters_unverified(self):
        contract = LoopVerdictContract()
        loop_output = subject_digest("the loop's own prior output")
        result = contract.consume(loop_output, "promote",
                                  loop_prior_outputs=[loop_output])
        self.assertEqual(result["decision"], "self-certification")
        self.assertEqual(result["reentry"], "unverified")

    def test_unkeyed_digest_reenters_unverified(self):
        contract = LoopVerdictContract()
        result = contract.consume(subject_digest("stranger"), "promote")
        self.assertEqual(result["decision"], "unkeyed")
        self.assertEqual(result["reentry"], "unverified")

    def test_unknown_verdict_is_refused(self):
        contract = LoopVerdictContract()
        with self.assertRaises(ValueError):
            contract.consume(subject_digest("x"), "maybe")


if __name__ == "__main__":
    unittest.main(verbosity=2)

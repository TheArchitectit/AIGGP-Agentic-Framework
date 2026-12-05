# // spec: coh-pol-01, coh-pol-05
"""DG02-U-002 / DG02-U-006 row-bound behavioral controls closing two clauses
the cited suites leave unasserted.

coh-pol-01 (DG02-U-002): the anti-rollback scenario's second THEN — "the
attempt is visible in fleet reporting" — is exercised here over the REAL CLI
and the REAL report surface: a rejected rollback attempt reports as a FAILED
decision (never PASS) and the run record fleet reporting ingests names the
attempt (the `anti-rollback:` reason prefix), while a healthy run reports
PASS (negative control).

coh-pol-05 (DG02-U-006): the fingerprint contract's stable-content rule ("never
over digests of the whole subject or timestamps") and the schema-defined
behavior when an assertion version increments: a version increment is a NEW
debt identity — the old baseline entry does not shelter it — while the
unchanged version keeps its shelter (negative control).

All fixtures synthetic (R9). No mocks: every call is the shipped code path.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import adoption, report, result
from tests.fixtures.coherence import fixtures as fx

REPO = Path(__file__).resolve().parent.parent
DECOY = "sha256:" + "b" * 64


def _run(req_path: Path, out_dir: Path):
    r = subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env={**os.environ, **fx.cli_env()})
    rp = out_dir / "result.json"
    parsed = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return r.returncode, parsed


class TestRollbackAttemptVisibility(unittest.TestCase):
    """coh-pol-01 scenario 2: the rejected rollback attempt is visible."""

    def _report(self, envelope):
        context = {"stage": 2, "evaluation_time": fx.FIXED_TIME,
                   "semantics": "fresh-promotion"}
        return report.summarize(envelope, context, {"stage": 2}, 30)

    def test_a_rejected_rollback_attempt_reports_as_a_failed_decision(self):
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td) / "f",
                                     binding_expected_digest=DECOY)
            code, env = _run(req, out)
        self.assertEqual(code, result.EXIT_POLICY)
        self.assertEqual(env["decision"], "ERROR")
        self.assertTrue(env["error"]["reason"].startswith("anti-rollback:"),
                        env["error"]["reason"])
        # Fleet reporting ingests the run record: the attempt is visible as a
        # FAILED decision that can never hide as a pass.
        rep = self._report(env)
        self.assertEqual(rep["decision"], "ERROR")
        self.assertNotEqual(rep["decision"], "PASS")
        self.assertEqual(env["error"]["class"], "policy-resolution")

    def test_a_healthy_run_reports_its_passing_decision(self):
        # Negative control: the report is not fail-shaped.
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td) / "f")
            code, env = _run(req, out)
        self.assertEqual(code, result.EXIT_PASS)
        rep = self._report(env)
        self.assertEqual(rep["decision"], "PASS")


class TestFingerprintContract(unittest.TestCase):
    """coh-pol-05: fingerprints are stable content; a version increment is a
    new debt identity."""

    def test_the_fingerprint_is_derived_only_from_stable_content(self):
        fp = adoption.fingerprint("a1", 3, "README.md", "identity-mismatch")
        self.assertEqual(fp, "a1|v3|README.md|identity-mismatch")
        self.assertEqual(fp, adoption.fingerprint("a1", 3, "README.md",
                                                  "identity-mismatch"))
        self.assertNotIn("sha256:", fp)
        self.assertNotIn(fx.FIXED_TIME, fp)

    def test_an_assertion_version_increment_starts_a_new_debt_identity(self):
        finding = {"assertion_id": "a1",
                   "finding_key": "a1|README.md|identity-mismatch",
                   "subject_locations": ["README.md"],
                   "violation_class": "identity-mismatch",
                   "expected": "widget", "observed": "gadget"}
        baseline = [fx.baseline_entry("a1", 1, "README.md", "identity-mismatch")]
        ledger = [{"assertion_id": "a1", "version": 2, "outcome": "VIOLATED",
                   "reason": None, "enforcement": "BLOCK"}]
        # The assertion version incremented (v2): the v1 baseline entry is a
        # different fingerprint, so this is a NEW violation that blocks.
        out_v2 = adoption.evaluate(ledger, [dict(finding)],
                                  [{"id": "a1", "version": 2}], baseline, [],
                                  stage=2, evaluation_time=fx.FIXED_TIME)
        self.assertTrue(out_v2["blocked"])
        self.assertEqual(out_v2["findings"][0]["enforcement"], "BLOCK")
        self.assertEqual(out_v2["findings"][0]["fingerprint"],
                         "a1|v2|README.md|identity-mismatch")
        # Negative control: the unchanged version keeps its baseline shelter.
        ledger1 = [{"assertion_id": "a1", "version": 1, "outcome": "VIOLATED",
                    "reason": None, "enforcement": "BLOCK"}]
        out_v1 = adoption.evaluate(ledger1, [dict(finding)],
                                  [{"id": "a1", "version": 1}], baseline, [],
                                  stage=2, evaluation_time=fx.FIXED_TIME)
        self.assertFalse(out_v1["blocked"])
        self.assertEqual(out_v1["findings"][0]["enforcement"], "ADVISORY")


if __name__ == "__main__":
    unittest.main()

# // spec: coh-assert-04
"""DG02-U-012 row-bound behavioral control for coh-assert-04's post-execution
phase (evidence completeness after sealing).

The requirement names TWO distinct checks. The planning-time structural check
is covered by `tests/test_hub_coherence_conformance.py::TestPlanningTraceability`
and the marker-scan side by `tests/test_hub_coherence_traceability.py`. The
post-execution clause — "every VIOLATED enforced finding has sealed evidence"
that runs after sealing — had no requirement-specific behavioral control; it
was only guaranteed by construction. This control pins it over the REAL CLI
end to end: a real run with real violations seals one evidence object per
finding, the objects verify against the run's own evidence manifest digest,
and completeness is load-bearing — a bundle missing one finding's object does
not verify.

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

from hub.coherence import evidence, result
from tests.fixtures.coherence import fixtures as fx

REPO = Path(__file__).resolve().parent.parent


def _run(req_path: Path, out_dir: Path):
    r = subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env={**os.environ, **fx.cli_env()})
    rp = out_dir / "result.json"
    parsed = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return r.returncode, parsed


class TestPostSealEvidenceCompleteness(unittest.TestCase):

    def test_every_violated_finding_from_a_real_run_is_sealed_and_verifiable(self):
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td), declared_name="otherball",
                                     approved_name="widget", stage=2)
            code, res = _run(req, out)
            self.assertIn(code, (result.EXIT_ADVISORY, result.EXIT_FAIL))
            findings = res["findings"]
            self.assertTrue(findings, "the fixture violates on purpose")
            # Every violated finding carries its sealed evidence reference.
            for f in findings:
                self.assertTrue(f["evidence_refs"],
                                f"no sealed evidence for {f['finding_key']}")
            # One sealed object per finding, all present and verifiable
            # against the run's own manifest digest.
            manifest = json.loads(
                (out / "evidence-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["objects"]), len(findings))
            self.assertTrue(evidence.verify(str(out),
                                            res["evidence_manifest_digest"]))

    def test_a_bundle_missing_one_finding_s_object_fails_verification(self):
        # Completeness is load-bearing: verification must not accept a bundle
        # that silently lost one finding's evidence.
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td), declared_name="otherball",
                                     approved_name="widget", stage=2)
            code, res = _run(req, out)
            self.assertIn(code, (result.EXIT_ADVISORY, result.EXIT_FAIL))
            manifest = json.loads(
                (out / "evidence-manifest.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(manifest["objects"]), 1)
            victim = out / manifest["objects"][0]["path"]
            self.assertTrue(victim.is_file())
            victim.unlink()
            self.assertFalse(evidence.verify(str(out),
                                             res["evidence_manifest_digest"]))


if __name__ == "__main__":
    unittest.main()

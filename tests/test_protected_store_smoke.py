"""Exercise only the disposable evaluator payload; never enter protected mode."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protected_store_smoke as smoke
import test_corruption_reviews as fixtures


class SmokePayload(unittest.TestCase):
    # spec: scan-corruption-reviewed-smoke-01
    def test_isolated_evaluator_reports_strict_and_clean_ranges(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "image"
            context = Path(tmp) / "context"
            smoke.stage_evaluator(context)
            # Materialize only what the generated image actually copies.
            for line in (context / "Containerfile").read_text().splitlines():
                if line.startswith("COPY "):
                    _, source, target = line.split()
                    shutil.copytree(context / source, image / Path(target).relative_to("/opt/aiggp"))

            self.assertEqual([p.name for p in (image / ".guardrails").iterdir()], ["scope.json"])
            case = fixtures.CommitReviews()
            self.addCleanup(case.doCleanups)
            with patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}):
                case.setUp()
                smoke.prepare_subject(case.root)
                overlay = case.root / ".guardrails" / "corruption-allowlist.json"
                self.assertEqual(json.loads(overlay.read_text()), {"entries": []})
                (case.root / case.path).write_text(case.after + "\nextra line\n")
                case.git("commit", "-qam", "addition")
                clean = case.head + ".." + case.git("rev-parse", "HEAD")
                for span, status, message, verdict in (
                    (case.oid_range, 1, "substitution flip", "FAIL"),
                    (clean, 0, "diff scan clean", "OK"),
                ):
                    proc = subprocess.run(
                        [sys.executable, "-I", str(image / "scripts/check_corruption.py"),
                         "--repo", str(case.root), "--range", span],
                        cwd=case.root, capture_output=True, text=True, timeout=30,
                    )
                    output = proc.stdout + proc.stderr
                    self.assertEqual(proc.returncode, status, output)
                    self.assertIn(message, output)
                    self.assertRegex(output, rf"gate-report: corruption {verdict} — [1-9]\d* checked")
                    self.assertNotIn("unavailable", output)

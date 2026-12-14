"""Regression controls for run-scoped verdicts (FAIL-a913fb27)."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MONITOR = Path(__file__).resolve().parents[1] / 'scripts/not_run_monitor.py'


class VerdictLog(unittest.TestCase):
    def test_strict_job_log(self):
        ok = 'gate-report: first gate OK — 1 checked\n'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'verdicts'
            for data, expected in [
                ('', 1), ('   \n', 1), ('junk', 1), (ok + 'bad line', 1),
                (ok + 'gate-report: next OK — unknown', 1), (ok, 3),
                (ok + 'gate-report: pattern scan NOT_RUN — missing', 1),
                (ok + 'gate-report: pattern scan NOT_RUN — missing owner:ops', 0),
            ]:
                with self.subTest(data=data):
                    path.write_text(data, encoding='utf-8')
                    result = subprocess.run(
                        [sys.executable, str(MONITOR), '--report', str(path),
                         '--strict-report', '--require-owner'], capture_output=True, text=True)
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()

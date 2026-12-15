"""Regression controls for run-scoped verdicts (FAIL-a913fb27)."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MONITOR = Path(__file__).resolve().parents[1] / 'scripts/not_run_monitor.py'


# spec: fw-ci-report-01
class VerdictLog(unittest.TestCase):
    def test_persistent_runner_gets_distinct_private_logs(self):
        import os
        import textwrap
        source = (MONITOR.parents[1] / '.github/workflows/ci.yml').read_text()
        step = source.split('id: verdict_log', 1)[1].split('      - uses:', 1)[0]
        body = textwrap.dedent(step.split('run: |', 1)[1])
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'job.env'
            for _ in range(2):
                subprocess.run(['bash', '-euc', body], check=True,
                               env=dict(os.environ, RUNNER_TEMP=tmp, GITHUB_ENV=str(output)))
            paths = [Path(line.removeprefix('GATE_REPORT_LOG=')) for line in output.read_text().splitlines()]
            self.assertEqual(len(set(paths)), 2)
            for path in paths:
                self.assertEqual(path.parent, Path(tmp))
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                self.assertEqual(path.read_bytes(), b'')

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

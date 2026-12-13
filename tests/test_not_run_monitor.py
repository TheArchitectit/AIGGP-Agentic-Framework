import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MONITOR = REPO / "scripts" / "not_run_monitor.py"


def run(report: str, *args):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "report.tsv"
        path.write_text(report, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(MONITOR), "--report", str(path), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )


class TestNotRunMonitor(unittest.TestCase):
    def test_anonymous_skip_fails(self):
        r = run("visual\tSKIP\t2\t\n")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_reasoned_skip_passes(self):
        r = run("visual\tNOT_RUN\t3\tno GPU on this host\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_owner_and_expiry_required(self):
        r = run("visual\tNOT_RUN\t3\tno GPU\n", "--require-owner", "--require-expiry")
        self.assertEqual(r.returncode, 1)
        r = run("visual\tNOT_RUN\t3\tno GPU owner:@ops expires:2027-01-01\n",
                "--require-owner", "--require-expiry")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_zero_rows_is_not_green(self):
        r = run("pattern\tPASS\t0\tclean\n")
        self.assertEqual(r.returncode, 3)

    def test_gate_report_line_accepted(self):
        r = run("gate-report: visual NOT_RUN — no GPU on the runner\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()

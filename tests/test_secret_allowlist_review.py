"""Tests for scripts/secret-allowlist-review.py (NEXT-744).

Pins: an in-window entry passes, an overdue entry is reported and fails with
--fail-on-overdue, an undatable entry is a configuration error, a reviewed
date overrides an old recorded date, and the real allowlist is fully datable.
"""
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "secret-allowlist-review.py"
REAL = REPO_ROOT / ".guardrails" / "secret-allowlist.json"


def run(tmp_path, entries, *extra, today="2026-12-08"):
    p = tmp_path / "allow.json"
    p.write_text(json.dumps({"entries": entries}))
    cp = subprocess.run([sys.executable, str(SCRIPT), "--allowlist", str(p), "--today", today, *extra],
                        capture_output=True, text=True)
    return cp.returncode, cp.stdout + cp.stderr


def entry(**kw):
    base = {"rule": "generic-api-key", "path": "docs/x.md", "reason": "fixture"}
    base.update(kw)
    return base


def test_in_window_entry_passes(tmp_path):
    rc, out = run(tmp_path, [entry(recorded="2026-12-01, reproduced")], "--fail-on-overdue")
    assert rc == 0, out
    assert "0 overdue" in out


def test_overdue_entry_is_reported_and_fails_when_asked(tmp_path):
    rc, out = run(tmp_path, [entry(recorded="2026-01-02, old")], "--fail-on-overdue")
    assert rc == 1, out
    assert "OVERDUE entry 0" in out
    rc, out = run(tmp_path, [entry(recorded="2026-01-02, old")])
    assert rc == 0 and "1 overdue" in out


def test_reviewed_date_overrides_recorded(tmp_path):
    rc, out = run(tmp_path, [entry(recorded="2026-01-02", reviewed="2026-12-01")], "--fail-on-overdue")
    assert rc == 0, out


def test_undatable_entry_is_a_config_error(tmp_path):
    rc, out = run(tmp_path, [entry(recorded="sometime in autumn")], "--fail-on-overdue")
    assert rc == 2, out
    assert "UNDATABLE entry 0" in out


def test_malformed_allowlist_is_not_a_pass(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    cp = subprocess.run([sys.executable, str(SCRIPT), "--allowlist", str(p)], capture_output=True, text=True)
    assert cp.returncode == 2


def test_real_allowlist_has_no_undatable_entries():
    cp = subprocess.run([sys.executable, str(SCRIPT), "--allowlist", str(REAL)], capture_output=True, text=True)
    assert cp.returncode == 0, cp.stdout + cp.stderr

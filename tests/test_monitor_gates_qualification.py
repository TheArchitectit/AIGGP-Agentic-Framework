# // spec: mon-gates-01
"""Qualification controls for gate-result tracking (DG02-U-100).

The batch-009 finding: a synthetic full SHA was reported as an eight-character
prefix, and default-branch selection and latest-result semantics had no
controls. These bind the sealed clauses: default-branch resolution through the
API, latest conclusion per check name, failure and timeout conclusions, every
watched branch, and unambiguous (full-SHA) commit identification.

Real MonitorLoop and real GitHubClient against the local fake GitHub API
harness (tests/hub_monitor_harness.py) — no mocks of monitor logic.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hub_monitor_harness import (  # noqa: E402
    _CollectSink,
    _start_fake_gh,
    _wire_gh,
)
from hub.config import Config  # noqa: E402
from hub.monitor import MonitorLoop  # noqa: E402
from hub.server import HubState  # noqa: E402

FULL_SHA = "0123456789abcdef0123456789abcdef01234567"


# --- mon-gates-01 -----------------------------------------------------------


def _gate_state(tmp_path, branches) -> HubState:
    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    config.watched_branches = branches
    return HubState(config)


def test_a_failure_on_the_resolved_default_branch_names_the_branch_and_the_full_sha(tmp_path):
    """Default-branch selection: the 'default' sentinel resolves through the
    API, and the alert names the repo, the gate, and the unambiguous (full)
    commit SHA — an eight-character prefix is not commit identification."""
    state = _gate_state(tmp_path, ["default"])
    routes = {
        "/repos/owner/repo": lambda: (200, {"default_branch": "trunk"}),
        "/repos/owner/repo/commits/trunk?per_page=1": lambda: (200, {"sha": FULL_SHA}),
        f"/repos/owner/repo/commits/{FULL_SHA}/check-runs?per_page=100":
            lambda: (200, {"check_runs": [
                {"id": 1, "name": "test", "conclusion": "failure"}]}),
    }
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_gate_results("owner/repo", "owner")
    finally:
        server.shutdown()
    failures = [a for a in sink.alerts if a[1] == "gate_failure"]
    assert failures, f"expected gate_failure on the resolved default branch: {sink.alerts}"
    repo, _cls, gate, detail = failures[0]
    joined = f"{repo} {gate} {detail}"
    assert gate == "test", joined
    assert FULL_SHA in joined, f"the full commit SHA must be named: {joined}"
    assert "trunk" in joined, f"the watched branch must be named: {joined}"


def test_timed_out_is_reported_like_failure(tmp_path):
    state = _gate_state(tmp_path, ["main"])
    routes = {
        "/repos/owner/repo/commits/main?per_page=1": lambda: (200, {"sha": FULL_SHA}),
        f"/repos/owner/repo/commits/{FULL_SHA}/check-runs?per_page=100":
            lambda: (200, {"check_runs": [
                {"id": 1, "name": "test", "conclusion": "timed_out"}]}),
    }
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_gate_results("owner/repo", "owner")
    finally:
        server.shutdown()
    assert any(a[1] == "gate_failure" and "timed_out" in a[3] for a in sink.alerts), \
        f"timed_out must alert like failure: {sink.alerts}"


def test_the_latest_conclusion_wins_when_a_check_was_rerun(tmp_path):
    """Latest-result semantics (task 1.3): a check that failed and was then
    re-run green must not alert; a check that passed and then failed must."""
    state = _gate_state(tmp_path, ["main"])

    def _run_with(check_runs):
        routes = {
            "/repos/owner/repo/commits/main?per_page=1": lambda: (200, {"sha": FULL_SHA}),
            f"/repos/owner/repo/commits/{FULL_SHA}/check-runs?per_page=100":
                lambda: (200, {"check_runs": check_runs}),
        }
        server, port = _start_fake_gh(routes)
        try:
            sink = _CollectSink()
            monitor = MonitorLoop(state, alert_sink=sink)
            _wire_gh(monitor, port)
            monitor._check_gate_results("owner/repo", "owner")
            return sink.alerts
        finally:
            server.shutdown()

    green = _run_with([
        {"id": 1, "name": "test", "conclusion": "failure"},
        {"id": 2, "name": "test", "conclusion": "success"},
    ])
    assert not green, f"a later green re-run must not alert: {green}"

    red = _run_with([
        {"id": 1, "name": "test", "conclusion": "success"},
        {"id": 2, "name": "test", "conclusion": "failure"},
    ])
    assert any(a[1] == "gate_failure" for a in red), \
        f"a later failure must alert: {red}"


def test_every_watched_branch_is_checked_and_named(tmp_path):
    """'per watched branch (default branch at minimum)': the sentinel and an
    explicit branch are both checked, and each alert names its branch."""
    state = _gate_state(tmp_path, ["default", "release"])
    routes = {
        "/repos/owner/repo": lambda: (200, {"default_branch": "main"}),
        "/repos/owner/repo/commits/main?per_page=1": lambda: (200, {"sha": FULL_SHA}),
        "/repos/owner/repo/commits/release?per_page=1":
            lambda: (200, {"sha": "b" * 40}),
        f"/repos/owner/repo/commits/{FULL_SHA}/check-runs?per_page=100":
            lambda: (200, {"check_runs": [
                {"id": 1, "name": "test", "conclusion": "failure"}]}),
        f"/repos/owner/repo/commits/{'b' * 40}/check-runs?per_page=100":
            lambda: (200, {"check_runs": [
                {"id": 2, "name": "lint", "conclusion": "failure"}]}),
    }
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_gate_results("owner/repo", "owner")
    finally:
        server.shutdown()
    details = {a[2]: a[3] for a in sink.alerts if a[1] == "gate_failure"}
    assert "test" in details and "main" in details["test"], f"missing main alert: {sink.alerts}"
    assert "lint" in details and "release" in details["lint"], f"missing release alert: {sink.alerts}"
    assert "b" * 40 in details["lint"], f"release commit must be named in full: {details}"


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

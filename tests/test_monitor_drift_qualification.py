# // spec: mon-drift-01
"""Qualification controls for drift-scan recency (DG02-U-101).

The batch-009 finding: a synthetic successful drift run two hours old
generated no alert because the source used a hardcoded 24h+grace window
regardless of the workflow's own schedule. These controls bind the sealed
clauses: per-workflow periods derived from the workflow file's own cron
schedule or explicitly configured (period AND grace), hourly and multi-day
schedules, failed scans, and honest handling of absent or unknown schedules.

Real MonitorLoop and real GitHubClient against the local fake GitHub API
harness (tests/hub_monitor_harness.py).
"""
import base64
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hub_monitor_harness import (  # noqa: E402
    _CollectSink,
    _iso,
    _start_fake_gh,
    _wire_gh,
)
from hub.config import Config  # noqa: E402
from hub.monitor import MonitorLoop  # noqa: E402
from hub.server import HubState  # noqa: E402


# --- mon-drift-01 -----------------------------------------------------------


def _drift_state(tmp_path, **over) -> HubState:
    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    config.drift_grace_min = 10.0
    config.drift_workflow_match = "drift"
    for key, value in over.items():
        setattr(config, key, value)
    return HubState(config)


def _drift_routes(workflow, run, content=None, with_path=True):
    wf = {"id": 99, "name": "drift-scan"}
    if with_path:
        wf["path"] = ".github/workflows/drift-scan.yml"
    routes = {
        "/repos/owner/repo/actions/workflows?per_page=100":
            lambda: (200, {"workflows": [wf]}),
        "/repos/owner/repo/actions/workflows/99/runs?per_page=1":
            lambda: (200, {"workflow_runs": [run]}),
    }
    if with_path:
        routes["/repos/owner/repo/contents/.github/workflows/drift-scan.yml"] = \
            lambda: (200, {"content": content or "", "encoding": "base64"})
    return routes


def _check_drift(tmp_path, routes, **over):
    state = _drift_state(tmp_path, **over)
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_drift_scan("owner/repo", "owner")
        return sink.alerts
    finally:
        server.shutdown()


def _wf_cron(*crons):
    import base64
    lines = ["name: drift", "on:", "  schedule:"]
    for c in crons:
        lines.append(f'    - cron: "{c}"')
    return base64.b64encode("\n".join(lines).encode()).decode()


def test_an_hourly_schedule_two_hours_silent_alerts_naming_the_repo_and_last_run_time(tmp_path):
    """The batch-009 defect, exactly: hourly schedule, successful scan two
    hours old — the hub must alert. The alert names the repo and the last
    run time."""
    run = {"conclusion": "success",
           "completed_at": _iso(datetime.now(timezone.utc) - timedelta(hours=2))}
    alerts = _check_drift(tmp_path, _drift_routes("drift", run, _wf_cron("0 * * * *")))
    overdue = [a for a in alerts if a[1] == "drift_overdue"]
    assert overdue, f"2h silence on an hourly schedule must alert: {alerts}"
    assert overdue[0][0] == "owner/repo", overdue
    detail = overdue[0][3]
    assert "h ago" in detail or "m ago" in detail, f"the last run time must be named: {detail}"


def test_a_multi_day_schedule_is_quiet_within_its_period_and_alerts_beyond_it(tmp_path):
    """Weekly schedule: three days of silence is healthy, eight days is
    overdue — the period is the workflow's own, not a global 24h."""
    fresh = {"conclusion": "success",
             "completed_at": _iso(datetime.now(timezone.utc) - timedelta(days=3))}
    alerts = _check_drift(tmp_path, _drift_routes("drift", fresh, _wf_cron("0 0 * * 0")))
    assert not [a for a in alerts if a[1] == "drift_overdue"], \
        f"3 days of silence on a weekly schedule is not overdue: {alerts}"

    old = {"conclusion": "success",
           "completed_at": _iso(datetime.now(timezone.utc) - timedelta(days=8))}
    alerts = _check_drift(tmp_path, _drift_routes("drift", old, _wf_cron("0 0 * * 0")))
    assert any(a[1] == "drift_overdue" for a in alerts), \
        f"8 days of silence on a weekly schedule is overdue: {alerts}"


def test_a_failed_scan_alerts_even_when_the_schedule_is_fresh(tmp_path):
    run = {"conclusion": "failure",
           "completed_at": _iso(datetime.now(timezone.utc) - timedelta(minutes=5))}
    alerts = _check_drift(tmp_path, _drift_routes("drift", run, _wf_cron("0 * * * *")))
    assert any(a[1] == "drift_failed" for a in alerts), \
        f"a failed scan must alert regardless of recency: {alerts}"


def test_an_explicit_period_and_grace_configure_each_schedule(tmp_path):
    """Explicit configuration: a workflow with a 60-minute period and a
    5-minute grace alerts at 66 minutes and stays quiet at 61."""
    old = {"conclusion": "success",
           "completed_at": _iso(datetime.now(timezone.utc) - timedelta(minutes=66))}
    alerts = _check_drift(
        tmp_path, _drift_routes("drift", old, with_path=False),
        drift_periods_min={"drift-scan": 60.0}, drift_graces_min={"drift-scan": 5.0})
    assert any(a[1] == "drift_overdue" for a in alerts), \
        f"66m exceeds 60m + 5m grace: {alerts}"

    fresh = {"conclusion": "success",
             "completed_at": _iso(datetime.now(timezone.utc) - timedelta(minutes=61))}
    alerts = _check_drift(
        tmp_path, _drift_routes("drift", fresh, with_path=False),
        drift_periods_min={"drift-scan": 60.0}, drift_graces_min={"drift-scan": 5.0})
    assert not [a for a in alerts if a[1] == "drift_overdue"], \
        f"61m is inside 60m + 5m grace: {alerts}"


def test_an_absent_schedule_is_surfaced_not_replaced_by_an_invented_window(tmp_path):
    """Absent/unknown schedules, honestly: the workflow exists but declares no
    schedule (or cannot be read). The hub says so — it does not silently
    evaluate recency against an invented 24h window."""
    import base64
    no_cron = base64.b64encode(b"name: drift\non:\n  workflow_dispatch:\n").decode()
    run = {"conclusion": "success",
           "completed_at": _iso(datetime.now(timezone.utc) - timedelta(hours=2))}
    alerts = _check_drift(tmp_path, _drift_routes("drift", run, no_cron))
    unknown = [a for a in alerts if a[1] == "drift_schedule_unknown"]
    assert unknown, f"an absent schedule must surface as unknown: {alerts}"
    assert "drift-scan" in unknown[0][3], f"the workflow must be named: {unknown}"
    assert not [a for a in alerts if a[1] == "drift_overdue"], \
        f"recency must not be judged against an invented window: {alerts}"

    alerts = _check_drift(tmp_path, _drift_routes("drift", run, with_path=False))
    assert any(a[1] == "drift_schedule_unknown" for a in alerts), \
        f"a schedule that cannot be read must surface as unknown: {alerts}"


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

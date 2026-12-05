# // spec: mon-channels-01
"""DG02-U-074 qualification — dual evidence channels (mon-channels-01).

The sealed gap: "No reviewed control demonstrates API checks for a registered
repository runner without a heartbeat and independently establishes
heartbeat-only stale detection."

These controls bind both channels INDEPENDENTLY over the real poll machinery
(real HubState registry, real MonitorLoop, real HTTP transport against a local
fake GitHub API — the same shape the monitor suites use):

  * a REGISTERED repository runner that has NEVER sent a heartbeat still has
    every API-side check class evaluated and alerted on (online, queue,
    gates, drift);
  * the heartbeat channel alone marks a spoke stale (API says online, no
    heartbeat ever) — and the API channel alone detects an offline runner or
    a stalled queue with a fresh heartbeat present.
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hub_monitor_harness import (  # noqa: E402
    _CollectSink,
    _enroll,
    _hub_state,
    _iso,
    _start_fake_gh,
    _wire_gh,
)
from hub.monitor import MonitorLoop  # noqa: E402

REPO = "owner/repo"


def _never_heartbeated(state):
    """A REGISTERED repository runner whose record has no heartbeat at all —
    exactly the 'registered repo's runner has never sent a heartbeat' case."""
    record = _enroll(state, "r1", REPO)
    assert record.get("last_heartbeat") in (None, ""), record
    return {"name": record["name"], "repo": REPO, "enrolled": True,
            "labels": ["devgate"], "last_heartbeat": None}


def _monitor(state):
    sink = _CollectSink()
    monitor = MonitorLoop(state, alert_sink=sink)
    return monitor, sink


def test_api_side_checks_alert_for_a_runner_that_has_never_heartbeated(tmp_path):
    """mon-channels-01 scenario: registered repo runner, zero heartbeats —
    online, queue, gates and drift checks all run and all alert."""
    state = _hub_state(tmp_path)
    runner = _never_heartbeated(state)
    stale = datetime.now(timezone.utc) - timedelta(hours=2)
    server, port = _start_fake_gh({
        # online: the API itself reports the runner offline
        f"/repos/{REPO}/actions/runners":
            lambda: (200, {"runners": [{"name": "r1", "status": "offline"}]}),
        # queue: a queued run older than the 30m threshold, on a registered label
        f"/repos/{REPO}/actions/runs?per_page=50&status=queued":
            lambda: (200, {"workflow_runs": [
                {"id": 1001, "name": "ci", "created_at": _iso(stale)}]}),
        f"/repos/{REPO}/actions/runs/1001/jobs?per_page=100":
            lambda: (200, {"jobs": [{"labels": ["devgate"]}]}),
        # gates: a failing check-run on the watched commit
        f"/repos/{REPO}":
            lambda: (200, {"default_branch": "main"}),
        f"/repos/{REPO}/commits/main?per_page=1":
            lambda: (200, {"sha": "a" * 40}),
        f"/repos/{REPO}/commits/{'a' * 40}/check-runs?per_page=100":
            lambda: (200, {"check_runs": [
                {"id": 1, "name": "gate", "conclusion": "failure"}]}),
        # drift: no drift workflow at all is itself overdue
        f"/repos/{REPO}/actions/workflows?per_page=100":
            lambda: (200, {"workflows": []}),
    })
    try:
        monitor, sink = _monitor(state)
        _wire_gh(monitor, port)
        monitor._poll_repo(REPO, [runner], registry_checks=False)
    finally:
        server.shutdown()
    classes = {a[1] for a in sink.alerts}
    for expected in ("runner_offline", "queue_stall", "gate_failure",
                     "drift_overdue"):
        assert expected in classes, f"{expected} missing: {sink.alerts}"
    offline = next(a for a in sink.alerts if a[1] == "runner_offline")
    assert "never" in offline[3], offline


def test_the_heartbeat_channel_alone_marks_a_spoke_stale(tmp_path):
    """Heartbeat-only stale detection, independent of the API channel: the
    API says the runner is online; the absence of any heartbeat alone alerts."""
    state = _hub_state(tmp_path)
    runner = _never_heartbeated(state)
    server, port = _start_fake_gh({
        f"/repos/{REPO}/actions/runners":
            lambda: (200, {"runners": [{"name": "r1", "status": "online"}]}),
    })
    try:
        monitor, sink = _monitor(state)
        _wire_gh(monitor, port)
        monitor._check_runner_status(REPO, [runner])
    finally:
        server.shutdown()
    offline = [a for a in sink.alerts if a[1] == "runner_offline"]
    assert offline, f"heartbeat-only staleness must alert: {sink.alerts}"
    assert "heartbeat stale" in offline[0][3], offline
    assert "online" not in offline[0][3], offline[0]


def test_the_api_channel_alone_detects_an_offline_runner_with_a_fresh_heartbeat(tmp_path):
    """Polling alone is sufficient (mon-channels-01): API offline + a FRESH
    heartbeat still alerts, naming the API status."""
    state = _hub_state(tmp_path)
    runner = {"name": "r1", "repo": REPO, "enrolled": True,
              "labels": ["devgate"],
              "last_heartbeat": _iso(datetime.now(timezone.utc))}
    server, port = _start_fake_gh({
        f"/repos/{REPO}/actions/runners":
            lambda: (200, {"runners": [{"name": "r1", "status": "offline"}]}),
    })
    try:
        monitor, sink = _monitor(state)
        _wire_gh(monitor, port)
        monitor._check_runner_status(REPO, [runner])
    finally:
        server.shutdown()
    offline = [a for a in sink.alerts if a[1] == "runner_offline"]
    assert offline, f"API-only detection must alert: {sink.alerts}"
    assert "API status=offline" in offline[0][3], offline[0]


def test_the_api_channel_alone_detects_a_stalled_queue(tmp_path):
    """The stalled-queue alert needs no heartbeat input at all."""
    state = _hub_state(tmp_path)
    runner = _never_heartbeated(state)
    stale = datetime.now(timezone.utc) - timedelta(hours=2)
    server, port = _start_fake_gh({
        f"/repos/{REPO}/actions/runs?per_page=50&status=queued":
            lambda: (200, {"workflow_runs": [
                {"id": 7, "name": "ci", "created_at": _iso(stale)}]}),
        f"/repos/{REPO}/actions/runs/7/jobs?per_page=100":
            lambda: (200, {"jobs": [{"labels": ["devgate"]}]}),
    })
    try:
        monitor, sink = _monitor(state)
        _wire_gh(monitor, port)
        monitor._check_queue_drain(REPO, [runner])
    finally:
        server.shutdown()
    stalls = [a for a in sink.alerts if a[1] == "queue_stall"]
    assert stalls, f"queue channel must alert without heartbeats: {sink.alerts}"
    assert "queued" in stalls[0][3] and "devgate" in stalls[0][3], stalls[0]


def test_a_runner_present_on_both_channels_and_current_alerts_nothing(tmp_path):
    """Negative control: both channels healthy — the channels are not
    alert-shaped."""
    state = _hub_state(tmp_path)
    runner = {"name": "r1", "repo": REPO, "enrolled": True,
              "labels": ["devgate"],
              "last_heartbeat": _iso(datetime.now(timezone.utc))}
    server, port = _start_fake_gh({
        f"/repos/{REPO}/actions/runners":
            lambda: (200, {"runners": [{"name": "r1", "status": "online"}]}),
    })
    try:
        monitor, sink = _monitor(state)
        _wire_gh(monitor, port)
        monitor._check_runner_status(REPO, [runner])
    finally:
        server.shutdown()
    assert not sink.alerts, sink.alerts

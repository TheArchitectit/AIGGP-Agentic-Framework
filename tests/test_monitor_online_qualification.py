# // spec: mon-online-01
"""Qualification controls for runner-online detection (DG02-U-098).

The batch-009 gap: the reviewed tests never established the COMPLETE real
dead-quadlet scenario — a runner container stops, heartbeats stop, two
heartbeat intervals pass, and the hub alerts naming the runner and its repo.
These controls bind API-offline, heartbeat-only-stale and healthy cases with
runner and repository details, and drive the dead quadlet through the REAL hub
HTTP intake with real elapsed staleness (the interval is 1s so the two
intervals are two real seconds, not a doctored clock).

No monitor logic is mocked: heartbeats travel over real HTTP into a real
HubState registry; only the GitHub API transport is a local fake.
"""
import http.client
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hub_monitor_harness import (  # noqa: E402
    _CollectSink,
    _hub_state,
    _iso,
    _start_fake_gh,
    _wire_gh,
)
from hub.config import Config  # noqa: E402
from hub.monitor import MonitorLoop  # noqa: E402
from hub.server import HubState, create_server  # noqa: E402


# --- mon-online-01 ----------------------------------------------------------


def test_an_api_offline_runner_alerts_naming_the_runner_and_repository(tmp_path):
    """API status != online raises the alert even with a fresh heartbeat,
    and the alert names both the runner and its repo."""
    state = _hub_state(tmp_path)
    runner = {"name": "r1", "enrolled": True,
              "last_heartbeat": _iso(datetime.now(timezone.utc))}
    server, port = _start_fake_gh({
        "/repos/owner/repo/actions/runners":
            lambda: (200, {"runners": [{"name": "r1", "status": "offline"}]}),
    })
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_runner_status("owner/repo", [runner])
    finally:
        server.shutdown()
    offline = [a for a in sink.alerts if a[1] == "runner_offline"]
    assert offline, f"API-offline must alert: {sink.alerts}"
    repo, _cls, name, detail = offline[0]
    assert repo == "owner/repo", f"the alert must name the repository: {offline}"
    assert name == "r1", f"the alert must name the runner: {offline}"
    assert "offline" in detail, f"the detail must carry the API status: {detail}"


def test_a_stale_heartbeat_alone_alerts_even_when_the_api_says_online(tmp_path):
    """Heartbeat-only staleness: API online, heartbeat older than two
    intervals — still an alert (either channel alone suffices)."""
    state = _hub_state(tmp_path)
    stale = datetime.now(timezone.utc) - timedelta(
        seconds=state.config.heartbeat_interval_sec * 3)
    runner = {"name": "r1", "enrolled": True, "last_heartbeat": _iso(stale)}
    server, port = _start_fake_gh({
        "/repos/owner/repo/actions/runners":
            lambda: (200, {"runners": [{"name": "r1", "status": "online"}]}),
    })
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_runner_status("owner/repo", [runner])
    finally:
        server.shutdown()
    offline = [a for a in sink.alerts if a[1] == "runner_offline"]
    assert offline, f"stale heartbeat must alert: {sink.alerts}"
    assert offline[0][2] == "r1" and offline[0][0] == "owner/repo", offline
    assert "heartbeat" in offline[0][3], offline


def test_a_healthy_runner_raises_nothing(tmp_path):
    state = _hub_state(tmp_path)
    runner = {"name": "r1", "enrolled": True,
              "last_heartbeat": _iso(datetime.now(timezone.utc))}
    server, port = _start_fake_gh({
        "/repos/owner/repo/actions/runners":
            lambda: (200, {"runners": [{"name": "r1", "status": "online"}]}),
    })
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_runner_status("owner/repo", [runner])
    finally:
        server.shutdown()
    assert not sink.alerts, f"healthy runner must raise nothing: {sink.alerts}"


def _post(port, path, body):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request("POST", path, body=json.dumps(body).encode(),
                 headers={"Content-Type": "application/json"})
    resp = conn.getresponse()
    data = json.loads(resp.read().decode())
    conn.close()
    return resp.status, data


def test_the_complete_dead_quadlet_scenario_heartbeats_stop_and_the_hub_alerts(tmp_path):
    """The scenario end to end (tests/fixtures/runner_spoke.py's provenance
    comment for mon-online-01): a real runner enrolls over real HTTP, its
    heartbeats arrive over real HTTP, the container "stops" (heartbeats stop),
    two heartbeat intervals pass on the real clock, and the hub raises an
    alert naming the runner and its repo.

    Real elapsed time is used — the interval is configured to 1s so the two
    intervals are two real seconds, not a doctored clock.
    """
    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    config.heartbeat_interval_sec = 1
    hub = create_server(config, bind=("127.0.0.1", 0))
    state = hub.hub_state
    hub_port = hub.server_address[1]
    import threading
    threading.Thread(target=hub.serve_forever, daemon=True).start()
    try:
        state.registry.add_enrollment_token("tok-once")
        state.registry.save()
        status, body = _post(hub_port, "/enroll", {
            "runner_name": "quadlet-1", "repo": "owner/repo",
            "enrollment_token": "tok-once", "labels": ["devgate"]})
        assert status == 200, body
        token = body["heartbeat_token"]
        # Real heartbeats while the container is alive.
        for _ in range(3):
            status, body = _post(hub_port, "/heartbeat", {
                "runner_name": "quadlet-1", "heartbeat_token": token})
            assert status == 200, body
            time.sleep(0.2)
        # The container stops: heartbeats stop. Two intervals pass for real.
        time.sleep(2.2)

        runner = state.registry.find_runner("quadlet-1")
        server, port = _start_fake_gh({
            "/repos/owner/repo/actions/runners":
                lambda: (200, {"runners": [{"name": "quadlet-1", "status": "online"}]}),
        })
        try:
            sink = _CollectSink()
            monitor = MonitorLoop(state, alert_sink=sink)
            _wire_gh(monitor, port)
            monitor._check_runner_status("owner/repo", [runner])
        finally:
            server.shutdown()
    finally:
        hub.shutdown()
        hub.server_close()

    offline = [a for a in sink.alerts if a[1] == "runner_offline"]
    assert offline, f"the dead quadlet must alert: {sink.alerts}"
    repo, _cls, name, detail = offline[0]
    assert repo == "owner/repo", f"the alert must name the repository: {offline}"
    assert name == "quadlet-1", f"the alert must name the runner: {offline}"
    assert "heartbeat" in detail, f"the stale heartbeat must be the named reason: {detail}"



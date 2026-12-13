# spec: mon-capacity-01
"""hub/monitor.py host-capacity check (mon-capacity-01).

The hub could not manage load because it could not see it. These controls pin
the check that reads the host sample a heartbeat now carries: a saturated
host is recorded, a quiet one is silent, and a host that has never reported a
sample is NOT treated as idle (absence is not health).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hub_monitor_harness import _CollectSink, _enroll, _hub_state  # noqa: E402
from hub.monitor import MonitorLoop  # noqa: E402


def _runner_with_capacity(tmp_path, capacity):
    state = _hub_state(tmp_path)
    runner = _enroll(state, "r1", "owner/repo", "ci-host-a")
    runner["host_capacity"] = capacity
    state.registry.save()
    return state, runner


def test_saturated_host_is_recorded(tmp_path):
    state, runner = _runner_with_capacity(tmp_path, {
        "cores": 40, "load1": 38.0, "load15": 30.0, "psi10": 50.0,
        "mem_pct": 20.0, "runners_defined": 70, "runners_running": 20,
        "runners_busy": 5,
    })
    sink = _CollectSink()
    MonitorLoop(state, alert_sink=sink)._check_host_capacity("owner/repo", [runner])

    assert len(sink.alerts) == 1, sink.alerts
    repo, check_class, name, detail = sink.alerts[0]
    assert check_class == "host_saturated"
    assert name == "r1" and repo == "owner/repo"
    assert "load1=38.0 on 40 cores" in detail, detail
    assert "5/20 runners busy" in detail, detail


def test_quiet_host_is_silent(tmp_path):
    state, runner = _runner_with_capacity(tmp_path, {
        "cores": 40, "load1": 8.0, "load15": 9.0, "psi10": 1.0,
        "mem_pct": 20.0, "runners_defined": 70, "runners_running": 20,
        "runners_busy": 5,
    })
    sink = _CollectSink()
    MonitorLoop(state, alert_sink=sink)._check_host_capacity("owner/repo", [runner])
    assert sink.alerts == []


def test_host_that_never_reported_is_not_called_healthy(tmp_path):
    state, runner = _runner_with_capacity(tmp_path, None)
    sink = _CollectSink()
    MonitorLoop(state, alert_sink=sink)._check_host_capacity("owner/repo", [runner])
    assert sink.alerts == [], "an absent sample must not be fabricated into health"

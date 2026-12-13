# spec: mon-capacity-01
"""The host-capacity sample's round trip over HTTP (mon-capacity-01).

The budget is only useful if it survives the JSON boundary: a malformed sample
is refused without discarding the last good one, an omitted sample leaves the
stored one alone, and a saturated host is told to keep only its busy runners.
The fixture is the same live hub the enroll/heartbeat tests use.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_hub_enroll_heartbeat import HubFixture  # noqa: E402


def test_host_capacity_rides_the_heartbeat_and_returns_a_budget(tmp_path):
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.post("/enroll", {"runner_name": "r1", "repo": "OWNER/REPO",
                                          "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200, body
        hb_token = body["heartbeat_token"]
        cap = {"cores": 40, "load1": 38.0, "load15": 30.0, "psi10": 50.0,
               "mem_pct": 20.0, "runners_defined": 70, "runners_running": 20,
               "runners_busy": 5}

        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "disk_ok": True, "podman_ok": True, "host_capacity": cap})
        assert code == 200, body
        assert body["capacity"]["runner_slots"] == 5, body
        assert "saturated" in body["capacity"]["reason"]
        stored = hub.state.registry.find_runner("r1")
        assert stored["host_capacity"]["cores"] == 40
        assert stored["host_capacity"]["runners_busy"] == 5

        # A malformed sample is refused and cannot overwrite the last good one.
        bad = dict(cap, psi10=500)
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "host_capacity": bad})
        assert code == 400, body
        assert hub.state.registry.find_runner("r1")["host_capacity"]["cores"] == 40

        # An older helper that says nothing leaves the stored sample alone and
        # gets no budget back (the hub has no fresh sample to budget from).
        code, body = hub.post("/heartbeat", {"runner_name": "r1",
                                             "heartbeat_token": hb_token})
        assert code == 200, body
        assert "capacity" not in body
        assert hub.state.registry.find_runner("r1")["host_capacity"]["cores"] == 40
    finally:
        hub.close()

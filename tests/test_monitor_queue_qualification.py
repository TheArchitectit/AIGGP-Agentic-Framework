# // spec: mon-queue-01
"""Qualification controls for the queue-drain contract (DG02-U-099).

The batch-009 finding, measured: a 45-minute-old queued run raised the SAME
alert with a registered runner and with an empty runner list, and the detail
named no label; the threshold was one global number. These controls bind the
sealed clauses: registered-label matching (matched / unmatched / unknown-label
/ multiple-runner / threshold-boundary), per-repository thresholds, and the
alert details the scenario names — repo, run, label, and age.

Real MonitorLoop and real GitHubClient against the local fake GitHub API
harness (tests/hub_monitor_harness.py) — no mocks of monitor logic.
"""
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

FULL_SHA = "0123456789abcdef0123456789abcdef01234567"


def _queue_state(tmp_path, **over) -> HubState:
    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    config.queue_threshold_min = 30.0
    for key, value in over.items():
        setattr(config, key, value)
    return HubState(config)


def _queued_run(run_id=12345, minutes=45, name="CI"):
    return {"id": run_id, "name": name,
            "created_at": _iso(datetime.now(timezone.utc) - timedelta(minutes=minutes))}


def _routes(repo, run, jobs):
    return {
        f"/repos/{repo}/actions/runs?per_page=50&status=queued":
            lambda: (200, {"workflow_runs": [run]}),
        f"/repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100":
            lambda: (200, {"jobs": jobs}),
    }


# --- mon-queue-01 / runner capability ---------------------------------------


def test_completed_rootless_job_on_nonrootless_runner_alerts(tmp_path):
    state = _queue_state(tmp_path)
    runner = {"name": "rootful", "labels": ["devgate-podman"],
              "podman_ok": True, "podman_rootless": False}
    run = {"id": 991, "name": "CI", "created_at": _iso(datetime.now(timezone.utc))}
    server, port = _start_fake_gh({
        "/repos/owner/repo/actions/runs?per_page=10&status=completed":
            lambda: (200, {"workflow_runs": [run]}),
        "/repos/owner/repo/actions/runs/991/jobs?per_page=100":
            lambda: (200, {"jobs": [{"id": 1, "runner_name": "rootful",
                                      "labels": ["self-hosted", "rootless-podman"],
                                      "status": "completed", "conclusion": "failure"}]}),
    })
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_podman_capability("owner/repo", [runner])
    finally:
        server.shutdown()
        server.server_close()
    assert len(sink.alerts) == 1
    assert sink.alerts[0][1] == "runner_capability_mismatch"
    assert sink.alerts[0][2] == "991:rootful"
    assert "requires rootless-podman" in sink.alerts[0][3]
    assert "false" in sink.alerts[0][3]


def test_unknown_rootless_capability_alerts_as_unknown(tmp_path):
    from hub.monitor_policies import podman_capability_mismatches
    assignments = [{"runner_name": "unknown", "labels": {"rootless-podman"}}]
    runners = [{"name": "unknown", "labels": ["rootless-podman"],
                "podman_rootless": None}]
    mismatches = podman_capability_mismatches("owner/repo", runners, assignments)
    assert mismatches == [("unknown", "job requires rootless-podman but runner capability is unknown")]


def test_rootless_capability_match_and_missing_runner_mapping_do_not_alert(tmp_path):
    state = _queue_state(tmp_path)
    runs = [{"id": 992, "name": "CI", "created_at": _iso(datetime.now(timezone.utc))}]
    server, port = _start_fake_gh({
        "/repos/owner/repo/actions/runs?per_page=10&status=completed":
            lambda: (200, {"workflow_runs": runs}),
        "/repos/owner/repo/actions/runs/992/jobs?per_page=100":
            lambda: (200, {"jobs": [
                {"id": 1, "runner_name": "capable", "labels": ["rootless-podman"],
                 "status": "completed", "conclusion": "success"},
                {"id": 2, "labels": ["rootless-podman"],
                 "status": "completed", "conclusion": "success"},
            ]}),
    })
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_podman_capability("owner/repo", [
            {"name": "capable", "labels": ["rootless-podman"], "podman_rootless": True},
            {"name": "unknown", "labels": ["rootless-podman"], "podman_rootless": None},
        ])
    finally:
        server.shutdown()
        server.server_close()
    assert not sink.alerts


# --- mon-queue-01 -----------------------------------------------------------


def test_a_queued_run_for_a_registered_label_alerts_naming_repo_run_label_and_age(tmp_path):
    """Matched case: the run's job labels name a registered runner label.

    The alert must carry the four details the requirement names — repo, run,
    label, and age — not just a stall announcement."""
    state = _queue_state(tmp_path)
    runners = [{"name": "r1", "labels": ["devgate"]}]

    server, port = _start_fake_gh(_routes("owner/repo", _queued_run(),
                                          [{"id": 1, "labels": ["devgate"]}]))
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/repo", runners)
    finally:
        server.shutdown()

    stalls = [a for a in sink.alerts if a[1] == "queue_stall"]
    assert stalls, f"expected queue_stall for a registered label, got {sink.alerts}"
    repo, _cls, run_ref, detail = stalls[0]
    joined = f"{repo} {run_ref} {detail}"
    assert repo == "owner/repo", joined
    assert "12345" in joined, f"run id must be named: {joined}"
    assert "CI" in joined, f"run name must be named: {joined}"
    assert "devgate" in joined, f"the registered label must be named: {joined}"
    assert "45" in joined, f"the age must be named: {joined}"


def test_an_empty_runner_list_raises_no_queue_alert(tmp_path):
    """The batch-009 defect: the same alert appeared with an empty runner
    list. Nothing is registered, so nothing is queued for a registered
    label — the check must stay silent."""
    state = _queue_state(tmp_path)
    server, port = _start_fake_gh(_routes("owner/repo", _queued_run(),
                                          [{"id": 1, "labels": ["devgate"]}]))
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/repo", [])
    finally:
        server.shutdown()
    assert not sink.alerts, f"no registered labels means no queue_stall: {sink.alerts}"


def test_a_queued_run_for_an_unregistered_label_does_not_alert(tmp_path):
    """Unknown-label case: the run names labels, but none of them is
    registered for this repo — some other runner class will drain it."""
    state = _queue_state(tmp_path)
    runners = [{"name": "r1", "labels": ["devgate"]}]
    server, port = _start_fake_gh(_routes("owner/repo", _queued_run(),
                                          [{"id": 1, "labels": ["windows-latest"]}]))
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/repo", runners)
    finally:
        server.shutdown()
    assert not sink.alerts, f"unregistered label must not raise queue_stall: {sink.alerts}"


def test_a_queued_run_whose_jobs_carry_no_labels_is_not_attributed(tmp_path):
    """Unmatched case: a run whose jobs expose no labels at all cannot be
    attributed to a registered runner label. The check says nothing rather
    than inventing a match."""
    state = _queue_state(tmp_path)
    runners = [{"name": "r1", "labels": ["devgate"]}]
    server, port = _start_fake_gh(_routes("owner/repo", _queued_run(), [{"id": 1}]))
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/repo", runners)
    finally:
        server.shutdown()
    assert not sink.alerts, f"an unlabeled run must not raise queue_stall: {sink.alerts}"


def test_the_matching_label_is_named_when_several_runners_are_registered(tmp_path):
    """Multiple-runner case: two registered runners carry different labels;
    the alert names the label the run actually targets."""
    state = _queue_state(tmp_path)
    runners = [{"name": "r1", "labels": ["devgate"]},
               {"name": "r2", "labels": ["gpu"]}]
    server, port = _start_fake_gh(_routes("owner/repo", _queued_run(),
                                          [{"id": 1, "labels": ["gpu"]}]))
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/repo", runners)
    finally:
        server.shutdown()
    stalls = [a for a in sink.alerts if a[1] == "queue_stall"]
    assert stalls, f"expected queue_stall, got {sink.alerts}"
    detail = stalls[0][3]
    assert "gpu" in detail, f"the matched label must be named: {detail}"
    assert "devgate" not in detail, f"an unmatched label must not be named: {detail}"


def test_the_threshold_boundary_alerts_at_the_threshold_and_not_just_under(tmp_path):
    """Threshold-boundary case (scenario: 'queued for 30 minutes' alerts):
    age == threshold alerts; one second under does not."""
    state = _queue_state(tmp_path)
    runners = [{"name": "r1", "labels": ["devgate"]}]

    at = {"id": 1, "name": "CI", "created_at": _iso(
        datetime.now(timezone.utc) - timedelta(seconds=1800))}
    under = {"id": 2, "name": "CI", "created_at": _iso(
        datetime.now(timezone.utc) - timedelta(seconds=1790))}
    routes = {
        "/repos/owner/repo/actions/runs?per_page=50&status=queued":
            lambda: (200, {"workflow_runs": [under, at]}),
        "/repos/owner/repo/actions/runs/1/jobs?per_page=100":
            lambda: (200, {"jobs": [{"id": 1, "labels": ["devgate"]}]}),
        "/repos/owner/repo/actions/runs/2/jobs?per_page=100":
            lambda: (200, {"jobs": [{"id": 2, "labels": ["devgate"]}]}),
    }
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/repo", runners)
    finally:
        server.shutdown()
    stalls = [a for a in sink.alerts if a[1] == "queue_stall"]
    assert len(stalls) == 1, f"exactly the at-threshold run alerts: {sink.alerts}"
    assert stalls[0][2] == "1", f"the at-threshold run (id 1) must alert: {stalls[0]}"


def test_a_per_repository_threshold_override_replaces_the_default(tmp_path):
    """mon-queue-01: 'default 30 minutes, per-repo override'. A repo with a
    60-minute override must not alert on a 45-minute stall, while the default
    threshold still applies to every other repo."""
    state = _queue_state(tmp_path, queue_threshold_min_by_repo={"owner/big": 60.0})
    runners = [{"name": "r1", "labels": ["devgate"]}]
    run = _queued_run(minutes=45)

    server, port = _start_fake_gh(_routes("owner/big", run,
                                          [{"id": 1, "labels": ["devgate"]}]))
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/big", runners)
    finally:
        server.shutdown()
    assert not sink.alerts, \
        f"45m is under owner/big's 60m override: {sink.alerts}"

    server, port = _start_fake_gh(_routes("owner/other", run,
                                          [{"id": 1, "labels": ["devgate"]}]))
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_queue_drain("owner/other", runners)
    finally:
        server.shutdown()
    assert any(a[1] == "queue_stall" for a in sink.alerts), \
        f"the default 30m threshold still applies to owner/other: {sink.alerts}"



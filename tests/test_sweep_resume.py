"""Synthetic durable-sweep tests; no network or production identifiers.

sweep-02..04 (openspec/changes/qualify-sweep-hardening): the durable
progress, the reach-vs-scan accounting, and the coverage-completeness
contract — the resume, checkpoint, blind-spot and findings controls below
are the change's synthetic-evidence suite (its task 2.1).
"""
# spec: sweep-02, sweep-03, sweep-04
from __future__ import annotations

import json
import os
import stat
import sys
import subprocess
from types import SimpleNamespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hub.sweep import RateLimited, ResumableSweep, sweep_exit_code
from hub.monitor import MonitorLoop
from hub.github_client import GitHubClient
from hub_monitor_harness import _enroll, _hub_state


class Clock:
    def __init__(self, now=1000.0):
        self.now = now
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def limited(not_before=1005.0):
    info = SimpleNamespace(classification="SECONDARY")
    return SimpleNamespace(attempts=1, not_before=not_before, rate_limit=info,
                           rate_limits=[{"classification": "SECONDARY", "status": 429,
                                         "remaining": 9, "reset": None, "retry_after": 5,
                                         "evidence": "header"}], identity_readbacks=[])


def test_interrupted_pass_resumes_only_unfinished_work(tmp_path):
    clock = Clock()
    checkpoint = tmp_path / "checkpoint.json"
    report = tmp_path / "report.json"
    calls = []

    def first(repo):
        calls.append(repo)
        if repo == "owner/b":
            raise RateLimited(limited())
        return {"state": "scanned"}

    first_result = ResumableSweep(checkpoint, report, clock=clock.time).run(
        ["owner/a", "owner/b", "owner/c"],
        ["owner/a", "owner/b", "owner/c"], first,
        reach_identity="synthetic-registry")
    assert (first_result["declared"], first_result["reached"], first_result["scanned"]) == (3, 3, 1)
    assert first_result["coverage_complete"] is False
    assert first_result["unfinished"] == ["owner/b", "owner/c"]
    assert sweep_exit_code(first_result) == 4
    assert calls == ["owner/a", "owner/b"]

    second_calls = []

    def second(repo):
        second_calls.append(repo)
        return {"state": "scanned"}

    second_result = ResumableSweep(checkpoint, report, clock=clock.time).run(
        ["owner/a", "owner/b", "owner/c"],
        ["owner/a", "owner/b", "owner/c"], second,
        reach_identity="synthetic-registry")
    assert second_calls == []
    assert clock.sleeps == []
    assert second_result["coverage_complete"] is False
    clock.now = 1005.0
    second_result = ResumableSweep(checkpoint, report, clock=clock.time).run(
        ["owner/a", "owner/b", "owner/c"],
        ["owner/a", "owner/b", "owner/c"], second,
        reach_identity="synthetic-registry")
    assert second_calls == ["owner/b", "owner/c"]
    assert clock.sleeps == []
    assert second_result["coverage_complete"] is True
    assert sweep_exit_code(second_result) == 0


def test_changed_declaration_starts_new_cycle_and_names_change(tmp_path):
    checkpoint = tmp_path / "checkpoint.json"
    report = tmp_path / "report.json"
    sweep = ResumableSweep(checkpoint, report, clock=lambda: 10)
    sweep.run(["owner/a"], ["owner/a"], lambda _: {"state": "scanned"},
              reach_identity="synthetic-registry")
    result = ResumableSweep(checkpoint, report, clock=lambda: 10).run(
        ["owner/a", "owner/new"], ["owner/a", "owner/new"],
        lambda _: {"state": "scanned"}, reach_identity="synthetic-registry")
    assert result["coverage_complete"] is True
    assert result["declaration_change"]["added"] == ["owner/new"]
    assert result["declaration_change"]["removed"] == []


def test_completed_same_inputs_start_a_new_cycle_without_change_record(tmp_path):
    checkpoint = tmp_path / "checkpoint.json"
    report = tmp_path / "report.json"
    sweep = ResumableSweep(checkpoint, report, clock=lambda: 10)
    first = sweep.run(["owner/a"], ["owner/a"], lambda _: {"state": "scanned"},
                      reach_identity="synthetic-registry")
    second = ResumableSweep(checkpoint, report, clock=lambda: 10).run(
        ["owner/a"], ["owner/a"], lambda _: {"state": "findings"},
        reach_identity="synthetic-registry")
    assert first["coverage_complete"] is True
    assert second["coverage_complete"] is True
    assert second["scanned"] == 1
    assert "declaration_change" not in second


def test_fresh_python_process_resumes_after_recorded_global_wait(tmp_path):
    checkpoint = tmp_path / "checkpoint.json"
    report = tmp_path / "report.json"
    clock = Clock()
    first = ResumableSweep(checkpoint, report, clock=clock.time).run(
        ["owner/a", "owner/b"], ["owner/a", "owner/b"],
        lambda repo: (_ for _ in ()).throw(RateLimited(limited()))
        if repo == "owner/a" else {"state": "scanned"},
        reach_identity="synthetic-registry")
    assert first["coverage_complete"] is False
    code = (
        "import json, sys; "
        "from hub.sweep import ResumableSweep; "
        "p=sys.argv[1]; r=sys.argv[2]; "
        "out=ResumableSweep(p,r,clock=lambda:1005).run("
        "['owner/a','owner/b'],['owner/a','owner/b'],"
        "lambda name:{'state':'scanned'},reach_identity='synthetic-registry'); "
        "print(json.dumps(out))"
    )
    completed = subprocess.run([sys.executable, "-c", code, str(checkpoint), str(report)],
                               cwd=Path(__file__).resolve().parent.parent,
                               check=True, capture_output=True, text=True)
    resumed = json.loads(completed.stdout)
    assert resumed["coverage_complete"] is True
    assert resumed["scanned"] == 2


def test_unreachable_and_failed_entries_remain_named(tmp_path):
    checkpoint = tmp_path / "checkpoint.json"
    report = tmp_path / "report.json"
    def fail(repo):
        if repo == "owner/reached-fails":
            raise RuntimeError("raw details must not persist")
        return {"state": "scanned"}
    result = ResumableSweep(checkpoint, report, clock=lambda: 1).run(
        ["owner/reached-fails", "owner/outside", "owner/ok"],
        ["owner/reached-fails", "owner/ok"], fail,
        reach_identity="synthetic-registry")
    assert result["coverage_complete"] is False
    assert result["unfinished"] == ["owner/reached-fails"]
    assert result["unreachable"] == ["owner/outside"]
    text = checkpoint.read_text()
    assert "raw details" not in text


def test_checkpoint_and_report_are_0600_and_credential_free(tmp_path):
    checkpoint = tmp_path / "checkpoint.json"
    report = tmp_path / "report.json"
    result = ResumableSweep(checkpoint, report, clock=lambda: 1).run(
        ["owner/a"], ["owner/a"], lambda _: {"state": "findings", "locations": []},
        reach_identity="synthetic-registry")
    assert result["coverage_complete"] is True
    assert stat.S_IMODE(os.stat(checkpoint).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(report).st_mode) == 0o600
    persisted = json.loads(checkpoint.read_text())
    assert "token" not in json.dumps(persisted).lower()


def test_monitor_runs_registry_alerts_for_later_repo_when_first_repo_is_limited(tmp_path):
    state = _hub_state(tmp_path)
    _enroll(state, "runner-a", "owner/a")
    _enroll(state, "runner-b", "owner/b")
    monitor = MonitorLoop(state)
    monitor.client = GitHubClient("http://127.0.0.1:1", "fixture", backoff_max=0)
    registry_calls = []
    monitor._run_registry_checks = lambda repo, runners: registry_calls.append(repo)
    first = {"done": False}

    def fake_poll(repo, runners, *, registry_checks=True):
        monitor.client.begin_repository()
        if repo == "owner/a" and not first["done"]:
            first["done"] = True
            monitor.client.repository_exhausted = True
            monitor.client.last_result = limited()

    monitor._poll_repo = fake_poll
    monitor.poll_cycle()
    assert registry_calls == ["owner/a", "owner/b"]
    report = json.loads((tmp_path / "hubdata" / "github-sweep-report.json").read_text())
    assert report["coverage_complete"] is False
    assert report["unfinished"] == ["owner/a", "owner/b"]


def test_sweep_04_six_repository_blind_spot_fails_coverage(tmp_path):
    """sweep-04 scenario: a six-repository blind spot fails coverage.

    Six declared project entries, limiting on the first: the pass returns
    exit 4 with `coverage_complete=false`, all six are named unfinished,
    and the checkpoint keeps the cursor resumable. A later pass that
    finishes everything from the checkpoint may then set
    `coverage_complete=true` — and a complete pass WITH findings returns
    exit 1, never clean success and never a coverage claim (sweep-04
    scenarios: resume, findings-do-not-erase-coverage).
    """
    declared = [f"owner/p{i}" for i in range(6)]
    checkpoint = tmp_path / "checkpoint.json"
    report = tmp_path / "report.json"
    now = [1.0]
    sweep = ResumableSweep(checkpoint, report, clock=lambda: now[0])

    limited_result = SimpleNamespace(attempts=2, not_before=99.0,
                                     rate_limit={"classification": "SECONDARY"})

    def limited_scan(name):
        raise RateLimited(limited_result)

    first = sweep.run(declared, declared, limited_scan,
                      reach_identity="synthetic-registry")
    assert first["coverage_complete"] is False
    assert sorted(first["unfinished"]) == sorted(declared), first["unfinished"]
    assert sweep_exit_code(first) == 4, first
    persisted = json.loads(report.read_text())
    assert persisted["coverage_complete"] is False

    # The later pass, after the recorded wait/reset: no limiting, one
    # repository reports findings — the coverage completes and the findings
    # remain a cleanliness result.
    now[0] = 100.0

    def findings_scan(name):
        if name == "owner/p2":
            return {"state": "findings", "locations": ["README.md"]}
        return {"state": "clean"}

    second = sweep.run(declared, declared, findings_scan,
                       reach_identity="synthetic-registry")
    assert second["coverage_complete"] is True, second
    assert second["unfinished"] == []
    assert sweep_exit_code(second) == 1, "findings with complete coverage: exit 1"
    states = {r["name"]: r["state"] for r in second["repos"]}
    assert states["owner/p2"] == "findings"

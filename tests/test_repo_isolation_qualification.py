# // spec: coh-int-07
"""DG02-U-084 qualification — per-repository fleet independence (coh-int-07).

The sealed gap: "A two-repository isolation control, including empty watched
branches, needs row-bound proof."

Controls, over the real poll machinery (real registry with two repo-scoped
runners, real MonitorLoop, real HTTP transport) and the real alert channel
(real GitHubIssueNotifier against a local fake issues API):

  * two registered repositories are polled INDEPENDENTLY — repo A's coherence
    failure alerts under A only; B never borrows A's result;
  * each repo consumes its OWN workflow conclusion and its OWN watched
    branches (a failure on an unwatched branch does not alert);
  * empty watched branches record an explicit NO-OP (never a pass);
  * alert deduplication follows the existing (repo, check-class, runner) key.
"""
import json
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hub_monitor_harness import (  # noqa: E402
    _CollectSink,
    _enroll,
    _hub_state,
    _start_fake_gh,
    _wire_gh,
)
from hub.alerts import GitHubIssueNotifier  # noqa: E402
from hub.monitor import MonitorLoop  # noqa: E402


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

REPO_A = "owner/alpha"
REPO_B = "owner/beta"


def _healthy_routes(repo: str, coherence_check: dict,
                    coherence_run: dict, branches=("main",)) -> dict:
    sha = "b" * 40
    routes = {
        f"/repos/{repo}": lambda: (200, {"default_branch": "main"}),
        f"/repos/{repo}/actions/runners":
            lambda: (200, {"runners": [{"name": "r", "status": "online"}]}),
        f"/repos/{repo}/actions/runs?per_page=50&status=queued":
            lambda: (200, {"workflow_runs": []}),
        f"/repos/{repo}/actions/workflows?per_page=100":
            lambda: (200, {"workflows": [
                {"id": 1, "name": "spec-coherence-gate"}]}),
        f"/repos/{repo}/actions/workflows/1/runs?per_page=100":
            lambda: (200, {"workflow_runs": [coherence_run]}),
    }
    for branch in branches:
        routes[f"/repos/{repo}/commits/{branch}?per_page=1"] = \
            lambda: (200, {"sha": sha})
    routes[f"/repos/{repo}/commits/{sha}/check-runs?per_page=100"] = \
        lambda: (200, {"check_runs": [coherence_check]})
    return routes


def _coherent_state(tmp_path, watched=("main",)):
    state = _hub_state(tmp_path)
    state.config.watched_branches = list(watched)
    _enroll(state, "ra", REPO_A)
    _enroll(state, "rb", REPO_B)
    return state


def test_two_registered_repositories_are_polled_independently(tmp_path):
    """coh-int-07 scenario 1: hub iterates its registered repositories, each
    with its own repo-scoped runner, and consumes each repo's own conclusion —
    A's failure alerts under A, never under B."""
    state = _coherent_state(tmp_path)
    failing = {"id": 1, "name": "spec-coherence-gate", "conclusion": "failure"}
    passing = {"id": 1, "name": "spec-coherence-gate", "conclusion": "success"}
    routes = {}
    routes.update(_healthy_routes(REPO_A, failing,
                                  {"head_branch": "main", "conclusion": "failure",
                                   "completed_at": _now_iso(),
                                   "html_url": "https://example.invalid/a"}))
    routes.update(_healthy_routes(REPO_B, passing,
                                  {"head_branch": "main", "conclusion": "success",
                                   "completed_at": _now_iso(),
                                   "html_url": "https://example.invalid/b"}))
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._poll_enrolled_repositories()
    finally:
        server.shutdown()
    coherence = [a for a in sink.alerts if a[1].startswith("coherence")]
    under_a = [a for a in coherence if a[0] == REPO_A]
    under_b = [a for a in coherence if a[0] == REPO_B]
    assert under_a, f"repo A's own failure must alert under A: {sink.alerts}"
    assert any(a[1] == "coherence_failure" for a in under_a), under_a
    assert not under_b, f"repo B must never borrow A's result: {under_b}"


def test_each_repo_consumes_its_own_watched_branches_only(tmp_path):
    """Watched-branch scope: a coherence failure on a branch the fleet does
    not watch is not this repo's finding."""
    state = _coherent_state(tmp_path, watched=("main",))
    routes = {}
    # A fails on the UNWATCHED branch only.
    unwatched_sha = "c" * 40
    routes[f"/repos/{REPO_A}"] = lambda: (200, {"default_branch": "main"})
    routes[f"/repos/{REPO_A}/actions/runners"] = \
        lambda: (200, {"runners": [{"name": "r", "status": "online"}]})
    routes[f"/repos/{REPO_A}/actions/runs?per_page=50&status=queued"] = \
        lambda: (200, {"workflow_runs": []})
    routes[f"/repos/{REPO_A}/actions/workflows?per_page=100"] = \
        lambda: (200, {"workflows": [{"id": 1, "name": "spec-coherence-gate"}]})
    routes[f"/repos/{REPO_A}/actions/workflows/1/runs?per_page=100"] = \
        lambda: (200, {"workflow_runs": [
            {"head_branch": "main", "conclusion": "success",
             "completed_at": _now_iso()}]})
    routes[f"/repos/{REPO_A}/commits/main?per_page=1"] = \
        lambda: (200, {"sha": "d" * 40})
    routes[f"/repos/{REPO_A}/commits/{'d' * 40}/check-runs?per_page=100"] = \
        lambda: (200, {"check_runs": [
            {"id": 1, "name": "spec-coherence-gate", "conclusion": "success"}]})
    routes[f"/repos/{REPO_A}/commits/feature?per_page=1"] = \
        lambda: (200, {"sha": unwatched_sha})
    routes[f"/repos/{REPO_A}/commits/{unwatched_sha}/check-runs?per_page=100"] = \
        lambda: (200, {"check_runs": [
            {"id": 2, "name": "spec-coherence-gate", "conclusion": "failure"}]})
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_spec_coherence(REPO_A)
    finally:
        server.shutdown()
    assert not [a for a in sink.alerts if a[0] == REPO_A], sink.alerts

    # Negative control: the same failure on the WATCHED branch alerts.
    routes[f"/repos/{REPO_A}/commits/main?per_page=1"] = \
        lambda: (200, {"sha": unwatched_sha})
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_spec_coherence(REPO_A)
    finally:
        server.shutdown()
    assert any(a[1] == "coherence_failure" for a in sink.alerts), sink.alerts


def test_empty_watched_branches_record_an_explicit_no_op_not_a_pass(tmp_path):
    """'records an explicit no-op (not a pass) where none are configured' —
    the hub says so by name instead of reading green."""
    state = _coherent_state(tmp_path, watched=())
    routes = {}
    routes.update(_healthy_routes(
        REPO_A, {"id": 1, "name": "spec-coherence-gate", "conclusion": "success"},
        {"head_branch": "main", "conclusion": "success"}))
    server, port = _start_fake_gh(routes)
    try:
        sink = _CollectSink()
        monitor = MonitorLoop(state, alert_sink=sink)
        _wire_gh(monitor, port)
        monitor._check_spec_coherence(REPO_A)
    finally:
        server.shutdown()
    classes = [a[1] for a in sink.alerts]
    assert "coherence_unconfigured" in classes, sink.alerts
    unconfigured = next(a for a in sink.alerts
                        if a[1] == "coherence_unconfigured")
    assert "no-op" in unconfigured[3] and "not a pass" in unconfigured[3], unconfigured
    assert "coherence_failure" not in classes and "coherence_absent" not in classes


def test_alert_deduplication_follows_the_repo_check_class_runner_key(tmp_path):
    """The existing dedupe key: (repo, check-class, runner). One open issue
    per key per repo — and the SAME class+runner in another repo is a second
    issue, not a deduped-away alert."""
    state = _hub_state(tmp_path)

    class IssueAPI(BaseHTTPRequestHandler):
        created = []
        comments = []

        def log_message(self, *args):
            pass

        def do_GET(self):
            # The search endpoint: the in-process dedupe cache usually answers
            # first; an empty result here exercises the re-search path only.
            self._send({"total_count": 0, "items": []})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(length) or b"{}")
            parts = [p for p in self.path.split("/") if p]
            repo = "/".join(parts[1:3]) if len(parts) >= 3 else "?"
            if parts[-1] == "comments":
                IssueAPI.comments.append((repo, payload))
                self._send({})
                return
            number = len(IssueAPI.created) + 1
            IssueAPI.created.append({
                "repo": repo, "number": number,
                "title": payload.get("title", ""),
                "state": "open"})
            self._send({"number": number})

        def _send(self, body):
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    IssueAPI.created = []
    IssueAPI.comments = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), IssueAPI)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        notifier = GitHubIssueNotifier(
            api_base=f"http://127.0.0.1:{server.server_address[1]}",
            token="tok", alerts_dir=str(tmp_path / "alerts"))
        # Same key twice -> ONE issue (recurrence comments, does not re-file).
        notifier.raise_alert(REPO_A, "coherence_failure", "spec-coherence-gate", "d1")
        notifier.raise_alert(REPO_A, "coherence_failure", "spec-coherence-gate", "d2")
        # Same class+runner under ANOTHER repo -> a second issue (repo-scoped).
        notifier.raise_alert(REPO_B, "coherence_failure", "spec-coherence-gate", "d3")
    finally:
        server.shutdown()
    titles = [i["title"] for i in IssueAPI.created]
    assert len(IssueAPI.created) == 2, IssueAPI.created
    assert titles[0] == titles[1], titles
    assert {i["repo"] for i in IssueAPI.created} == {REPO_A, REPO_B}, IssueAPI.created
    # The JSONL audit log records every alert regardless of channel outcome.
    log_lines = (tmp_path / "alerts" / "alerts.jsonl").read_text().splitlines() \
        if (tmp_path / "alerts" / "alerts.jsonl").exists() else []
    if not log_lines:
        log_files = list((tmp_path / "alerts").glob("*.jsonl")) if \
            (tmp_path / "alerts").exists() else []
        log_lines = log_files[0].read_text().splitlines() if log_files else []
    assert len(log_lines) == 3, log_lines

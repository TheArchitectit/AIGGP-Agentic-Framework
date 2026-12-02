"""Behavioral regression tests for installation reach and truthful reports."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from scripts.hub_alert import feed_item  # noqa: E402
from scripts.installation_reach import ReachUnavailable, snapshot  # noqa: E402
from hub.github_client import GitHubClient  # noqa: E402
from test_secret_scan_fleet import Fleet  # noqa: E402


def reach_file(tmp_path, names):
    path = tmp_path / "reach.json"
    path.write_text(json.dumps({
        "schema_version": 1, "token_mode": "app", "tier": "T1",
        "reach_identity": "app:T1:fixture", "repositories": names,
        "repository_count": len(names), "rate_limit_classifications": [],
    }), encoding="utf-8")
    return path


def test_scoped_clean_report_and_feed_are_reachable_and_token_free(tmp_path):
    fleet = Fleet(tmp_path)
    fleet.repo("alpha")
    key = str(fleet.origins / "alpha").lstrip("/")
    result, report = fleet.run_report(
        fleet.declare(fleet.url("alpha")), "--reach", str(reach_file(tmp_path, [key])))
    assert result.returncode == 0, result.stderr
    assert report["declared"] == report["reached"] == report["scanned"] == 1
    assert report["coverage_complete"] is True
    item = feed_item(report)
    assert item["coverage_complete"] is True
    assert "repositories" not in json.dumps(item)
    assert "token" not in json.dumps(item).casefold()


def test_all_outside_reach_is_not_clean(tmp_path):
    fleet = Fleet(tmp_path)
    fleet.repo("alpha")
    result, report = fleet.run_report(
        fleet.declare("https://github.com/owner/alpha"),
        "--reach", str(reach_file(tmp_path, ["other/alpha"])))
    assert result.returncode != 0
    assert report["reached"] == report["scanned"] == 0
    assert report["coverage_complete"] is False
    assert report["repos"][0]["state"] == "unreachable_by_construction"


def test_mixed_finding_and_unfinished_remains_incomplete_and_retains_finding(tmp_path):
    fleet = Fleet(tmp_path)
    fleet.repo("leaky", leaky=True)
    missing = "file:///nonexistent/devgate-missing.git"
    keys = [str(fleet.origins / "leaky").lstrip("/"), "nonexistent/devgate-missing"]
    result, report = fleet.run_report(
        fleet.declare(fleet.url("leaky"), missing),
        "--reach", str(reach_file(tmp_path, keys)))
    assert result.returncode != 0
    assert report["coverage_complete"] is False
    assert report["scanned"] == 1
    assert report["unfinished"] == ["devgate-missing"]
    assert report["repos"][0]["state"] == "findings"


def test_duplicate_membership_cannot_be_presented_as_authoritative():
    class Result:
        status, exhausted, rate_limits, rate_limit, not_before = 200, False, [], None, None
        body = {"total_count": 2, "repositories": [{"full_name": "o/a"}, {"full_name": "o/a"}]}

    class Client:
        def request_with_backoff(self, *_args, **_kwargs):
            return Result()

    with pytest.raises(ReachUnavailable, match="count"):
        snapshot(Client(), token_mode="app", tier="T1")


def test_missing_authoritative_total_and_selected_mode_mismatch_are_unknown():
    class Result:
        status, exhausted, rate_limits, rate_limit, not_before = 200, False, [], None, None
        body = {"repositories": [{"full_name": "o/a"}]}

    class Client:
        def request_with_backoff(self, *_args, **_kwargs):
            return Result()

    with pytest.raises(ReachUnavailable, match="total_count"):
        snapshot(Client(), token_mode="app", tier="T1")
    with pytest.raises(ReachUnavailable, match="credential"):
        snapshot(Client(), token_mode="workflow", tier="T2")


def test_loopback_client_snapshot_preserves_transport_classification(tmp_path):
    # This calls the real stdlib GitHubClient request path against a loopback
    # server, rather than a mocked client method, to cover HTTP response shape.
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            payload = json.dumps({"total_count": 1, "repositories": [{"full_name": "Owner/Repo"}]}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(payload))); self.end_headers(); self.wfile.write(payload)
        def log_message(self, *_args): pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = GitHubClient(f"http://127.0.0.1:{server.server_address[1]}", "fixture")
        document = snapshot(client, token_mode="app", tier="T1")
        assert document["repositories"] == ["Owner/Repo"]
    finally:
        server.shutdown(); server.server_close()


def test_six_declared_repositories_rate_limited_are_all_named_and_unfetched(tmp_path):
    """The bounded 429 path is a real CLI result, not a mocked fleet verdict."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import os
    import subprocess
    import threading

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(429)
            self.send_header("Retry-After", "3600")
            self.end_headers()
        def log_message(self, *_args): pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    declared = tmp_path / "declared.txt"
    urls = [f"https://github.com/owner-{i}/shared-repo" for i in range(6)]
    declared.write_text("\n".join(urls) + "\n", encoding="utf-8")
    out = tmp_path / "reach.json"
    error = tmp_path / "reach-error.json"
    env = {**os.environ, "GH_TOKEN": "fixture", "TOKEN_MODE": "app",
           "TOKEN_TIER": "T1",
           "GITHUB_API_URL": f"http://127.0.0.1:{server.server_address[1]}"}
    try:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "installation_reach.py"),
                 "--declared", str(declared), "--out", str(out), "--error", str(error),
             "--max-retries", "1"], env=env, capture_output=True, text=True)
        assert result.returncode == 4, result.stderr
        assert not out.exists()
        reach_error = json.loads(error.read_text(encoding="utf-8"))
        assert reach_error["state"] == "rate_limited"

        fleet_root = tmp_path / "fleet"
        fleet_root.mkdir()
        fleet = Fleet(fleet_root)
        report_path = tmp_path / "fleet-report.json"
        # This is the production handoff: the reach error is selected, so no
        # repository may enter git clone merely because its URL is reachable.
        result = fleet.run(declared, "--report", str(report_path),
                           "--reach-error", str(error))
        assert result.returncode == 4
        report = json.loads(report_path.read_text(encoding="utf-8"))
        assert report["declared"] == 6
        assert report["reached"] == report["scanned"] == 0
        assert report["unfinished"] == [f"owner-{i}/shared-repo" for i in range(6)]
        assert all(repo["state"] == "rate_limited" for repo in report["repos"])
        item = feed_item(report)
        assert "INCOMPLETE COVERAGE" in item["detail"]
        assert all(name in item["detail"] for name in report["unfinished"])
        assert len(report["unfinished"]) == 6
        assert not fleet.log.read_text(encoding="utf-8").strip(), "rate limit must fetch none"
    finally:
        server.shutdown(); server.server_close()

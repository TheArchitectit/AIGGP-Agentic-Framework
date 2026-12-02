"""Normal-entry auth behavior (mon-auth-expiry-01).

These tests exercise ``python -m hub.main``, ``/health``, and the public alert
notifier.  The fake API is local, counted, and deliberately returns empty
payloads; no service or ambient HOME is involved.
"""
from __future__ import annotations

# spec: mon-auth-expiry-01

import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

from hub.alerts import GitHubIssueNotifier
from hub.github_client import GitHubClient
from hub.registry import Registry

ROOT = Path(__file__).resolve().parent.parent
ROTATED = "ghs-rotated-normal-entry-credential"
EXPIRED = "ghs-expired-normal-entry-credential"
ENROLL = "normal-entry-enrollment-token"


class _API(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def _send(self, status, body):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):  # noqa: N802
        self.server.seen.append(("GET", self.path,
                                 self.headers.get("Authorization")))
        if self.path.startswith("/search/issues"):
            self._send(200, {"items": self.server.search_items})
        else:
            self._send(200, {})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode() if length else "{}"
        self.server.seen.append(("POST", self.path,
                                 self.headers.get("Authorization"), raw))
        self._send(201, {"number": 41, "id": 7})


def _api():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _API)
    server.seen = []
    server.search_items = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _env_file(path: Path, token: str, expiry: str, enrollment: str = ENROLL):
    path.write_text(
        f"GITHUB_TOKEN={token}\n"
        f"GITHUB_TOKEN_EXPIRES_AT={expiry}\n"
        f"HUB_ENROLLMENT_TOKENS={enrollment}\n",
        encoding="utf-8",
    )
    path.chmod(0o600)


def _health(port: int):
    with urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as response:
        return json.load(response)


def _start(tmp_path: Path, api_port: int, *, credential_file: Path,
           static_token: str | None = None):
    port = _free_port()
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home"),
           "PYTHONPATH": str(ROOT), "HUB_BIND_HOST": "127.0.0.1",
           "HUB_BIND_PORT": str(port), "HUB_DATA_DIR": str(tmp_path / "data"),
           "GITHUB_API_BASE": f"http://127.0.0.1:{api_port}",
           "HUB_GITHUB_TOKEN_FILE": str(credential_file),
           "HUB_POLL_INTERVAL_SEC": "1", "HUB_WATCHED_BRANCHES": "main"}
    if static_token is not None:
        env["GITHUB_TOKEN_EXPIRES_AT"] = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        env["GITHUB_TOKEN"] = static_token
        env["HUB_ENROLLMENT_TOKENS"] = ENROLL
    # Hosted setup-python interpreters may not inherit their runtime library
    # directory when launched from a hermetic child environment.  Preserve
    # the exact interpreter while making its shared lib discoverable.
    if sys.platform.startswith("linux"):
        env["LD_LIBRARY_PATH"] = str(Path(sys.base_prefix) / "lib")
    proc = subprocess.Popen([sys.executable, "-m", "hub.main"], cwd=ROOT,
                            env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    deadline = time.time() + 8
    while time.time() < deadline:
        if proc.poll() is not None:
            raise AssertionError(f"hub exited: {proc.stdout.read()}")
        try:
            _health(port)
            return proc, port
        except OSError:
            time.sleep(0.05)
    proc.kill()
    raise AssertionError("hub did not become ready")


def _seed_runner(tmp_path: Path) -> None:
    """Put one stale enrolled runner in the isolated hub volume."""
    data = tmp_path / "data"
    data.mkdir(parents=True, exist_ok=True)
    registry = Registry(str(data / "runners.json"))
    runner, _heartbeat_token = registry.enroll(
        "runner-1", "owner/repo", ["devgate"], "host-1")
    stale = datetime.now(timezone.utc) - timedelta(minutes=20)
    runner["last_heartbeat"] = stale.strftime("%Y-%m-%dT%H:%M:%SZ")
    registry.save()


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _stop(proc):
    proc.send_signal(signal.SIGTERM)
    proc.wait(timeout=5)


def test_file_only_main_enables_polling_and_loads_file_enrollment(tmp_path):
    """A credential/env file is enough; static GITHUB_TOKEN is not required."""
    api, thread = _api()
    credential = tmp_path / "hub.env"
    expiry = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    _env_file(credential, ROTATED, expiry)
    _seed_runner(tmp_path)
    try:
        proc, port = _start(tmp_path, api.server_address[1],
                            credential_file=credential)
        try:
            # The socket becomes ready before the first monitor cycle.  Do
            # not assert the auth tuple from that bootstrap read: file-only
            # auth is intentionally unknown until refresh_token has run.
            deadline = time.time() + 5
            health = None
            while time.time() < deadline:
                if proc.poll() is not None:
                    raise AssertionError("hub exited before first completed poll")
                health = _health(port)
                if health["last_poll_at"] is not None:
                    break
                time.sleep(0.1)
            assert health is not None and health["last_poll_at"] is not None
            assert health["polling_enabled"] is True
            assert health["github_auth_state"] in {"healthy", "degraded"}
            assert health["github_token_expires_at"] == expiry
            assert health["registered_runners"] == 1
            # Enrollment credentials are stored as salted verifiers, never
            # echoed into health.  A non-empty persisted list proves the file
            # was read without asserting on secret material.
            registry = json.loads((tmp_path / "data" / "runners.json").read_text())
            assert registry["enrollment_tokens"]
            raw_health = json.dumps(health)
            assert ROTATED not in raw_health and ENROLL not in raw_health
            raw_health = json.dumps(health)
            assert ROTATED not in raw_health and ENROLL not in raw_health
            assert api.seen, "fresh file credential did not reach fake API"
            assert all(row[2] == f"Bearer {ROTATED}" for row in api.seen)
        finally:
            _stop(proc)
    finally:
        api.shutdown(); api.server_close(); thread.join(timeout=2)


def test_missing_file_with_static_env_makes_no_remote_calls_but_health_continues(tmp_path):
    """Configured file source fails closed even when a static env token exists."""
    api, thread = _api()
    missing = tmp_path / "missing.env"
    _seed_runner(tmp_path)
    try:
        proc, port = _start(tmp_path, api.server_address[1],
                            credential_file=missing, static_token="static-must-not-send")
        try:
            health = _health(port)
            assert health["polling_enabled"] is True
            assert health["github_auth_state"] in {"unknown", "unavailable"}
            assert health["monitoring_healthy"] is False
            assert health["registered_runners"] == 1
            raw_health = json.dumps(health)
            assert "static-must-not-send" not in raw_health
            deadline = time.time() + 5
            while time.time() < deadline:
                health = _health(port)
                if health["last_poll_at"] is not None:
                    break
                time.sleep(0.1)
            assert health["last_poll_at"] is not None
            raw_health = json.dumps(health)
            assert "static-must-not-send" not in raw_health
            assert api.seen == [], api.seen
            alerts = list((tmp_path / "data" / "alerts").glob("*.jsonl"))
            assert alerts, "registry-only stale heartbeat evidence was not retained"
        finally:
            _stop(proc)
    finally:
        api.shutdown(); api.server_close(); thread.join(timeout=2)


def test_notifier_uses_rotated_credentials_and_refuses_expiry_between_requests(tmp_path):
    """Normal alert calls share the client and preserve local audit evidence."""
    api, thread = _api()
    credential = tmp_path / "hub.env"
    _env_file(credential, ROTATED, "2030-01-01T00:00:00Z")
    now = [datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()]
    client = GitHubClient(f"http://127.0.0.1:{api.server_address[1]}", "",
                          token_file=str(credential), clock=lambda: now[0])
    client.refresh_token()
    notifier = GitHubIssueNotifier(
        api_base=f"http://127.0.0.1:{api.server_address[1]}", token="",
        alerts_dir=str(tmp_path / "alerts"), auth_client=client)
    try:
        notifier.raise_alert("owner/repo", "runner_offline", "runner-1", "stale")
        notifier.raise_alert("owner/repo", "runner_offline", "runner-1", "still stale")
        assert any(row[0] == "POST" and "/comments" in row[1]
                   and row[2] == f"Bearer {ROTATED}" for row in api.seen)
        _env_file(credential, EXPIRED, "2020-01-01T00:00:00Z")
        client.refresh_token()
        notifier.raise_alert("owner/repo", "runner_offline", "runner-1", "expired")
        assert len(api.seen) == 3  # search + create + recurrence comment
        assert all(row[2] == f"Bearer {ROTATED}" for row in api.seen)
        log_text = "".join(p.read_text() for p in (tmp_path / "alerts").glob("*.jsonl"))
        assert "expired" in log_text
        assert ROTATED not in log_text and EXPIRED not in log_text
    finally:
        api.shutdown(); api.server_close(); thread.join(timeout=2)


def test_health_readback_refuses_elapsed_expiry_without_another_poll():
    from hub.auth import AuthHealth

    now = datetime.now(timezone.utc)
    status = AuthHealth("healthy", "fresh", now.isoformat())
    assert status.readback(now - timedelta(seconds=1), True)["monitoring_healthy"]
    at_cutoff = status.readback(now, True)
    assert at_cutoff["github_auth_state"] == "unavailable"
    assert not at_cutoff["monitoring_healthy"]

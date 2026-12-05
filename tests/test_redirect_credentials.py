"""ci-05: a credential is not forwarded off its origin on redirect.

GitHub's log/artifact endpoints answer 302 to blob storage on another host.
urllib's default redirect handler copies every request header — including
Authorization and PRIVATE-TOKEN — to the redirect target, so the bearer
crosses the boundary (measured at the consumed pin v1.4.5 by rad-gateway's
ci-05 probes). These tests exercise each in-tree authenticated transport
against real loopback servers: a cross-origin redirect must deliver the
body WITHOUT the credential; a same-origin redirect must keep it.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from hub.alerts import GitHubIssueNotifier
from hub.forge.api import GitLabClient
from hub.github_client import GitHubClient

ROOT = Path(__file__).resolve().parent.parent


class _Server:
    def __init__(self, handler) -> None:
        self.httpd = HTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def __enter__(self) -> "_Server":
        return self

    def __exit__(self, *exc) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _target(seen: dict, body: bytes = b'{"ok": true}'):
    class Target(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            seen["authorization"] = self.headers.get("Authorization")
            seen["private-token"] = self.headers.get("PRIVATE-TOKEN")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args) -> None:
            pass

    return Target


def _redirector(target_port: int):
    class Redirector(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{target_port}/blob")
            self.end_headers()

        def log_message(self, *args) -> None:
            pass

    return Redirector


def test_github_client_drops_authorization_on_cross_origin_redirect() -> None:
    seen: dict = {}
    with _Server(_target(seen)) as target, _Server(_redirector(target.port)) as origin:
        client = GitHubClient(f"http://127.0.0.1:{origin.port}", "secret-token",
                              sleep=lambda _: None)
        status, data, _ = client.get("/actions/jobs/1/logs")
    assert status == 200 and data == {"ok": True}
    assert seen["authorization"] is None, "bearer crossed the origin boundary"


def test_github_client_keeps_authorization_on_same_origin_redirect() -> None:
    seen: dict = {}

    class SameOrigin(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/start":
                self.send_response(302)
                self.send_header("Location", "/final")
                self.end_headers()
                return
            seen["authorization"] = self.headers.get("Authorization")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        def log_message(self, *args) -> None:
            pass

    with _Server(SameOrigin) as server:
        client = GitHubClient(f"http://127.0.0.1:{server.port}", "secret-token",
                              sleep=lambda _: None)
        status, _, _ = client.get("/start")
    assert status == 200
    assert seen["authorization"] == "Bearer secret-token"


def test_enroll_transport_drops_authorization_off_origin() -> None:
    enroll = _load("fleet_app_enroll", "scripts/fleet-app-enroll.py")
    seen: dict = {}
    with _Server(_target(seen)) as target, _Server(_redirector(target.port)) as origin:
        status, _, body = enroll._urlopen_transport(
            "GET", f"http://127.0.0.1:{origin.port}/actions/jobs/1/logs",
            {"Authorization": "Bearer secret-token"}, None, 5)
    assert status == 200 and json.loads(body) == {"ok": True}
    assert seen["authorization"] is None, "enroll bearer crossed the origin boundary"


def test_artifact_hygiene_drops_authorization_off_origin() -> None:
    hygiene = _load("artifact_hygiene", "scripts/artifact_hygiene.py")
    seen: dict = {}
    with _Server(_target(seen)) as target, _Server(_redirector(target.port)) as origin:
        status, _ = hygiene._api(
            f"http://127.0.0.1:{origin.port}/repos/o/r/actions/artifacts", "secret-token")
    assert status == 200
    assert seen["authorization"] is None, "artifact-hygiene bearer crossed the origin boundary"


def test_gitlab_client_drops_private_token_off_origin() -> None:
    seen: dict = {}
    with _Server(_target(seen)) as target, _Server(_redirector(target.port)) as origin:
        client = GitLabClient(f"http://127.0.0.1:{origin.port}", "gl-token",
                              allow_insecure=True)
        body, _ = client._get("/api/v4/projects", {})
    assert json.loads(body) == {"ok": True}
    assert seen["private-token"] is None, "PRIVATE-TOKEN crossed the origin boundary"


def test_issue_notifier_drops_authorization_off_origin(tmp_path) -> None:
    seen: dict = {}
    with _Server(_target(seen, body=b'{"items": []}')) as target, \
            _Server(_redirector(target.port)) as origin:
        notifier = GitHubIssueNotifier(
            f"http://127.0.0.1:{origin.port}", "secret-token", str(tmp_path))
        assert notifier._find_open_issue("o/r", "[devgate-monitor] gate: runner") is None
    assert seen["authorization"] is None, "notifier bearer crossed the origin boundary"
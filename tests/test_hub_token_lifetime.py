"""Behavioral coverage for the bounded file-backed GitHub credential."""
from __future__ import annotations

# spec: mon-auth-expiry-01

import io
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from hub.alerts import GitHubIssueNotifier
from hub.github_client import GitHubClient


NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc).timestamp()


def write_token(path: Path, token: str, expiry: str = "2026-12-02T13:00:00Z"):
    path.write_text(f"GITHUB_TOKEN={token}\nGITHUB_TOKEN_EXPIRES_AT={expiry}\n")


class Response(io.BytesIO):
    status = 200
    headers = {}


def test_missing_at_startup_is_unknown_and_makes_no_request(tmp_path):
    path = tmp_path / "token.env"
    client = GitHubClient("https://example.invalid", "startup-token",
                          token_file=str(path), clock=lambda: NOW)
    calls = []
    with patch("hub.github_client._safe_urlopen", lambda request, **_: calls.append(request)):
        status, _, _ = client.get("/user")
    assert status == 0 and calls == []
    assert client.auth_state == "unknown"


def test_readable_invalid_bytes_invalidate_the_previous_token(tmp_path):
    path = tmp_path / "token.env"
    write_token(path, "previous-valid-token")
    client = GitHubClient("https://example.invalid", "", token_file=str(path),
                          clock=lambda: NOW)
    client.refresh_token()
    assert client.authentication_usable()
    path.write_bytes(b"\xff")
    client.refresh_token()
    with patch("hub.github_client._safe_urlopen") as opened:
        assert client.post("/issues", {})[0] == 0
    opened.assert_not_called()
    assert client.auth_state == "unavailable"


def test_rotation_is_adopted_and_header_is_from_file(tmp_path):
    path = tmp_path / "token.env"
    write_token(path, "first-token")
    client = GitHubClient("https://example.invalid", "env-token",
                          token_file=str(path), clock=lambda: NOW)
    seen = []
    with patch("hub.github_client._safe_urlopen",
               lambda request, **_: (seen.append(request.get_header("Authorization"))
                                     or Response(b"{}"))):
        client.refresh_token()
        assert client.get("/user")[0] == 200
        write_token(path, "rotated-token")
        client.refresh_token()
        assert client.get("/user")[0] == 200
    assert seen == ["Bearer first-token", "Bearer rotated-token"]


def test_read_error_reuses_only_trusted_unexpired_token(tmp_path, monkeypatch):
    path = tmp_path / "token.env"
    write_token(path, "trusted-token")
    clock = [NOW]
    client = GitHubClient("https://example.invalid", "", token_file=str(path),
                          clock=lambda: clock[0])
    client.refresh_token()
    monkeypatch.setattr(Path, "read_text", lambda *_a, **_k: (_ for _ in ()).throw(OSError("read")))
    client.refresh_token()
    assert client.auth_state == "degraded" and client.authentication_usable()
    clock[0] += 3601
    assert not client.authentication_usable()


def test_malformed_or_timezone_less_expiry_is_unavailable(tmp_path):
    path = tmp_path / "token.env"
    for expiry in ("not-a-time", "2026-12-02T13:00:00"):
        write_token(path, "candidate", expiry)
        client = GitHubClient("https://example.invalid", "", token_file=str(path),
                              clock=lambda: NOW)
        client.refresh_token()
        assert client.auth_state == "unavailable"
        assert not client.authentication_usable()


def test_duplicate_credential_fields_are_rejected(tmp_path):
    path = tmp_path / "token.env"
    path.write_text("GITHUB_TOKEN=one\nGITHUB_TOKEN=two\n"
                    "GITHUB_TOKEN_EXPIRES_AT=2026-12-02T13:00:00Z\n")
    client = GitHubClient("https://example.invalid", "", token_file=str(path),
                          clock=lambda: NOW)
    client.refresh_token()
    assert client.auth_state == "unavailable"
    assert not client.authentication_usable()


def test_retry_crossing_expiry_stops_before_second_request(tmp_path):
    path = tmp_path / "token.env"
    write_token(path, "short-lived", "2026-12-02T12:00:02Z")
    clock = [NOW]
    client = GitHubClient("https://example.invalid", "", token_file=str(path),
                          clock=lambda: clock[0], sleep=lambda seconds: clock.__setitem__(0, NOW + 3))
    client.refresh_token()
    calls = []

    def throttle(request, **_):
        calls.append(request.get_header("Authorization"))
        raise urllib.error.HTTPError(request.full_url, 429, "limit",
                                     {"Retry-After": "1"}, io.BytesIO(b"{}"))

    with patch("hub.github_client._safe_urlopen", throttle):
        result = client.request_with_backoff("/limited", max_retries=3)
    assert calls == ["Bearer short-lived"]
    assert result.attempts == 2 and result.status == 0


def test_notifier_uses_rotated_bearer_and_blocks_after_expiry(tmp_path):
    path = tmp_path / "token.env"
    write_token(path, "new-bearer")
    clock = [NOW]
    client = GitHubClient("https://example.invalid", "old-bearer", token_file=str(path),
                          clock=lambda: clock[0])
    client.refresh_token()
    notifier = GitHubIssueNotifier("https://example.invalid", "old-bearer", str(tmp_path),
                                   auth_client=client)
    seen = []

    def search(request, **_):
        seen.append(request.get_header("Authorization"))
        return Response(b'{"items": []}')

    with patch("hub.alerts._safe_urlopen", search):
        notifier._find_open_issue("o/r", "[devgate-monitor] check: runner")
    assert seen == ["Bearer new-bearer"]
    clock[0] += 3601
    seen.clear()
    with patch("hub.alerts._safe_urlopen", search):
        assert notifier._find_open_issue("o/r", "[devgate-monitor] check: runner") is None
    assert seen == []

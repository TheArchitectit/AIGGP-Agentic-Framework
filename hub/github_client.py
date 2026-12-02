"""Read-only GitHub transport with classified, bounded rate-limit handling.

# spec: mon-channels-01, sweep-01, sweep-02
"""
from __future__ import annotations
import json
import logging
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable

log = logging.getLogger("hub.github_client")
PRIMARY, SECONDARY, UNKNOWN = "PRIMARY", "SECONDARY", "UNKNOWN"
_LIMIT_STATUSES = {403, 429}
_SECONDARY_SIGNALS = ("secondary rate limit", "abuse detection", "abuse rate",
                      "too many concurrent", "concurrent requests", "retry later")
_PERMISSION_SIGNALS = ("resource not accessible", "permission denied",
                       "forbidden", "integration does not have", "access denied")

def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None

def _headers(headers: dict | None) -> dict[str, str]:
    return {str(k).casefold(): str(v) for k, v in (headers or {}).items()}

def _integer(value: str | None) -> int | None:
    try:
        return int(value.strip()) if value is not None else None
    except (AttributeError, TypeError, ValueError):
        return None

def retry_after_seconds(headers: dict | None, now: float) -> float | None:
    """Parse only the HTTP Retry-After header (delta seconds or HTTP date)."""
    value = _headers(headers).get("retry-after")
    if value is None:
        return None
    seconds = _integer(value)
    if seconds is not None and seconds >= 0:
        return float(seconds)
    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return max(0.0, parsed.timestamp() - now)
    except (TypeError, ValueError, OverflowError, IndexError):
        return None

@dataclass(frozen=True)
class RateLimit:
    classification: str
    status: int
    remaining: int | None
    reset: int | None
    retry_after: float | None
    evidence: str
    def as_dict(self) -> dict:
        return {"classification": self.classification, "status": self.status,
                "remaining": self.remaining, "reset": self.reset,
                "retry_after": self.retry_after, "evidence": self.evidence}

def classify_rate_limit(status: int, headers: dict | None,
                        body: dict | list | str | None, *, now: float | None = None) -> RateLimit:
    if status not in _LIMIT_STATUSES:
        raise ValueError("rate-limit classification requires HTTP 403 or 429")
    h = _headers(headers)
    remaining, reset = _integer(h.get("x-ratelimit-remaining")), _integer(h.get("x-ratelimit-reset"))
    retry = retry_after_seconds(h, time.time() if now is None else now)
    message = body.get("message", "") if isinstance(body, dict) else body if isinstance(body, str) else ""
    lowered_message = str(message).casefold()
    if status == 403 and any(signal in lowered_message for signal in _PERMISSION_SIGNALS):
        return RateLimit(UNKNOWN, status, remaining, reset, retry, "ordinary permission failure")
    explicit_secondary = any(signal in lowered_message for signal in _SECONDARY_SIGNALS)
    contradictory = remaining == 0 and reset is not None and explicit_secondary
    if contradictory:
        return RateLimit(UNKNOWN, status, remaining, reset, retry, "contradictory primary and secondary signals")
    if remaining == 0 and reset is not None:
        return RateLimit(PRIMARY, status, remaining, reset, retry, "allowance exhausted with reset metadata")
    if explicit_secondary or (status == 429 and retry is not None):
        return RateLimit(SECONDARY, status, remaining, reset, retry, "secondary-limit response signal")
    if remaining is not None and remaining > 0:
        return RateLimit(SECONDARY, status, remaining, reset, retry, "rate limited while core allowance remains")
    if status == 403 and remaining is not None and remaining > 0:
        return RateLimit(SECONDARY, status, remaining, reset, retry, "rate limited while core allowance remains")
    return RateLimit(UNKNOWN, status, remaining, reset, retry, "missing or contradictory rate-limit signals")

@dataclass
class TransportResult:
    status: int
    body: dict | list
    headers: dict
    attempts: int
    exhausted: bool
    rate_limit: RateLimit | None = None
    not_before: float | None = None
    rate_limits: list[dict] = field(default_factory=list)

class GitHubClient:
    """Minimal stdlib client; identity rotation is intentionally unsupported."""
    def __init__(self, api_base: str, token: str, backoff_max: int = 120,
                 token_file: str = "", *, sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.time) -> None:
        self.api_base, self.token, self.backoff_max = api_base.rstrip("/"), token, max(0, backoff_max)
        self.token_file, self._sleep, self._clock = token_file, sleep, clock
        self.last_rate_limit = None
        self.last_result: TransportResult | None = None
        self.repository_rate_limits: list[dict] = []
        self.repository_exhausted = False
        self.repository_failed = False
        self._repository_mode = False

    def refresh_token(self) -> None:
        if self.token_file and os.path.isfile(self.token_file):
            try:
                self.token = Path(self.token_file).read_text().strip()
            except OSError:
                pass

    def begin_repository(self) -> None:
        self.repository_rate_limits, self.repository_exhausted = [], False
        self.repository_failed = False
        self.last_result, self._repository_mode = None, True

    def _request(self, method: str, path: str, body: dict | None = None,
                 accept: str = "application/vnd.github+json") -> tuple[int, dict | list, dict]:
        headers = {"Authorization": f"Bearer {self.token}", "Accept": accept,
                   "X-GitHub-Api-Version": "2022-11-28"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"{self.api_base}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                raw = response.read().decode()
                response_headers = dict(response.headers)
                return response.status, json.loads(raw) if raw else {}, response_headers
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode() if exc.fp else ""
            response_headers = dict(exc.headers) if exc.headers else {}
            try:
                parsed = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                parsed = {"message": raw[:200]}
            return exc.code, parsed, response_headers

    def get(self, path: str) -> tuple[int, dict | list, dict]:
        return self._request("GET", path)

    def post(self, path: str, body: dict) -> tuple[int, dict | list, dict]:
        return self._request("POST", path, body=body)

    def _delay(self, info: RateLimit, attempt: int) -> float:
        wait = info.retry_after if info.retry_after is not None else min(float(2 ** attempt * 10), float(self.backoff_max))
        if info.remaining == 0 and info.reset is not None:
            wait = max(wait, float(info.reset) - self._clock())
        return max(0.0, wait)

    def request_with_backoff(self, path: str, max_retries: int = 3) -> TransportResult:
        if max_retries < 1:
            raise ValueError("max_retries must be at least one")
        if (self._repository_mode and self.repository_exhausted
                and self.last_result is not None):
            previous = self.last_result
            return TransportResult(previous.status, previous.body, previous.headers, 0, True,
                                   previous.rate_limit, previous.not_before, list(previous.rate_limits))
        history: list[dict] = []
        for attempt in range(max_retries):
            status, body, headers = self.get(path)
            if status == 200:
                result = TransportResult(status, body, headers, attempt + 1, False, rate_limits=history)
                self.last_result = result
                return result
            if status not in _LIMIT_STATUSES:
                result = TransportResult(status, body, headers, attempt + 1, False, rate_limits=history)
                if self._repository_mode:
                    self.repository_failed = True
                self.last_result = result
                return result
            info = classify_rate_limit(status, headers, body, now=self._clock())
            # An authenticated 403 without limit evidence is an ordinary
            # permission failure, not a retryable throttle.
            message = body.get("message", "") if isinstance(body, dict) else str(body)
            permission_failure = any(signal in message.casefold()
                                     for signal in _PERMISSION_SIGNALS)
            if status == 403 and info.classification == UNKNOWN and permission_failure:
                result = TransportResult(status, body, headers, attempt + 1,
                                         False, info, rate_limits=history)
                if self._repository_mode:
                    self.repository_failed = True
                self.last_result = result
                return result
            self.last_rate_limit = info
            history.append(info.as_dict())
            self.repository_rate_limits.append(info.as_dict())
            delay = self._delay(info, attempt); not_before = self._clock() + delay
            if attempt + 1 < max_retries and delay <= self.backoff_max:
                self._sleep(delay); continue
            result = TransportResult(status, body, headers, attempt + 1, True, info, not_before, history)
            if self._repository_mode:
                self.repository_exhausted = True
            self.last_result = result
            return result
        raise AssertionError("bounded request loop always returns")

    def get_with_backoff(self, path: str, max_retries: int = 3) -> tuple[int, dict | list] | None:
        result = self.request_with_backoff(path, max_retries)
        return None if result.exhausted else (result.status, result.body)

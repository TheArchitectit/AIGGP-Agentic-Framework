"""Synthetic behavioral coverage for the read-only sweep transport.

sweep-01 (openspec/changes/qualify-sweep-hardening): the rate-limit
classification, the header-driven delay, and the identity/backoff behavior
— the transport controls below are the change's synthetic-evidence suite
(its task 2.1).
"""
# spec: sweep-01
from datetime import datetime, timezone

from hub.github_client import (GitHubClient, PRIMARY, SECONDARY, UNKNOWN,
                               classify_rate_limit, retry_after_seconds)


def test_classification_requires_evidence_and_headers_are_case_insensitive():
    assert classify_rate_limit(403, {"X-RaTeLiMiT-ReMaInInG": "0", "x-ratelimit-reset": "200"}, {}).classification == PRIMARY
    assert classify_rate_limit(429, {"X-RATELIMIT-REMAINING": "9", "Retry-After": "3"}, {}).classification == SECONDARY
    assert classify_rate_limit(403, {"X-RATELIMIT-REMAINING": "9"}, {"message": "Resource not accessible by integration"}).classification == UNKNOWN
    assert classify_rate_limit(403, {"Retry-After": "5"}, {}).classification == UNKNOWN
    assert classify_rate_limit(403, {}, {"message": "secondary rate limit"}).classification == SECONDARY
    assert classify_rate_limit(403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "200"}, {"message": "secondary rate limit"}).classification == UNKNOWN


def test_retry_after_accepts_zero_and_http_dates_but_not_body_fields():
    assert retry_after_seconds({"rEtRy-AfTeR": "0"}, 100) == 0
    stamp = datetime.fromtimestamp(110, timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    assert retry_after_seconds({"Retry-After": stamp}, 100) == 10
    assert classify_rate_limit(429, {}, {"retry_after": 99}).retry_after is None


def test_exhaustion_is_bounded_and_sticky_for_a_repository():
    now = [100.0]
    calls, sleeps = [], []
    client = GitHubClient("https://example.invalid", "token", backoff_max=2,
                          clock=lambda: now[0], sleep=sleeps.append)
    client.get = lambda path: (429, {"message": "rate limited"}, {"Retry-After": "9"})
    client.begin_repository()
    first = client.request_with_backoff("/repos/o/r", max_retries=3)
    assert first.exhausted and first.attempts == 1 and first.not_before == 109
    assert sleeps == []
    client.get = lambda path: calls.append(path) or (200, {"ok": True}, {})
    second = client.request_with_backoff("/repos/o/r", max_retries=3)
    assert second.exhausted and second.status == 429 and calls == []


def test_permission_error_is_returned_not_misreported_as_rate_limit():
    client = GitHubClient("https://example.invalid", "token", sleep=lambda _: None)
    client.get = lambda path: (403, {"message": "resource forbidden"}, {})
    result = client.request_with_backoff("/repos/o/r", max_retries=2)
    assert result.status == 403 and not result.exhausted
    assert result.rate_limit.classification == UNKNOWN


def test_ambiguous_403_uses_bounded_fallback_and_never_body_delay():
    sleeps = []
    client = GitHubClient("https://example.invalid", "token", sleep=sleeps.append)
    responses = iter([
        (403, {"message": "rate limited", "retry_after": 999}, {}),
        (200, {"ok": True}, {}),
    ])
    client.get = lambda path: next(responses)
    result = client.request_with_backoff("/required", max_retries=2)
    assert result.status == 200
    assert sleeps == [10.0]


def test_secondary_retry_after_is_not_delayed_by_future_primary_reset():
    now = [100.0]
    sleeps = []
    client = GitHubClient("https://example.invalid", "token",
                          clock=lambda: now[0], sleep=lambda delay: (sleeps.append(delay), now.__setitem__(0, now[0] + delay)))
    responses = iter([
        (429, {"message": "rate limited"}, {"X-RateLimit-Remaining": "100", "X-RateLimit-Reset": "3700", "Retry-After": "2"}),
        (200, {"ok": True}, {}),
    ])
    client.get = lambda path: next(responses)
    result = client.request_with_backoff("/required", max_retries=2)
    assert result.status == 200
    assert sleeps == [2.0]


def test_ordinary_failure_does_not_silence_later_repository_reads():
    client = GitHubClient("https://example.invalid", "token")
    client.begin_repository()
    calls = []

    def responses(path):
        calls.append(path)
        return (404, {}, {}) if len(calls) == 1 else (200, {"ok": True}, {})

    client.get = responses
    first = client.request_with_backoff("/optional", max_retries=2)
    second = client.request_with_backoff("/required", max_retries=2)
    assert first.status == 404 and not first.exhausted
    assert second.status == 200 and calls == ["/optional", "/required"]

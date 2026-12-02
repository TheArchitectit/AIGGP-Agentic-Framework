"""Bounded file-backed GitHub credential handling for the monitor daemon.

# spec: mon-auth-expiry-01
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


class CredentialError(ValueError):
    """The configured credential file is present but cannot be trusted."""


_RFC3339 = re.compile(
    r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?"
    r"(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)\Z"
)


@dataclass(frozen=True)
class Credential:
    token: str = field(repr=False)
    expires_at: datetime


def read_credential(path: str, now: datetime) -> Credential:
    """Read one complete env-shaped credential file.

    Expiry metadata is deliberately stricter than the general API timestamp
    parser: it must be one RFC3339 value with an explicit offset, and must be
    in the future.  Duplicate or malformed fields fail closed.
    """
    text = Path(path).read_text(encoding="utf-8")
    values: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "=" not in line:
            raise CredentialError("malformed credential line")
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if key in {"GITHUB_TOKEN", "GITHUB_TOKEN_EXPIRES_AT"} and key in values:
            raise CredentialError("duplicate or malformed credential field")
        values[key] = value.strip('"').strip("'")
    token = values.get("GITHUB_TOKEN", "")
    expiry_text = values.get("GITHUB_TOKEN_EXPIRES_AT", "")
    if (not re.fullmatch(r"[a-zA-Z0-9._~+/=-]+", token)
            or not expiry_text or not _RFC3339.fullmatch(expiry_text)):
        raise CredentialError("missing or invalid credential expiry")
    try:
        expiry = datetime.fromisoformat(expiry_text.replace("Z", "+00:00"))
    except (TypeError, ValueError, OverflowError) as exc:
        raise CredentialError("malformed credential expiry") from exc
    if expiry.tzinfo is None or expiry.utcoffset() is None:
        raise CredentialError("credential expiry has no timezone")
    try:
        expiry = expiry.astimezone(timezone.utc)
    except (OverflowError, ValueError) as exc:
        raise CredentialError("malformed credential expiry") from exc
    if expiry <= now.astimezone(timezone.utc):
        raise CredentialError("credential is expired")
    return Credential(token, expiry)


def default_token_file(data_dir: str) -> str:
    explicit = os.environ.get("HUB_GITHUB_TOKEN_FILE", "").strip()
    if explicit:
        return explicit
    candidate = os.path.join(data_dir, "github_token.txt")
    return candidate if os.path.exists(candidate) else ""


@dataclass(frozen=True)
class AuthHealth:
    state: str = "unknown"
    detail: str = "token state has not been evaluated"
    expires_at: str | None = None

    def readback(self, now: datetime, polling: bool) -> dict:
        state, detail = self.state, self.detail
        if self.expires_at and now >= datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")):
            state, detail = "unavailable", "token expired; refresh required"
        return {
            "github_auth_state": state,
            "github_auth_detail": detail,
            "github_token_expires_at": self.expires_at,
            "monitoring_healthy": polling and state == "healthy",
        }

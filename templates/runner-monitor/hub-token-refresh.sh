#!/usr/bin/env bash
# spec: mon-auth-renewal-01
# Mint a short-lived token through an operator-configured command and install
# its same-response expiry atomically. The command must print JSON containing
# {"token": "...", "expires_at": "..."}; no token is logged or placed in
# argv by this wrapper.
set -euo pipefail

export HUB_TOKEN_REFRESH_DROP="${HUB_TOKEN_REFRESH_DROP:-$HOME/.config/devgate-hub/credentials/token.env}"
python3 - <<'PY'
from __future__ import annotations

import json
import fcntl
import os
import re
import shlex
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

TOKEN_RE = re.compile(r"^[A-Za-z0-9_.=-]{16,}$")

def fail(reason: str) -> None:
    print(f"hub-token-refresh: ERROR: {reason}; previous file left intact", file=sys.stderr)
    raise SystemExit(1)

def mint() -> dict:
    command_text = os.environ.get("HUB_TOKEN_REFRESH_MINT_COMMAND", "")
    if not command_text:
        fail("mint command not configured")
    try:
        command = shlex.split(command_text)
        if not command:
            fail("mint command not configured")
        result = subprocess.run(command, capture_output=True,
                                text=True, timeout=60, check=False)
    except UnicodeError:
        fail("mint returned malformed JSON")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        fail("mint execution failed")
    if result.returncode != 0:
        fail("mint failed")
    try:
        payload = json.loads(result.stdout)
    except (json.JSONDecodeError, UnicodeError):
        fail("mint returned malformed JSON")
    if not isinstance(payload, dict):
        fail("mint returned a non-object")
    return payload

def expiry(value: object, now: float) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", value):
        fail("expires_at missing")
    offset = re.search(r"([+-])(\d{2}):(\d{2})$", value)
    if offset and (int(offset.group(2)) > 23 or int(offset.group(3)) > 59):
        fail("expires_at invalid")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        timestamp = parsed.timestamp()
        normalized = parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError, OSError):
        fail("expires_at invalid")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        fail("expires_at lacks a timezone")
    if timestamp <= now:
        fail("successor is already expired")
    # Keep fractional precision: rounding down to whole seconds can turn a
    # valid near-future successor into an expired one at installation time.
    return normalized.isoformat().replace("+00:00", "Z")

def replace_key(lines: list[str], key: str, value: str) -> list[str]:
    replacement, output, found = f"{key}={value}", [], False
    for line in lines:
        if line.startswith(key + "="):
            if not found:
                output.append(replacement)
                found = True
            continue
        output.append(line)
    if not found:
        output.append(replacement)
    return output

destination = os.environ.get("HUB_TOKEN_REFRESH_DROP", "")
if not destination:
    fail("destination not configured")
path = Path(destination)
lock_path = path.parent / "hub-token-refresh.lock"
try:
    lock = lock_path.open("a+", encoding="utf-8")
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
except OSError:
    fail("atomic replacement failed")
payload = mint()
now = datetime.now(timezone.utc).timestamp()
token = payload.get("token")
if not isinstance(token, str) or TOKEN_RE.fullmatch(token) is None:
    fail("successor token invalid")
expires_at = expiry(payload.get("expires_at"), now)
try:
    current = path.read_text(encoding="utf-8")
except (OSError, UnicodeError):
    fail("current environment file unreadable")
lines = replace_key(current.splitlines(), "GITHUB_TOKEN", token)
complete = "\n".join(replace_key(lines, "GITHUB_TOKEN_EXPIRES_AT", expires_at)) + "\n"
fd = temporary = None
try:
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    os.fchmod(fd, 0o600)
    owner = os.environ.get("HUB_TOKEN_REFRESH_OWNER", "")
    if owner:
        try:
            uid, gid = owner.split(":", 1)
            os.fchown(fd, int(uid), int(gid))
        except (ValueError, OSError):
            fail("container owner validation failed")
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        fd = None
        stream.write(complete)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    temporary = None
except OSError:
    fail("atomic replacement failed")
finally:
    if fd is not None:
        os.close(fd)
    if temporary is not None:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
mode = stat.S_IMODE(path.stat().st_mode)
print(f"hub-token-refresh: successor installed; expires_at={expires_at} mode={mode:03o}")
PY

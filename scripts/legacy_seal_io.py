#!/usr/bin/env python3
# // spec: base-open-02
"""legacy_seal_io.py — the bytes side of the historical `open` seal.

Reads the consumer-owned manifest and the project overlay's raw lines. The
verdict lives in legacy_status.py; this module owns only honest I/O: a
malformed manifest raises (the caller reports it) and a missing one is {}.

The manifest's `registry` must stay inside the project root, and every row's
line digest is over the RAW registry line (trailing newline excluded) — the
seal records the source that was reviewed, not a re-serialised field value.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

SEAL_API_VERSION = "devgate.legacy-status-seal/v1"
SEAL_RELPATH = Path(".guardrails") / "legacy-status-seal.json"

_SHA = re.compile(r"^sha256:[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-fA-F]{40}$")


def seal_path(project_root: Path) -> Path:
    """The manifest's location — always under the project root."""
    return Path(project_root) / SEAL_RELPATH


def line_sha256(raw_line: str) -> str:
    """`sha256:<hex>` over a raw registry line, trailing newline excluded.

    The digest binds the reviewed bytes: re-serialising an entry with different
    key order or spacing produces a different digest, which is the point — the
    seal is a record of the source that was reviewed, not of a field value.
    """
    body = raw_line.rstrip("\n").rstrip("\r")
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


def overlay_row_ids(project_root: Path) -> set[str]:
    """failure_ids in the project overlay, read straight from its raw lines.

    Used to tell a legacy `open` row in the OVERLAY from the same id appearing
    in the BUNDLED baseline (base-open-03). A missing or unparseable overlay
    yields no ids, so nothing is exempted — the strict reading.
    """
    path = Path(project_root) / ".guardrails" / "failure-registry.jsonl"
    if not path.is_file():
        return set()
    ids: set[str] = set()
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                stripped = raw.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                try:
                    obj = json.loads(stripped)
                except json.JSONDecodeError:
                    continue
                if isinstance(obj, dict) and obj.get("failure_id"):
                    ids.add(str(obj["failure_id"]))
    except OSError:
        return set()
    return ids


def _load_manifest(path: Path) -> dict | None:
    """The parsed manifest, or None when there is no manifest at all.

    Unreadable JSON, a wrong schema, a non-list `rows`, or an out-of-root
    `registry` is a hard error (an empty exemption that nobody asked for is
    worse than a red), so those raise ValueError and are reported by the
    caller as seal problems, never as "no seal".
    """
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: unreadable manifest — {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: manifest must be a JSON object")
    schema = data.get("schema")
    if schema != SEAL_API_VERSION:
        raise ValueError(
            f"{path}: unsupported schema {schema!r} (expected {SEAL_API_VERSION})")
    registry = data.get("registry")
    if not isinstance(registry, str) or not registry.strip():
        raise ValueError(f"{path}: 'registry' must name the overlay path")
    if ".." in Path(registry).parts or Path(registry).is_absolute():
        raise ValueError(
            f"{path}: 'registry' must resolve inside the project root "
            f"(got {registry!r}) — the seal names a project overlay, not a "
            "hand-picked file")
    if registry != ".guardrails/failure-registry.jsonl":
        raise ValueError(f"{path}: registry must name the project overlay")
    rows = data.get("rows")
    if not isinstance(rows, list):
        raise ValueError(f"{path}: 'rows' must be a list")
    return data


def load_seal(path: Path) -> dict[str, dict]:
    """{failure_id: row} for a well-formed manifest ({} when absent).

    Duplicate ids and a row with a missing/empty `reason` fail closed: a
    duplicate means two entries for one line, and an unreasoned row is a
    waiver nobody signed.
    """
    data = _load_manifest(path)
    if data is None:
        return {}
    out: dict[str, dict] = {}
    for index, row in enumerate(data["rows"], 1):
        if not isinstance(row, dict):
            raise ValueError(f"{path}: rows[{index}] is not an object")
        fid = row.get("failure_id")
        if not isinstance(fid, str) or not fid.strip():
            raise ValueError(f"{path}: rows[{index}] needs a non-empty failure_id")
        if fid in out:
            raise ValueError(f"{path}: duplicate seal entry for {fid}")
        digest = row.get("line_sha256")
        if not isinstance(digest, str) or not _SHA.match(digest):
            raise ValueError(
                f"{path}: rows[{index}] ({fid}) needs a line_sha256 of the form "
                "'sha256:<64 hex>'")
        reason = row.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"{path}: rows[{index}] ({fid}) needs a non-empty reason")
        base = row.get("base_commit")
        if not isinstance(base, str) or not _COMMIT.match(base):
            raise ValueError(
                f"{path}: rows[{index}] ({fid}) needs a full 40-hex base_commit "
                "— the historical commit whose blob pins the reviewed source")
        blob = row.get("blob_sha256")
        if not isinstance(blob, str) or not _SHA.match(blob):
            raise ValueError(
                f"{path}: rows[{index}] ({fid}) needs a blob_sha256 of the "
                "form 'sha256:<64 hex>' — the reviewed registry blob")
        out[fid] = row
    return out

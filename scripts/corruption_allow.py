#!/usr/bin/env python3
# spec: fw-corruption-01
"""Line-scoped dispositions for the corruption allowlist (fw-corruption-01).

The gate originally exempted a whole PATH in three places: the content scan,
substitution-flip pairing, and mass-rewrite counting. A file allowlisted for
one rotating digest line could therefore carry any non-digest edit, a
whole-file rewrite, or content corruption. These dispositions scope the
exemption to exact LINES:

  * ``line_sha256`` pins the SHA-256 of one POST-IMAGE line (its bytes,
    without the trailing newline). It permits a substitution flip only when
    the added line at that number hashes to the pinned digest AND carries a
    64-hex digest. Digest rotation is the only shape a line disposition can
    cover: a non-digest flip, any content corruption, and an uncovered
    whole-file rewrite are still reported.
  * ``whole_file`` is reserved for files every byte of which a generator
    rewrites. It requires ``generated_by`` naming the generator and a reason
    stating why the whole file is generated. Content is still scanned.

A row that declares neither mode refuses to load: a bare path-scoped row is
the over-broad shape this schema replaces. A row that names a ``repository``
applies only when the checkout's canonical GitHub identity matches; a
mismatch is reported and the row is inert (fail closed).

Line digests are writer-maintained. Re-sealing a generated digest line means
pinning the new line in the SAME change: CI runs the gates with --check and
never re-seals anything.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
# A disposition only ever covers a line that CARRIES a digest: the pinned
# line must contain a 64-hex run, so a disposition cannot launder a prose or
# structural edit into an allowed rotation.
DIGEST_RUN = re.compile(r"[0-9a-fA-F]{64}")
REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class AllowlistError(ValueError):
    """The allowlist is malformed; the gate refuses to run (exit 2)."""


class AllowEntry:
    """One resolved allowlist row: line-scoped or whole-file generated."""

    def __init__(self, path: str, reason: str, repository: str | None = None,
                 line_sha256: dict[int, str] | None = None,
                 whole_file: bool = False, generated_by: str | None = None):
        self.path = path
        self.reason = reason
        self.repository = repository
        self.line_sha256 = line_sha256 or {}
        self.whole_file = whole_file
        self.generated_by = generated_by

    def allows_line(self, lineno: int, text: str) -> bool:
        """True iff this exact line is pinned and carries a digest.

        The digest check is by exact bytes: a rotation the writer did not
        pin, a pin for a different line, or a non-digest line all fall
        through to the ordinary flip/rewrite rules.
        """
        expected = self.line_sha256.get(lineno)
        if expected is None or not DIGEST_RUN.search(text):
            return False
        return line_digest(text) == expected

    def covers_rewrite(self, added: list[tuple[int, str]]) -> bool:
        """True iff every added line is line-pinned (a fully declared write).

        Only then does the line scope suppress the mass-rewrite verdict; a
        rewrite with any unpinned line is counted like any other file.
        """
        added = list(added)
        return bool(self.line_sha256) and all(
            self.allows_line(lineno, text) for lineno, text in added)


def line_digest(text: str) -> str:
    """SHA-256 of a line's bytes without its trailing newline (diff shape)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def repository_id(root: Path) -> str | None:
    """Canonical OWNER/REPO identity (GITHUB_REPOSITORY, else GitHub origin)."""
    configured = os.environ.get("GITHUB_REPOSITORY", "")
    if configured:
        return configured if REPOSITORY_RE.fullmatch(configured) else None
    result = subprocess.run(
        ["git", "-C", str(root), "remote", "get-url", "origin"],
        capture_output=True, text=True, check=False)
    if result.returncode:
        return None
    remote = result.stdout.strip()
    if "://" in remote:
        parsed = urlsplit(remote)
        if parsed.hostname != "github.com" or parsed.query or parsed.fragment:
            return None
        rel = parsed.path.strip("/").removesuffix(".git")
    else:
        match = re.fullmatch(r"(?:[^@/]+@)?github\.com:([^?]+)", remote)
        if match is None:
            return None
        rel = match.group(1).strip("/").removesuffix(".git")
    return rel if REPOSITORY_RE.fullmatch(rel) else None


def _line_rows(raw) -> dict[int, str]:
    if not isinstance(raw, list) or not raw:
        raise AllowlistError("line_sha256 must be a non-empty array")
    out: dict[int, str] = {}
    for item in raw:
        if not isinstance(item, dict) or set(item) != {"line", "sha256"}:
            raise AllowlistError(
                "each line_sha256 entry must be {line, sha256}: " + repr(item))
        lineno = item["line"]
        digest = item["sha256"]
        if not isinstance(lineno, int) or isinstance(lineno, bool) or lineno < 1:
            raise AllowlistError(f"line must be a positive integer: {item!r}")
        if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest.lower()):
            raise AllowlistError(f"sha256 must be 64 lowercase hex chars: {item!r}")
        if lineno in out:
            raise AllowlistError(f"duplicate line disposition: {lineno}")
        out[lineno] = digest.lower()
    return out


def _entry(row) -> AllowEntry:
    if not isinstance(row, dict):
        raise AllowlistError(f"allowlist row must be an object: {row!r}")
    reason = row.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise AllowlistError(f"allowlist row without a reason: {row!r}")
    path = row.get("path")
    if not isinstance(path, str) or not path:
        raise AllowlistError(f"allowlist row without a path: {row!r}")
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or str(pure) != path:
        raise AllowlistError(
            f"allowlist path must be normalized and relative: {path!r}")
    repository = row.get("repository")
    if repository is not None and (
            not isinstance(repository, str)
            or not REPOSITORY_RE.fullmatch(repository)):
        raise AllowlistError(f"repository must be OWNER/REPO: {row!r}")
    whole = row.get("whole_file", False)
    if not isinstance(whole, bool):
        raise AllowlistError(f"whole_file must be a boolean: {row!r}")
    generated_by = row.get("generated_by")
    if whole and (not isinstance(generated_by, str) or not generated_by.strip()):
        raise AllowlistError(
            "whole_file requires generated_by naming the generator: " + repr(row))
    if not whole and "generated_by" in row:
        raise AllowlistError(
            "generated_by is only meaningful with whole_file: " + repr(row))
    has_lines = "line_sha256" in row
    if has_lines == whole:
        raise AllowlistError(
            "row must declare exactly one of line_sha256 (line scope) or "
            "whole_file+generated_by (generated file): " + repr(row))
    line_sha256 = _line_rows(row["line_sha256"]) if has_lines else {}
    return AllowEntry(path=path, reason=reason.strip(), repository=repository,
                      line_sha256=line_sha256, whole_file=whole,
                      generated_by=generated_by)


def load_allowlist(root: Path) -> dict[str, AllowEntry]:
    """Load .guardrails/corruption-allowlist.json; {} when the file is absent."""
    path = root / ".guardrails" / "corruption-allowlist.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AllowlistError(f"allowlist unreadable: {exc}") from exc
    if not isinstance(data, dict):
        raise AllowlistError("allowlist must be an object")
    entries = data.get("entries") or []
    if not isinstance(entries, list):
        raise AllowlistError("allowlist 'entries' must be an array")
    out: dict[str, AllowEntry] = {}
    current = None
    for row in entries:
        entry = _entry(row)
        if entry.path in out:
            raise AllowlistError(f"duplicate allowlist path: {entry.path}")
        if entry.repository is not None:
            if current is None:
                current = repository_id(root)
            if current is None:
                raise AllowlistError(
                    f"row {entry.path} names repository {entry.repository} but "
                    "the checkout's GitHub identity cannot be determined")
            if entry.repository.casefold() != current.casefold():
                print(f"check-corruption: note - allowlist row {entry.path} "
                      f"targets {entry.repository}, not {current}; row is inert")
                continue
        out[entry.path] = entry
    return out


def stale_line_dispositions(root: Path,
                            entries: dict[str, AllowEntry]) -> list[str]:
    """Configured lines whose bytes no longer match (reported, never exempt)."""
    stale: list[str] = []
    for rel, entry in sorted(entries.items()):
        if not entry.line_sha256:
            continue
        fp = root / rel
        if not fp.is_file():
            stale.append(f"{rel}: file missing")
            continue
        try:
            lines = fp.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, digest in sorted(entry.line_sha256.items()):
            if lineno > len(lines) or line_digest(lines[lineno - 1]) != digest:
                stale.append(f"{rel}:{lineno}: disposition no longer matches")
    return stale

#!/usr/bin/env python3
# // spec: base-open-02
"""legacy_provenance.py — the reviewed-source proof for a legacy row seal.

The seal (legacy_status.py) binds the CURRENT registry bytes. That is enough to
detect an edit, but not to prove the row is historical: a hand-written `open`
row and a matching digest would pass. base-open-02 therefore requires the seal
to name an immutable reviewed source:

  * `base_commit` is a full 40-hex commit and a STRICT PRIOR ancestor of HEAD
    (never HEAD itself), so the seal cannot be written in the same commit that
    introduces the row it exempts;
  * the registry blob at that commit digests to `blob_sha256`; and
  * the blob's raw line for the failure_id digests to `line_sha256` — the seal
    names the bytes history contains, not bytes the working tree invented.

All three are recomputed from the git object on every run. A checkout that
cannot read the commit (shallow, partial, no history) gets a named blocker,
never "verified".
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

FULL_SHA = re.compile(r"^[0-9a-f]{40}$")


def line_sha256(raw_line: str) -> str:
    """`sha256:<hex>` over a raw registry line, trailing newline excluded."""
    body = raw_line.rstrip("\n").rstrip("\r")
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, timeout=30)


def verify(root: Path, row: dict, registry_relpath: Path) -> str:
    """"verified", or the reason the reviewed source could not be confirmed.

    The ANCESTOR test is asked FIRST and is decisive: a commit that is not a
    strict prior ancestor of HEAD cannot be the reviewed source, whatever its
    blob looks like. `merge-base` reports three states and all three are
    distinct causes — a real answer, "not an ancestor" (the row was written
    after the commit, or in it), "cannot resolve" (the commit is not in this
    checkout), and an error (no history to ask).
    """
    if not (Path(root) / ".git").exists():
        return "no-git: the project root carries no history to verify the " \
               "reviewed source against"
    commit = str(row.get("base_commit") or "")
    if not FULL_SHA.match(commit):
        return (f"base_commit must be a full 40-hex commit (got {commit!r}); a "
                "short hash is ambiguous at review time")
    head = _git(root, "rev-parse", "HEAD")
    if head.returncode != 0:
        return "no-git: the project root has no HEAD to compare against"
    if commit == head.stdout.decode("utf-8", "replace").strip():
        return "base_commit is HEAD: the row and the seal cannot land in the " \
               "commit they are meant to review"
    ancestor = _git(root, "merge-base", "--is-ancestor", commit, "HEAD")
    if ancestor.returncode == 1:
        return (f"not-ancestor: base_commit {commit[:12]} is not a strict prior "
                "ancestor of HEAD — the seal was not written against reviewed "
                "history")
    if ancestor.returncode != 0:
        return (f"not-in-checkout: base_commit {commit[:12]} cannot be resolved "
                "in this checkout (shallow or partial history)")
    blob = _git(root, "show", f"{commit}:{registry_relpath.as_posix()}")
    if blob.returncode != 0:
        return (f"not-in-checkout: {commit}:"
                f"{registry_relpath.as_posix()} is not in this checkout")
    digest = "sha256:" + hashlib.sha256(blob.stdout).hexdigest()
    if digest != row.get("blob_sha256"):
        return (f"blob-mismatch: the registry at {commit[:12]} is "
                f"{digest}, seal says {row.get('blob_sha256')}")
    historical = _line_for(str(row["failure_id"]), blob.stdout)
    if historical is None:
        return (f"row-absent: the failure_id is not in the registry at "
                f"{commit[:12]} — a seal cannot make a new row "
                "historical")
    if line_sha256(historical) != row.get("line_sha256"):
        return ("line-mismatch: the reviewed registry blob carries a different "
                "line for this failure_id — the seal names bytes that history "
                "does not contain")
    return "verified"


def _line_for(failure_id: str, blob: bytes) -> str | None:
    """The raw line for `failure_id` in a blob, newline restored."""
    found = None
    for raw in blob.decode("utf-8", errors="replace").splitlines(keepends=True):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and str(obj.get("failure_id") or "") == failure_id:
            if found is not None:
                return None  # ambiguous historical identity
            found = raw if raw.endswith("\n") else raw + "\n"
    return found
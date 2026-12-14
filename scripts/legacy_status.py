#!/usr/bin/env python3
# // spec: base-open-01, base-open-02, base-open-03
"""Resolve historical overlay incidents without changing the writer vocabulary.

Only a pending open row with byte-identical historical provenance can be
read as active. Manifest validation and Git provenance are separate checks.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import legacy_provenance  # noqa: E402  # guardrails-allow PREVENT-024: sibling module in this scripts/ dir, not an external package
from legacy_seal_io import (  # noqa: E402,F401  re-exported so consumers import one module
    SEAL_API_VERSION, SEAL_RELPATH, line_sha256, load_seal, overlay_row_ids,
    seal_path,
)

#: The vocabulary a registry written by this framework's writers carries.
WRITER_STATUSES = ("active", "resolved", "deprecated")

#: The legacy status a sealed row may carry, and the status it is READ AS.
LEGACY_STATUS = "open"
EFFECTIVE_STATUS = "active"

#: The legacy row's `fix_commit`: a fix that is recorded but not landed. The
#: sentinel is already exempt from fix_commit verification (rel-fixcommit-01),
#: so sealing the row changes nothing about how its commit is judged.
LEGACY_FIX_COMMIT = "pending"


def _reviewed_source_state(root: Path, row: dict, registry_rel: Path) -> str:
    try:
        return legacy_provenance.verify(root, row, registry_rel)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"git-unavailable: could not read the historical blob ({exc})"


def is_legacy_row(entry: dict) -> bool:
    """The legacy shape: `status: open` with a `pending` fix commit (base-open-03).

    An `open` row that carries a real fix commit is not legacy — it is a row
    someone was writing a status this vocabulary does not have, and sealing it
    would be a vocabulary expansion rather than a compatibility read.
    """
    return (entry.get("status") == LEGACY_STATUS
            and entry.get("fix_commit") == LEGACY_FIX_COMMIT)


def evaluate(project_root: Path,
             overlay_ids: set[str] | None = None) -> dict:
    """Resolve the seal for `project_root` — the one place a consumer asks.

    Returns a dict with:
      ``rows``      every declared entry, {failure_id: row} (the manifest's own
                    contents, before any matching);
      ``problems``  manifest-shape errors (a broken manifest is a finding on
                    the SEAL, not a silent zero);
      ``sealed``    {failure_id: reason} for rows whose bytes still match;
      ``matched``   the raw digest every sealed row was checked against;
      ``stale``     seal entries whose line no longer matches, or that name a
                    row the overlay does not carry;
      ``unsealed``  legacy `open` rows the overlay carries that the seal does
                    not name (base-open-02: the exemption channel's own
                    coverage — a row it read and the manifest never named).

    A row that is legacy-shaped but whose digest does not match, or whose id is
    not sealed, is deliberately NOT reported here — the vocabulary gate
    reports it (it is an invalid-status finding with the base-open-01 remedy),
    and the enforcement scan reports its absence as NOT_RUN (base-open-02).
    """
    root = Path(project_root)
    path = seal_path(root)
    result: dict = {"path": path, "problems": [], "rows": {}, "sealed": {},
                    "matched": {}, "stale": {}, "provenance": {},
                    "unsealed": [], "api_version": SEAL_API_VERSION}
    try:
        seal = load_seal(path)
    except ValueError as exc:
        result["problems"].append(str(exc))
        return result
    result["rows"] = dict(seal)
    result["registry"] = ".guardrails/failure-registry.jsonl"
    if overlay_ids is None:
        overlay_ids = overlay_row_ids(root)
    try:
        raw_lines = overlay_raw_lines(root)
    except (ValueError, OSError) as exc:
        result["problems"].append(str(exc))
        return result
    for fid, row in sorted(seal.items()):
        raw = raw_lines.get(fid)
        if raw is None or fid not in overlay_ids:
            result["stale"][fid] = (
                f"seal entry {fid} names a row the project overlay does not "
                f"carry (removed, or renamed after review)")
            continue
        digest = line_sha256(raw)
        result["matched"][fid] = digest
        expected = row.get("line_sha256")
        if digest != expected:
            result["stale"][fid] = (
                f"seal entry {fid} does not bind the reviewed source bytes "
                f"(registry line is {digest}, seal says {expected}) — the row "
                "was edited after review, or the seal names another row")
            continue
        if not is_legacy_row(json.loads(raw)):
            result["stale"][fid] = f"seal entry {fid} is not an open/pending incident"
            continue
        # base-open-02: current bytes are not provenance. Re-read the reviewed
        # blob from the seal's own base commit and bind the line there.
        registry_rel = Path(result["registry"] or
                            ".guardrails/failure-registry.jsonl")
        state = _reviewed_source_state(root, row, registry_rel)
        result["provenance"][fid] = state
        if state != "verified":
            result["problems"].append(
                f"seal entry {fid}: reviewed source not confirmed ({state})")
            continue
        result["sealed"][fid] = row.get("reason", "")
        result.setdefault("verified_entries", {})[fid] = json.loads(raw)
    result["unsealed"] = [
        f"{fid}: legacy `open` row in the overlay, not named by the seal"
        for fid, line in sorted(raw_lines.items())
        if is_legacy_row(json.loads(line)) and fid not in seal]
    return result


def overlay_raw_lines(project_root: Path) -> dict[str, str]:
    """Read each overlay line once. A duplicate cannot establish identity.

    The trailing newline is restored before hashing so the digest is a property
    of the line's CONTENT, not of the file's last byte: a registry whose final
    line lost its newline still binds to the reviewed digest.
    """
    path = Path(project_root) / ".guardrails" / "failure-registry.jsonl"
    lines: dict[str, str] = {}
    if not path.is_file():
        return lines
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            try:
                obj = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            fid = obj.get("failure_id") if isinstance(obj, dict) else None
            if fid:
                if str(fid) in lines:
                    raise ValueError(f"duplicate failure_id in overlay: {fid}")
                lines[str(fid)] = raw if raw.endswith("\n") else raw + "\n"
    return lines


def apply_seal(entries: list[dict], overlay_ids: set[str], seal: dict) -> int:
    """Annotate sealed legacy rows in place with the status they are READ AS.

    Every consumer filters and enforces on `_effective_status or status`, so a
    sealed `open` row follows the `active` path everywhere (base-open-01): the
    pattern scan compiles it and the affected-files cross-reference reports it.
    The raw `status` is left untouched — the registry bytes are the audit
    trail and this is a read, never a rewrite.

    Returns the number of rows annotated. Entries copied through the merge are
    fresh dicts, so no shared registry object is mutated.
    """
    annotated = 0
    for entry in entries:
        if is_sealed(seal, entry, overlay_ids):
            entry["_effective_status"] = EFFECTIVE_STATUS
            annotated += 1
    return annotated


def is_sealed(seal: dict, entry: dict, overlay_ids: set[str] | None = None) -> bool:
    """True when THIS entry is a sealed legacy row.

    The three conditions of base-open-01/03, in one predicate so the hygiene
    gate, the merged read and the enforcement scan cannot disagree:
      * the seal covers this failure_id with a matching raw-line digest;
      * the row is in the project overlay (a bundled or explicitly named
        registry never carries the exemption);
      * the row is legacy-shaped: `status: open`, `fix_commit: pending`.
    """
    sealed = seal.get("sealed") or {}
    fid = entry.get("failure_id")
    if not fid or fid not in sealed:
        return False
    if overlay_ids is not None and fid not in overlay_ids:
        return False
    reviewed = seal.get("verified_entries", {}).get(fid)
    return (is_legacy_row(entry) and reviewed is not None and
            all(entry.get(k) == v for k, v in reviewed.items() if k not in ("_source", "_effective_status")) and
            not set(entry).difference(reviewed, {"_source", "_effective_status"}))
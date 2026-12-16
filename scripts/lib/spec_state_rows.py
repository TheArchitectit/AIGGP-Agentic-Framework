"""spec_state_rows.py — the spec-state ledger's row shape and validation.

Extracted from `scripts/spec_state_gate.py` (2026-12-16) so the gate stays
under the 500-line hard limit. The row schema and vocabulary are frozen in
`openspec/changes/archive/2026-11-20-add-spec-state-ledger/design.md`
(sections 1 and 1.1); this module is the code form of that contract and the
gate imports it back, so `spec_state_gate.validate_row` keeps its name.

Behaviour is identical to the pre-split definitions: the bodies moved, not
changed. `ledger_rows` keeps its own `git show` reader because the gate's
`git()` helper resolves against a repo argument; passing the reader in would
change the call shape every caller uses.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

STATES = ("EXERCISED", "WIRED", "ABSENT", "NOT_RUN", "DIFFERS")
TERMINAL = "EXERCISED"
ROW_FIELDS = {
    "schema": str, "spec": str, "req": str, "from": str, "to": str,
    "opened_commit": str, "landed_commit": str, "tests": list,
    "evidence": str, "evidence_digest": str, "at": str,
}
OPTIONAL_FIELDS = {"evidence", "evidence_digest"}  # required only with terminal `to`
REQ_ID = re.compile(r"^[A-Za-z0-9-]+$")
# The spec-level status line is its own ledger subject (2026-12-12): folding it
# into every requirement's signature made a status edit demand a row per
# requirement whose cell never moved — and a row with from == to is not a
# transition, so a spec could never record an honest status correction.
STATUS_REQ = "spec-status"
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def git(repo: Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout


def ledger_rows(repo: Path, rev: str, ledger: str) -> list[dict]:
    rc, out = git(repo, "show", f"{rev}:{ledger}")
    if rc != 0:
        return []
    rows = []
    for line in out.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        rows.append(json.loads(line))
    return rows


def row_key(row: dict) -> str:
    return json.dumps(row, sort_keys=True, separators=(",", ":"))


def cell_of(signature: str) -> str | None:
    """The closure-cell state inside a composite signature, or None."""
    for part in signature.split("|"):
        if part.startswith("cell:"):
            return part[len("cell:"):]
    return None


def validate_row(row: dict, index: int) -> list[str]:
    where = f"row {index}"
    problems = []
    unknown = sorted(set(row) - set(ROW_FIELDS))
    if unknown:
        problems.append(f"{where}: unknown field(s) {unknown} — schema v1 is frozen")
    for field, ftype in ROW_FIELDS.items():
        if field not in row:
            if field not in OPTIONAL_FIELDS:
                problems.append(f"{where}: missing required field {field!r}")
        elif not isinstance(row[field], ftype) or (ftype is str and not row[field].strip()):
            problems.append(f"{where}: field {field!r} must be a non-empty {ftype.__name__}")
    if problems:
        return problems
    if row["schema"] != "v1":
        problems.append(f"{where}: schema must be exactly 'v1', got {row['schema']!r}")
    if row["req"] == STATUS_REQ:
        # A spec-scoped status transition: from/to are the status texts.
        if row["from"] == row["to"]:
            problems.append(f"{where}: status row repeats the same text — not a transition")
        return problems
    if row["to"] not in STATES:
        problems.append(f"{where}: 'to' must be one of {STATES}, got {row['to']!r}")
    if row["from"] != "OPEN" and row["from"] not in STATES:
        problems.append(f"{where}: 'from' must be 'OPEN' or one of {STATES}, got {row['from']!r}")
    if row["to"] == row["from"]:
        problems.append(f"{where}: 'from' equals 'to' ({row['to']}) — not a transition")
    if not REQ_ID.fullmatch(row["req"]):
        problems.append(f"{where}: 'req' {row['req']!r} is not a requirement ID")
    if not all(isinstance(t, str) and t.strip() for t in row["tests"]):
        problems.append(f"{where}: 'tests' must contain non-empty strings")
    if row["to"] == TERMINAL and not row["tests"]:
        problems.append(f"{where}: terminal transition names no test — nothing exercises it")
    if row["to"] == TERMINAL:
        for field in ("evidence", "evidence_digest"):
            if field not in row:
                problems.append(f"{where}: terminal transition carries no {field!r} — no sealed bundle")
    if "evidence_digest" in row and not DIGEST.fullmatch(row["evidence_digest"]):
        problems.append(f"{where}: 'evidence_digest' must be 'sha256:' + 64 lowercase hex")
    return problems

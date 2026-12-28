#!/usr/bin/env python3
# // spec: spec-state-07
"""spec_index.py - render `openspec/INDEX.md` from the specs it describes.

This generator renders lifecycle status and the navigable spec/change catalog;
`--check` detects any difference from the committed index.

Status authority, in order: owner `DEFERRED`; closure cells; a `Status:` line
when no cells exist; otherwise UNKNOWN. Closure counts map all EXERCISED to
CLOSED, none to OPEN, and mixed states to PARTIAL.

Requirement IDs come from non-draft `<!-- id: ... -->` markers, so omitted
closure cells cannot hide requirements.

Latest ledger rows fill missing cells; disagreement with cells remains visible
to the state gate rather than being resolved by the generator.

An EXERCISED claim without a proving ledger row is UNPROVEN; migration markers
record the reason and cannot be cleared by editing prose. Ledgered specs cannot
fall back to a free-text `Status:` line.

Usage:
  python3 scripts/spec_index.py            # print to stdout
  python3 scripts/spec_index.py --write    # rewrite openspec/INDEX.md
  python3 scripts/spec_index.py --check    # exit 1 if the file is not generated

Exit: 0 rendered/agreeing, 1 drift (--check), 2 usage or marker-file error.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS / "lib"))
import spec_discovery  # noqa: E402
import spec_catalog  # noqa: E402

STATES = ("EXERCISED", "WIRED", "ABSENT", "NOT_RUN", "DIFFERS")
TERMINAL_WORD = re.compile(r"^\s*\**\s*(closed|implemented|terminal|complete)\b", re.I)
DEFERRED_WORD = re.compile(r"^\s*\**\s*deferred\b", re.I)
STATUS_LINE = re.compile(r"^[>\s]*\**Status:\**\s*(.+?)\s*$", re.M)
REQUIREMENTS_HEADING = re.compile(r"^##+\s+Requirements\b", re.M)
CELL = re.compile(r"^\|\s*(?:`|\*\*)?([A-Za-z0-9-]+)(?:`|\*\*)?[^|]*\|\s*\**([A-Z_]+)\**\s*\|", re.M)
TITLE = re.compile(r"^#\s+(.+?)\s*$", re.M)
EXERCISED_COUNT = re.compile(r"\(EXERCISED\s+(\d+)\)")
PROVENANCE_FILE = "openspec/SHA-PROVENANCE.md"
PROV_DATE = re.compile(r"Authored-at:\**\s*(\d{4}-\d{2}-\d{2})")
PROV_AGAINST = re.compile(r"Authored-against:\**\s*`([0-9a-f]{40})`")
PROV_CITE = re.compile(r"`([0-9a-f]{40})`")
BACKTICK_HEX = re.compile(r"`([0-9a-fA-F]{7,})`")

HEADER = """# OpenSpec index

> **Generated, not typed.** Status is derived from each spec's own closure
> table (the per-requirement `EXERCISED` / `WIRED` / `ABSENT` / `NOT_RUN`
> cells), the state ledger, or its explicit `Status:` line. A spec with no
> closure evidence is reported **UNKNOWN** rather than guessed at.
>
> **UNPROVEN** is not a new state word: it says a requirement claims
> `EXERCISED` while no ledger row proves it. `openspec/state-unproven.jsonl`
> records why, and editing the spec cannot promote a marker — proof is a ledger
> row with two resolved, ordered commits and a sealed evidence bundle, which
> the spec-state gate accepts and no prose edit produces.
>
> **DEFERRED** is a decision, not a backlog item. The single row marked
> DEFERRED below has its owner's answer (base-specs-01: the capability lives
> in the consuming game repo) and stays DEFERRED until that repo builds it —
> it is not closed by relabelling the line.

**{count} specs** — CLOSED {closed} · DEFERRED {deferred} · UNPROVEN {unproven} · PARTIAL {partial} · OPEN {open} · UNKNOWN {unknown}

Browse the [capability catalog](#capability-catalog), [active changes](#active-changes),
and [archived changes](#archived-changes) below.

| Spec | Title | Status | Evidence |
|---|---|---|---|
"""

FOOTER = """
## Reading the status

- **CLOSED** — every requirement row is `EXERCISED` **and** a ledger row proves
  it with two resolved, ordered commits and sealed evidence.
- **UNPROVEN** — at least one requirement claims `EXERCISED` (a closure cell or
  a terminal `Status:` line) without a proving ledger row. The marker file
  names each one and why; a spec edit cannot clear it.
- **PARTIAL** — some rows `EXERCISED`, at least one `WIRED`/`ABSENT`/
  `NOT_RUN`/`DIFFERS`. The gap is named in that spec.
- **OPEN** — no requirement reaches `EXERCISED`, or a non-terminal `Status:`
  line is the only authority.
- **UNKNOWN** — no closure table and no `Status:` line. A documentation gap,
  not a claim the work is unfinished. Fix by adding the closure table.
"""


def read_spec(path: Path) -> tuple[str, dict[str, str], str | None, list[str]]:
    """(title, cells, status line, requirement ids) for one published spec."""
    text = path.read_text(encoding="utf-8")
    title = TITLE.search(text)
    cells = dict(CELL.findall(text))
    preamble = REQUIREMENTS_HEADING.split(text, maxsplit=1)[0]
    status = STATUS_LINE.search(preamble)
    reqs = [rid for rid, block in spec_discovery._requirement_blocks(text)
            if not spec_discovery.DRAFT.search(block)]
    return (title.group(1).strip() if title else path.parent.name,
            {k: v for k, v in cells.items() if v in STATES},
            status.group(1).strip() if status else None,
            reqs)


def ledger_states(path: Path) -> dict[tuple[str, str], str]:
    """Latest recorded state per (spec, req); `at` is never used for ordering,
    so the last row in file order wins - the ledger is append-only."""
    out: dict[tuple[str, str], str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("schema") == "v1":
            out[(str(row.get("spec")), str(row.get("req")))] = str(row.get("to"))
    return out


def unproven_states(path: Path) -> dict[tuple[str, str], dict]:
    """Migration markers, keyed by (spec, req). A malformed marker is an error,
    never silently dropped: a marker that vanishes from the index would let an
    unproven requirement read as closed."""
    out: dict[tuple[str, str], dict] = {}
    if not path.is_file():
        return out
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            row = json.loads(line)
        except ValueError as e:
            raise ValueError(f"{path}:{lineno}: not JSON: {e}")
        if not isinstance(row, dict) or row.get("schema") != "unproven-v1":
            raise ValueError(f"{path}:{lineno}: row outside schema unproven-v1")
        for field in ("spec", "req", "claim", "provenance", "reason"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"{path}:{lineno}: missing or empty {field!r}")
        if row["provenance"] not in ("accepted", "rejected"):
            raise ValueError(f"{path}:{lineno}: provenance must be "
                             f"'accepted' or 'rejected', got {row['provenance']!r}")
        out[(row["spec"], row["req"])] = row
    return out


def classify(cap: str, cells: dict, status: str | None, reqs: list[str],
             rows: dict[tuple[str, str], str],
             markers: dict[tuple[str, str], dict]) -> tuple[str, str]:
    """(STATUS, Evidence cell) for one spec.

    Order of authority: the owner's DEFERRED decision, then per-requirement
    proof (a ledger row must prove every claimed `EXERCISED`), then the cell
    counts, then - only for a spec with no ledger row - its `Status:` prose.
    """
    if status and DEFERRED_WORD.search(status):
        return "DEFERRED", "Status: DEFERRED"

    ratcheted = any(spec == cap for (spec, _req) in rows)
    terminal_status = bool(status and TERMINAL_WORD.search(status))

    claimed: dict[str, str] = {}
    for req in reqs:
        if req in cells:
            claimed[req] = cells[req]
        elif (cap, req) in rows:
            claimed[req] = rows[(cap, req)]
        elif terminal_status:
            claimed[req] = "EXERCISED"  # a terminal Status line is a claim

    unproven: list[str] = []
    for req in reqs:
        proved = (claimed.get(req) == "EXERCISED"
                  and rows.get((cap, req)) == "EXERCISED")
        # A proving ledger row supersedes its migration marker (design 9.1:
        # "a later proof is a new ledger row, never a deletion"). The marker
        # still carries the rollup for an unproved claim: it records WHY, and
        # keeps a demoted-but-unprovable requirement visible as UNPROVEN.
        if not proved and ((cap, req) in markers
                           or claimed.get(req) == "EXERCISED"):
            unproven.append(req)
    if unproven:
        waived = sum(1 for req in unproven
                     if markers.get((cap, req), {}).get("provenance") == "accepted")
        detail = (f" ({waived} provenance-accepted, awaiting sealed evidence)"
                  if waived else "")
        return ("UNPROVEN",
                f"UNPROVEN — {len(unproven)} of {len(reqs)} requirement(s) "
                f"lack a proving ledger row{detail}")

    states = [claimed[req] for req in reqs if req in claimed]
    if states and all(s == "EXERCISED" for s in states) and len(states) == len(reqs):
        return "CLOSED", f"Status: CLOSED (EXERCISED {len(states)})"
    if states:
        exercised = sum(1 for s in states if s == "EXERCISED")
        if exercised == 0:
            return "OPEN", f"EXERCISED 0 of {len(reqs)}"
        return "PARTIAL", f"EXERCISED {exercised} of {len(reqs)}"
    if status and not ratcheted:
        word = re.match(r"^\s*\**\s*([A-Za-z]+)", status)
        label = (word.group(1) if word else "").upper()
        count = EXERCISED_COUNT.search(status)
        if TERMINAL_WORD.search(status):
            return "CLOSED", f"Status: {label}" + (f" (EXERCISED {count.group(1)})" if count else "")
        return "OPEN", f"Status: {label or 'OPEN'}"
    if ratcheted:
        return "UNKNOWN", "ledgered spec with no per-requirement state"
    return "UNKNOWN", "no closure table and no Status line"


def render(root: Path, ledger: Path, unproven: Path) -> str:
    specs = sorted(p for p in (root / "openspec" / "specs").glob("*/spec.md"))
    rows = ledger_states(ledger)
    markers = unproven_states(unproven)
    entries, counts = [], {"CLOSED": 0, "DEFERRED": 0, "UNPROVEN": 0,
                           "PARTIAL": 0, "OPEN": 0, "UNKNOWN": 0}
    capabilities = []
    for path in specs:
        cap = path.parent.name
        title, cells, status, reqs = read_spec(path)
        if title == f"{cap} Specification":
            # OpenSpec's scaffolded heading repeats the capability name; the
            # human title is the same words without the scaffold suffix.
            title = cap.replace("-", " ").capitalize()
        kind, evidence = classify(cap, cells, status, reqs, rows, markers)
        counts[kind] += 1
        capabilities.append((cap, title, reqs, kind))
        entries.append(f"| [`{cap}/spec.md`](specs/{cap}/spec.md) | {title} | **{kind}** | {evidence} |")
    head = HEADER.format(count=len(specs), closed=counts["CLOSED"],
                         deferred=counts["DEFERRED"], unproven=counts["UNPROVEN"],
                         partial=counts["PARTIAL"],
                         open=counts["OPEN"], unknown=counts["UNKNOWN"])
    return head + "\n".join(entries) + "\n" + FOOTER + spec_catalog.render(root, capabilities)


def active_packages(root: Path) -> list[str]:
    changes = root / "openspec" / "changes"
    if not changes.is_dir():
        return []
    names = []
    for entry in sorted(changes.iterdir()):
        if not entry.is_dir() or entry.name == "archive":
            continue
        if any((entry / m).is_file() for m in ("proposal.md", ".openspec.yaml", "tasks.md")):
            names.append(entry.name)
    return names


def check_provenance(root: Path) -> int:
    """Enforce pinned full-SHA provenance for every active change package.

    Absence of this check is unwired gates: a package with no `Authored-at`
    date and full-SHA `Authored-against`/`Citations` pins nothing its claims
    were checked against, and an abbreviated SHA is not provenance. Archived
    packages under `openspec/changes/archive/` predate the policy and are out
    of scope. Exit 0 pinned/none-active, 1 missing or malformed provenance.
    """
    packages = active_packages(root)
    if not packages:
        return 0
    path = root / PROVENANCE_FILE
    if not path.is_file():
        print(f"spec-index: PROVENANCE - {PROVENANCE_FILE} is missing for "
              f"{len(packages)} active change package(s)", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    current = None
    body: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(body)
            current, body = line[3:].strip(), []
        elif current is not None:
            body.append(line)
    if current is not None:
        sections[current] = "\n".join(body)
    errors = []
    for name in packages:
        if name not in sections:
            errors.append(f"{PROVENANCE_FILE}: no '## {name}' section")
            continue
        sec = sections[name]
        if not PROV_DATE.search(sec):
            errors.append(f"{PROVENANCE_FILE}: {name} lacks an Authored-at ISO date")
        if not PROV_AGAINST.search(sec):
            errors.append(f"{PROVENANCE_FILE}: {name} lacks a full 40-hex Authored-against")
        if "### Citations" not in sec or not PROV_CITE.search(sec.split("### Citations", 1)[1]):
            errors.append(f"{PROVENANCE_FILE}: {name} lacks a full-SHA citation")
    for match in BACKTICK_HEX.finditer(text):
        if len(match.group(1)) != 40:
            errors.append(f"{PROVENANCE_FILE}: '{match.group(1)}' is not a full 40-hex SHA")
    if errors:
        for err in errors:
            print(f"spec-index: PROVENANCE - {err}", file=sys.stderr)
        print("spec-index: PROVENANCE - unenforced provenance is unwired; pin "
              "'Authored-at' + full-SHA citations per active package", file=sys.stderr)
        return 1
    print(f"spec-index: provenance OK - {len(packages)} active package(s) pinned")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Render openspec/INDEX.md from spec data.")
    ap.add_argument("--repo", default=None, help="repo root (default: this script's repo)")
    ap.add_argument("--ledger", default="openspec/state-ledger.jsonl")
    ap.add_argument("--unproven", default="openspec/state-unproven.jsonl")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="rewrite openspec/INDEX.md")
    group.add_argument("--check", action="store_true", help="exit 1 when the file is not generated")
    args = ap.parse_args()

    # Layout contract (root-anchor-01/-03): the project root is a function of this
    # script's own location, so a consumer checkout writes into ITS openspec/, not
    # the DevGate tooling tree. Observed 2026-12-12 writing the tooling INDEX.md (#77).
    import sys as _sys
    _sys.path.insert(0, str(SCRIPTS / "lib"))
    from project_root import project_root_for  # noqa: E402
    root = Path(args.repo).resolve() if args.repo else project_root_for(SCRIPTS.parent)
    index = root / "openspec" / "INDEX.md"
    if not index.is_file():
        print(f"spec-index: {index} does not exist", file=sys.stderr)
        return 2
    try:
        rendered = render(root, root / args.ledger, root / args.unproven)
    except (OSError, ValueError) as e:
        print(f"spec-index: cannot read migration markers: {e}", file=sys.stderr)
        return 2

    if args.write:
        index.write_text(rendered, encoding="utf-8")
        print(f"spec-index: wrote {index}")
        return 0
    if args.check:
        committed = index.read_text(encoding="utf-8")
        status = check_provenance(root)
        if committed == rendered:
            print(f"spec-index: OK - {index.name} matches the generator")
            return status
        with tempfile.NamedTemporaryFile("w", suffix="-INDEX.md", delete=False,
                                         encoding="utf-8") as tf:
            tf.write(rendered)
            temp_path = tf.name
        diff = difflib.unified_diff(committed.splitlines(True), rendered.splitlines(True),
                                    fromfile="openspec/INDEX.md (committed)",
                                    tofile=f"openspec/INDEX.md ({temp_path}, generated)",
                                    n=3)
        sys.stderr.writelines(diff)
        print("spec-index: DRIFT - the committed index is not what the generator produces; "
              "run `python3 scripts/spec_index.py --write`", file=sys.stderr)
        return 1
    sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("spec-index", main(), standard=[__file__]))

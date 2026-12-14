#!/usr/bin/env python3
"""spec_state_gate.py — a spec-state transition exists only with a ledger row,
a resolved commit pair, work at the declared location, and sealed evidence.

Why this exists: `openspec/INDEX.md` states it is "Generated, not typed", and
nothing in the tree generated it. `Status: CLOSED` and a closure cell were
assertions a person typed. This gate makes the two records — the spec edit and
the ledger row — have to agree, and requires that a terminal closure be backed
by two resolved commits and a sealed bundle rather than by prose.

Contract: `openspec/changes/archive/2026-11-20-add-spec-state-ledger/design.md`.
Row schema and vocabulary are frozen there (sections 1 and 1.1); the row format
is `{"schema":"v1","spec":...,"req":...,"from":...,"to":...,"opened_commit":...,
"landed_commit":...,"tests":[...],"evidence":...,"at":...}`.

Checks (design section 2-6):
  1. changed-by-diff  ==  added-to-ledger      (either side alone fails)
  2. bounding commits resolve, are distinct, and are in strict ancestry order
     with `landed_commit` an ancestor of HEAD
  3. the `opened..landed` diff touches a file carrying `spec: <req-id>`, and
     that file still exists at HEAD
  4. terminal rows carry a sealed bundle that `scripts/evidence-validate.py`
     accepts, with a `passed` record for every test named — and the bundle
     cites its run (`run.json`: the command + the base, G7)
  5. a terminal spec has no requirement left non-terminal
  6. ratchet: a spec carrying a ledger row cannot revert to a free-text
     `Status:` line; its latest row per requirement must be terminal before a
     terminal status stands, and a row deletion is a violation (append-only)

Exit codes are frozen (design 1.6):
  0  every reconciled transition is sound
  1  at least one violation
  2  usage or configuration error (bad rev, missing ledger, unusable tree)
  3  nothing scanned (zero spec files, or an empty base..head range) — an empty
     scan is a failure, never a green pass

The gate never runs the tests it reads records for, and never treats a warning
as a pass for a terminal transition: an unresolvable commit, an absent bundle,
or a missing record is a violation.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS / "lib"))
import spec_discovery  # noqa: E402  (sibling module)

EXIT_PASS, EXIT_VIOLATION, EXIT_USAGE, EXIT_NOTHING = 0, 1, 2, 3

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
# Document-level status: `Status: CLOSED (...)`, `> **Status: DEFERRED** — ...`.
# Only the preamble above `## Requirements` is consulted, so a per-requirement
# "Status: planned" sentence inside a body is never mistaken for the spec's.
STATUS_LINE = re.compile(r"^[>\s]*\**Status:\**\s*(.+?)\s*$", re.M)
REQUIREMENTS_HEADING = re.compile(r"^##+\s+Requirements\b", re.M)
CELL = re.compile(r"^\|\s*(?:`|\*\*)?([A-Za-z0-9-]+)(?:`|\*\*)?[^|]*\|\s*\**([A-Z_]+)\**\s*\|", re.M)
TERMINAL_WORD = re.compile(r"^\s*\**\s*(closed|implemented|terminal|complete)\b", re.I)


def git(repo: Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout


def die(message: str, code: int) -> int:
    print(f"spec-state: {message}", file=sys.stderr)
    return code


def rev_resolves(repo: Path, rev: str) -> bool:
    rc, _ = git(repo, "cat-file", "-e", f"{rev}^{{commit}}")
    return rc == 0


def is_ancestor(repo: Path, older: str, newer: str) -> bool:
    rc, _ = git(repo, "merge-base", "--is-ancestor", older, newer)
    return rc == 0


def spec_files_at(repo: Path, rev: str) -> list[str]:
    """Published specs only, BOTH layouts the fleet ships.

    - `openspec/specs/<cap>/spec.md` and `docs/openspec/specs/<cap>/spec.md`
      (nested packages);
    - `docs/openspec/specs/<file>.md` (flat packages — the radicalopenmcp
      docs-tree; capability = the file stem).

    Before 2026-12-12 this globbed the first form only, so a docs-tree repo
    evaluated ZERO specs and the gate reported NOT_RUN — an honest zero-input
    verdict, but the ledger went unvalidated. The discovery now matches
    `spec_discovery.find_spec_files`.

    Change packages are excluded on purpose: their specs are deltas whose
    requirement text changes while a change is in flight, and a transition is a
    property of a published spec.
    """
    rc, out = git(repo, "ls-tree", "-r", "--name-only", rev, "--",
                  "openspec/specs", "docs/openspec/specs")
    if rc != 0:
        return []
    return [p for p in out.splitlines()
            if re.fullmatch(r"(?:docs/)?openspec/specs/[^/]+/spec\.md", p)
            or re.fullmatch(r"docs/openspec/specs/[^/]+\.md", p)]


def read_at(repo: Path, rev: str, path: str) -> str:
    rc, out = git(repo, "show", f"{rev}:{path}")
    return out if rc == 0 else ""


def _norm_status(line: str) -> str:
    """The status TEXT without its markdown emphasis (`**CLOSED**` -> CLOSED)."""
    return line.strip().strip("*").strip()


def spec_states(text: str) -> tuple[dict[str, str], str | None]:
    """(requirement -> cell value, spec Status line) for one spec file.

    A requirement with no closure cell is absent from the dict; the returned
    Status line is the fallback authority those specs use. Both are inputs to
    change detection, so editing either marks the requirement changed.
    """
    preamble = REQUIREMENTS_HEADING.split(text, maxsplit=1)[0]
    m = STATUS_LINE.search(preamble)
    return dict(CELL.findall(text)), (m.group(1).strip() if m else None)


def tree_states(repo: Path, rev: str) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """(capability, req) -> signature; capability -> Status line.

    A requirement's signature combines both authorities the design names — its
    closure cell and its spec's `Status:` line — so editing either one marks the
    requirement changed. It is `cell:<STATE>|status:<line>`, `cell:<STATE>`,
    `status:<line>`, or `absent` when the spec gives it neither.
    """
    signatures: dict[tuple[str, str], str] = {}
    statuses: dict[str, str] = {}
    for path in spec_files_at(repo, rev):
        _p = Path(path)
        cap = _p.parent.name if _p.name == "spec.md" else _p.stem
        text = read_at(repo, rev, path)
        cells, status = spec_states(text)
        if status is not None:
            status = _norm_status(status)
            statuses[cap] = status
            signatures[(cap, STATUS_REQ)] = f"status:{status}"
        for req, block in spec_discovery._requirement_blocks(text):
            if spec_discovery.DRAFT.search(block):
                continue  # SGA-02: an unreviewed draft is not a requirement yet
            parts = [f"cell:{cells[req]}"] if req in cells else []
            signatures[(cap, req)] = "|".join(parts) or "absent"
    return signatures, statuses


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


def marked_source(repo: Path, opened: str, landed: str, req: str) -> str | None:
    """None when the window touches a HEAD-resident file carrying the marker."""
    rc, out = git(repo, "diff", "--name-only", f"{opened}..{landed}")
    if rc != 0:
        return f"cannot diff {opened}..{landed}"
    touched = [p for p in out.splitlines() if p.strip()]
    if not touched:
        return f"{opened[:12]}..{landed[:12]} touches no file at all"
    for path in touched:
        rc, _ = git(repo, "cat-file", "-e", f"HEAD:{path}")
        if rc != 0:
            continue  # the touched file was deleted later; it cannot carry the marker now
        text = read_at(repo, "HEAD", path)
        for group in spec_discovery.MARKER.findall(text):
            if req in spec_discovery.ID.findall(group):
                return None
    # The gap-manifest surface (the second proof surface): a gap-proven
    # requirement's declared location is its implementation artifact — the
    # document-side marker (rule-proof-05: the artifact NAMES the
    # requirement). The window touching that artifact is the work landing.
    manifest = repo / ".guardrails" / "gap-features.json"
    if manifest.is_file():
        try:
            for f in json.loads(manifest.read_text(encoding="utf-8")).get("features", []):
                impl = (f.get("implementation") or {}).get("path", "")
                if f.get("id") == req and impl:
                    for path in touched:
                        if path.replace("\\", "/") == impl and req in read_at(repo, "HEAD", path):
                            return None
        except (OSError, json.JSONDecodeError, TypeError):
            pass
    return (f"no file changed in {opened[:12]}..{landed[:12]} carries "
            f"'spec: {req}' and still exists at HEAD")


def evidence_problem(repo: Path, bundle: str, expected: str, tests: list[str]) -> str | None:
    """None when the bundle validates against the row's digest and every named
    test has a passed record."""
    bdir = repo / bundle
    if not bdir.is_dir():
        return f"evidence bundle {bundle!r} does not exist"
    p = subprocess.run([sys.executable, str(SCRIPTS / "evidence-validate.py"),
                        str(bdir), "--expected", expected],
                       cwd=str(repo), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode == 30:
        return f"evidence-validate.py could not run on {bundle!r} (usage): {(p.stderr or p.stdout).strip()[:200]}"
    if p.returncode != 0:
        return f"evidence-validate.py rejected {bundle!r} (exit {p.returncode}): {(p.stderr or p.stdout).strip()[:200]}"
    records_path = bdir / "tests.json"
    if not records_path.is_file():
        return f"{bundle!r} carries no tests.json — a row's tests must be sealed records"
    manifest_path = bdir / "evidence-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        records = json.loads(records_path.read_text(encoding="utf-8"))["tests"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return f"{bundle!r} test records unreadable: {e}"
    sealed = {o.get("path") for o in manifest.get("objects", []) if isinstance(o, dict)}
    if "tests.json" not in sealed:
        return f"{bundle!r} tests.json is not a sealed manifest object — an unsealed record is a claim about the bundle, not part of it"
    for test in tests:
        if test not in records:
            return f"{bundle!r} has no record for test {test!r}"
        if str(records[test]) != "passed":
            return f"{bundle!r} records test {test!r} as {records[test]!r}, not 'passed'"
    # The run citation (G7): the records cite the run — the bundle carries a
    # run.json citing the command + the base (the doc-truth precedent,
    # 2026-11-15). New seals carry it as a manifest object; the pre-citation
    # bundles carry the recorded sidecar — sealing it there would re-seal the
    # bundle and move the row's manifest digest under the original row (the
    # staleness class the full-range triage names). Typed JSON, never an
    # execution receipt: the citation is the re-execution key.
    run_path = bdir / "run.json"
    if not run_path.is_file():
        return (f"{bundle!r} carries no run citation (run.json) — the records "
                f"cite the run (command + base), never a bare assertion")
    try:
        run_doc = json.loads(run_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return f"{bundle!r} run.json unreadable: {e}"
    command = run_doc.get("command") if isinstance(run_doc, dict) else None
    head = run_doc.get("head") if isinstance(run_doc, dict) else None
    if not isinstance(command, str) or not command.strip():
        return f"{bundle!r} run citation names no command"
    if not isinstance(head, str) or not head.strip():
        return f"{bundle!r} run citation names no base"
    rc, _ = git(repo, "cat-file", "-e", f"{head.strip()}^{{commit}}")
    if rc != 0:
        return (f"{bundle!r} run citation's base {head.strip()[:12]} does not "
                f"resolve in the repo")
    return None


def reconcile(repo: Path, base: str, head: str, ledger: str) -> list[str]:
    violations: list[str] = []

    base_sig, _ = tree_states(repo, base)
    head_sig, head_status = tree_states(repo, head)
    if not head_sig:
        return ["no published specs found at HEAD — an empty scan is a failure, not a pass"]
    for path in spec_files_at(repo, head):
        text = read_at(repo, head, path)
        ids = [r for r, block in spec_discovery._requirement_blocks(text)
               if not spec_discovery.DRAFT.search(block)]
        if not ids:
            _p = Path(path)
            _cap = _p.parent.name if _p.name == "spec.md" else _p.stem
            violations.append(
                f"{_cap}: no requirement identifiers in the supported "
                f"format — reported as unsupported, never as nothing to check")
    changed = {k for k in set(base_sig) | set(head_sig)
               if base_sig.get(k, "absent") != head_sig.get(k, "absent")}

    base_rows = ledger_rows(repo, base, ledger)
    head_rows = ledger_rows(repo, head, ledger)
    base_keys = {row_key(r) for r in base_rows}
    head_keys = {row_key(r) for r in head_rows}
    added = [r for r in head_rows if row_key(r) not in base_keys]
    removed = [r for r in base_rows if row_key(r) not in head_keys]

    for i, row in enumerate(added):
        problems = validate_row(row, i)
        if problems:
            violations.extend(problems)
            continue  # a row that is not schema-valid cannot be followed further
        key = (row["spec"], row["req"])
        if key not in changed:
            violations.append(
                f"row {i}: ledger adds {row['spec']}/{row['req']} -> {row['to']} but the spec's "
                f"state did not change between {base[:12]} and {head[:12]} — a row with no state edit")
        elif key[1] == STATUS_REQ:
            before = base_sig.get(key, "")
            after = head_sig.get(key, "")
            if before.replace("status:", "", 1) != row["from"]:
                violations.append(
                    f"row {i}: 'from' says {row['from']!r} but the status read "
                    f"{before.split(':', 1)[-1]!r} at {base[:12]}")
            if after.replace("status:", "", 1) != row["to"]:
                violations.append(
                    f"row {i}: 'to' says {row['to']!r} but the status reads "
                    f"{after.split(':', 1)[-1]!r} at {head[:12]}")
            continue
        else:
            before = cell_of(base_sig.get(key, ""))
            after = cell_of(head_sig.get(key, ""))
            if before is not None and before != row["from"]:
                violations.append(
                    f"row {i}: 'from' says {row['from']} but the cell read {before} at "
                    f"{base[:12]} — the row and the spec disagree about the prior state")
            elif before is None and row["from"] != "OPEN":
                violations.append(
                    f"row {i}: 'from' says {row['from']} but {key[0]}/{key[1]} had no closure cell "
                    f"at {base[:12]} — a prior state must be OPEN when no cell existed")
            if after is not None and after != row["to"]:
                violations.append(
                    f"row {i}: 'to' says {row['to']} but the cell reads {after} at "
                    f"{head[:12]} — the row and the spec disagree about the new state")
        opened, landed = row["opened_commit"], row["landed_commit"]
        if not rev_resolves(repo, opened):
            violations.append(f"row {i}: opened_commit {opened!r} does not resolve")
            continue
        if not rev_resolves(repo, landed):
            violations.append(f"row {i}: landed_commit {landed!r} does not resolve")
            continue
        if opened == landed:
            violations.append(f"row {i}: opened_commit equals landed_commit ({opened[:12]}) — a transition must span two commits")
            continue
        if not is_ancestor(repo, opened, landed):
            violations.append(f"row {i}: opened_commit {opened[:12]} is not an ancestor of landed_commit {landed[:12]}")
            continue
        if not is_ancestor(repo, landed, head):
            violations.append(f"row {i}: landed_commit {landed[:12]} is not an ancestor of {head[:12]}")
            continue
        # A status row's subject is the spec's Status line, not a requirement
        # marker: there is no `spec: spec-status` to find.
        problem = None if row["req"] == STATUS_REQ else \
            marked_source(repo, opened, landed, row["req"])
        if problem:
            violations.append(f"row {i}: {problem}")
            continue
        if row["to"] == TERMINAL:
            problem = evidence_problem(repo, row["evidence"], row["evidence_digest"], row["tests"])
            if problem:
                violations.append(f"row {i}: {problem}")

    ledgered = {(row["spec"], row["req"]) for row in added}
    for cap, req in sorted(changed - ledgered):
        violations.append(
            f"{cap}/{req}: state changed between {base[:12]} and {head[:12]} with no ledger row — "
            f"a transition without authority")

    for i, row in enumerate(removed):
        violations.append(
            f"removed row {i}: {row.get('spec')}/{row.get('req')} — the ledger is append-only; "
            f"a correction is a new row, never a deletion")

    for cap, status in sorted(head_status.items()):
        if not status or not TERMINAL_WORD.search(status):
            continue
        non_terminal = [req for (c, req), sig in head_sig.items()
                        if c == cap and "cell:" in sig
                        and f"cell:{TERMINAL}" not in sig.split("|")]
        if non_terminal:
            violations.append(
                f"{cap}: Status line says terminal ({status!r}) while {len(non_terminal)} "
                f"requirement(s) are not EXERCISED: {sorted(non_terminal)[:5]}")

    # Ratchet (design section 9, Gate 4.6): a spec that carries a ledger row
    # does not revert to free-text Status authority. Deleting its closure
    # table and asserting a terminal status cannot launder the state, because
    # the ledger's latest row per requirement - not the prose - must be
    # terminal. Append-only enforcement below rejects deleting the row that
    # would otherwise be the correction.
    latest: dict[tuple[str, str], str] = {}
    for row in head_rows:
        if isinstance(row, dict) and isinstance(row.get("spec"), str) \
                and isinstance(row.get("req"), str) and row["req"] != STATUS_REQ:
            latest[(row["spec"], row["req"])] = str(row.get("to"))
    ratcheted = {cap for (cap, _req) in latest}
    for cap, status in sorted(head_status.items()):
        if cap not in ratcheted or not status or not TERMINAL_WORD.search(status):
            continue
        demoted = sorted(req for (c, req) in head_sig
                         if c == cap and req != STATUS_REQ
                         and (cap, req) in latest
                         and latest[(cap, req)] != TERMINAL)
        if demoted:
            violations.append(
                f"{cap}: Status line says terminal ({status!r}) but the ledger's "
                f"latest row for {len(demoted)} requirement(s) is not {TERMINAL}: "
                f"{demoted[:5]} — a ledgered spec cannot revert to free-text "
                f"Status authority")
    return violations


def main() -> int:
    ap = argparse.ArgumentParser(description="Reconcile spec-state transitions against the ledger.")
    ap.add_argument("--repo", default=None, help="repo root (default: this script's repo, by layout)")
    ap.add_argument("--base", default="HEAD^", help="base revision (default HEAD^)")
    ap.add_argument("--head", default="HEAD", help="head revision (default HEAD)")
    # Resolved against the project root, never the process cwd: a consumer
    # layout otherwise reads the DevGate tooling's own ledger and reports
    # VIOLATION on rows whose base commits exist only in DevGate (#78).
    ap.add_argument("--ledger", default=None, help="ledger path (default: <project root>/openspec/state-ledger.jsonl)")
    args = ap.parse_args()

    # Layout contract (root-anchor-01/-03): resolve the project root from this
    # script's location, so a consumer checkout is evaluated against its OWN
    # openspec/ and state ledger rather than the DevGate tooling tree (#77, #78).
    import sys as _sys
    _sys.path.insert(0, str(SCRIPTS / "lib"))
    from project_root import project_root_for  # noqa: E402
    repo = Path(args.repo).resolve() if args.repo else project_root_for(SCRIPTS.parent)
    if not (repo / ".git").exists():
        return die(f"{repo} is not a git checkout", EXIT_USAGE)
    for rev in (args.base, args.head):
        if not rev_resolves(repo, rev):
            return die(f"revision {rev!r} does not resolve to a commit", EXIT_USAGE)
    rc, out = git(repo, "rev-list", "--count", f"{args.base}..{args.head}")
    if rc != 0:
        return die(f"cannot compute the range {args.base}..{args.head}", EXIT_USAGE)

    # ledger_rows() reads the ledger through `git show <rev>:<path>`, so the
    # value must stay REPO-RELATIVE. Default it against the resolved project
    # root and translate back to a repo-relative path; an absolute path here
    # makes every `git show` miss silently, which turns the gate into a pass.
    if args.ledger:
        ledger = args.ledger
    else:
        ledger = str((repo / "openspec" / "state-ledger.jsonl").relative_to(repo))
    violations = reconcile(repo, args.base, args.head, ledger)
    if not violations:
        print(f"spec-state: OK — {args.base}..{args.head} reconciled "
              f"({out.strip()} commit(s))")
        return EXIT_PASS
    if any("no published specs found" in v for v in violations):
        for v in violations:
            print(f"spec-state: {v}", file=sys.stderr)
        return EXIT_NOTHING
    for v in violations:
        print(f"spec-state: VIOLATION — {v}", file=sys.stderr)
    return EXIT_VIOLATION


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("spec-state", main(), standard=[__file__]))

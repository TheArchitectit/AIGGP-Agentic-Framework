#!/usr/bin/env python3
# spec: sga-01
"""Spec gap scanner: mechanical inventory-vs-coverage for a repository.

Turns spec_traceability.py's exit-2 config refusal ("no spec universe")
into an actionable, ranked gap list — WITHOUT softening that refusal
(SGA-06) and WITHOUT authoring requirement prose (SGA-01: every row
carries a file:line evidence pointer into source that was read, or it
is not emitted).

Honesty rails, from the MergeKingdom work order (2026-09-29):
  1. no evidence pointer -> no row.
  2. --draft output is born `<!-- draft: unreviewed -->` and is excluded
     from every coverage count (SGA-02; enforced in spec_discovery).
  3. CLAIMED-BUT-ABSENT is a lead section, never a requirement, and never
     fails --fail-on-gaps.
  4. "looked and found nothing" is stated as such — an empty inventory
     exits 2 with `unknown scope (no anchors found)`, never a silent 0.
  5. exits follow the secret-scan family: 0 no gaps · 1 gaps under
     --fail-on-gaps · 2 scanner unusable / config error. NOTE the contrast
     with game_session_start.py's inverted `2 refused / 1 cannot say` —
     documented, do not unify.

Coverage discovery is imported from scripts/lib/spec_discovery.py (SGA-05)
so this scanner and the traceability gate cannot report different numbers
for the same tree.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from spec_discovery import (ID, MARKER, collect_markers,  # noqa: E402
                            collect_requirements, find_spec_files)
from gate_common import load_skip_dirs  # noqa: E402

GD_CODE_START = re.compile(r"^(const|var|signal|enum|func|static func|@export)\b")
FUNC_DEF = re.compile(r"^static func |^func ")
CONST_DECL = re.compile(r"^const\s+([A-Z][A-Z0-9_]*)")
MARKER_IN_FILE = re.compile(r"(?://|#)\s*spec:")

# Inventory roots, game-shaped (the fleet's dominant repo class; a
# general-purpose repo yields a smaller inventory — never "nothing to
# spec" unless it truly found no anchors, SGA-04).
INVENTORY_DIRS = ("src/autoload", "src/core", "src/models", "src/ui",
                  "src/scenes", "data")
# The anchor file extensions. The built-in default is Godot's (the fleet's
# dominant repo class); a repo that declares its own inventory_dirs declares
# its anchor surface with them — a Python/TS repo's capabilities live in
# .py/.mjs/.ts/.sh, and a Godot-only anchor scan of such a repo finds
# nothing and exits 2 "unknown scope" forever (the hub's finding, G8: the
# gate that only worked in one repo shape). Same scope-file contract as
# inventory_dirs: absent file, absent key, or null -> the built-in.
ANCHOR_EXTS = (".gd",)
# A test-shaped file is not a capability anchor — it demonstrates a
# capability, it is not one (the declared roots carry their tests under
# tests/ trees or with the test_ name; an anchor inventory of them is
# noise, not leads).
TEST_SHAPED = re.compile(r"^(?:test_[^/]+|conftest\.[^/]+|[^/]+_test\.[A-Za-z0-9]+)$")
TEST_PARTS = frozenset({"tests", "test", "__tests__", "fixtures", "testfixtures"})
# A project whose tree is not game-shaped declares its own anchors in the
# fleet's existing scope contract, e.g. {"inventory_dirs": ["scripts"]}.
# NeonDash keeps its code under scripts/ and tools/, so the game-shaped
# defaults found nothing there and the scanner exited 2 ("unknown scope")
# forever - honest, and permanently ignorable, which is the same outcome.
# ONE scope file per repo (fw-scope-01): the same .guardrails/scope.json that
# already carries skip_dirs / source_dirs, never a second contract. Absent
# file, absent key, or a null value all mean "use the built-ins"; a malformed
# one is a configuration error, because a declared scope that gets ignored is
# worse than none.
ANCHOR_SCOPE_FILE = ".guardrails/scope.json"


def anchor_dirs(root: Path) -> tuple[tuple[str, ...], tuple[str, ...], str]:
    """(dirs, exts, where they came from) - gate-anchor-scope-01.

    # spec: gate-anchor-scope-01
    The source travels with the dirs because SGA-04's honest empty has to say
    what it looked at: "no anchors under the built-in game defaults" is a
    different sentence from "no anchors under your own scope.json", and only
    the first one means the scanner is wrong for this repo.
    """
    cfg = root / ANCHOR_SCOPE_FILE
    if not cfg.is_file():
        return INVENTORY_DIRS, ANCHOR_EXTS, "built-in game defaults"
    data = json.loads(cfg.read_text(encoding="utf-8"))
    dirs = data.get("inventory_dirs")
    exts = data.get("anchor_exts")
    if dirs is None:
        dirs = list(INVENTORY_DIRS)
    if exts is None:
        exts = list(ANCHOR_EXTS)
    if not isinstance(dirs, list) or not dirs:
        raise ValueError(f"{cfg}: inventory_dirs must be a non-empty list"
                         " (or absent for the built-in defaults)")
    if not isinstance(exts, list) or not exts:
        raise ValueError(f"{cfg}: anchor_exts must be a non-empty list"
                         " (or absent for the built-in '.gd' default)")
    for e in exts:
        if not (isinstance(e, str) and e.startswith(".") and len(e) > 1):
            raise ValueError(f"{cfg}: bad anchor_exts entry {e!r}"
                             " (an extension like '.py')")
    cleaned = []
    for d in dirs:
        name = str(d).strip().rstrip("/")
        p = Path(name)
        if not name:
            raise ValueError(f"{cfg}: bad inventory_dirs entry {d!r}")
        if name != "." and (p.is_absolute() or ".." in p.parts):
            # coh-sec-01, same rule as the size gate's walk roots: a declared
            # anchor must stay inside the repo, or the swept surface silently
            # widens past everything the gate can answer for.
            raise ValueError(f"{cfg}: inventory_dirs entry refused: {name!r} "
                             "escapes the repo root")
        cleaned.append(name)
    return tuple(cleaned), tuple(exts), ANCHOR_SCOPE_FILE


def kebab(stem: str) -> str:
    return stem.replace("_", "-")


def file_anchor(path: Path, root: Path) -> dict:
    """Evidence pointer: repo-relative path, first code line..last line."""
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    first = next((i + 1 for i, ln in enumerate(lines) if GD_CODE_START.match(ln)), 1)
    return {"path": str(path.relative_to(root)), "line": first,
            "end_line": len(lines), "lines": len(lines)}


def _anchor_row(caps: dict, path: Path, root: Path) -> None:
    """One anchor file -> its capability row (evidence pointer + the marker
    count + the marker-carried requirement ids — the hub's coverage axis: a
    file's markers name the requirements it implements, and the spec surface
    may live under a different name than the file stem)."""
    cap = kebab(path.stem)
    row = caps.setdefault(cap, {"capability": cap, "anchors": [],
                                "markers": 0, "funcs": 0, "ids": []})
    row["anchors"].append(file_anchor(path, root))
    text = path.read_text(encoding="utf-8", errors="ignore")
    row["markers"] += len(MARKER_IN_FILE.findall(text))
    row["funcs"] += len(FUNC_DEF.findall(text))
    for group in MARKER.findall(text):
        row["ids"].extend(ID.findall(group))


def build_inventory(root: Path, dirs: tuple[str, ...] = INVENTORY_DIRS,
                    exts: tuple[str, ...] = ANCHOR_EXTS,
                    skip_dirs: frozenset[str] = frozenset()) -> list[dict]:
    """Capability candidates named from files that exist — never invented."""
    caps = {}
    for d in dirs:
        base = root / d
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            # Match the path RELATIVE to the scanned root. `path` comes from
            # root.rglob(), so it is absolute and its parts include every
            # ancestor directory; intersecting those against skip_dirs means a
            # checkout living under a directory named like a skip entry (build,
            # dist, vendor, ...) matches EVERY file and discovers zero anchors.
            # Observed 2026-12-12 on a repo under /mnt/data/git (#76).
            if skip_dirs.intersection(path.relative_to(root).parts):
                continue  # the scope contract's walk exclusions (fw-scope-01)
            if "__pycache__" in path.parts:
                continue
            if path.suffix == ".gd":
                stem = path.stem
                if stem in ("main",):  # scene entry points are not capabilities
                    continue
                _anchor_row(caps, path, root)
            elif path.suffix in exts:
                # the declared anchor surface: test-shaped files demonstrate
                # capabilities, they are not capabilities (the noise rail).
                if TEST_SHAPED.search(path.name) or TEST_PARTS.intersection(path.parts):
                    continue
                _anchor_row(caps, path, root)
            elif path.suffix == ".json" and base.name == "data":
                cap = kebab(path.stem)
                caps.setdefault(cap, {"capability": cap, "anchors": [],
                                      "markers": 0, "funcs": 0, "ids": []})
                caps[cap]["anchors"].append(file_anchor(path, root))
    return list(caps.values())


def spec_capabilities(root: Path) -> set:
    """Capability names the coverage side actually has spec files for."""
    out = set()
    for spec in find_spec_files(root):
        out.add(kebab(spec.parent.name if spec.name == "spec.md" else spec.stem))
    return out


def _src_blob(root: Path) -> str:
    parts = []
    for path in sorted((root / "src").rglob("*.gd")) if (root / "src").is_dir() else []:
        parts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(parts)


TRACK_EMIT = re.compile(r'track_event\(\s*"([a-z_][a-z0-9_]*)"')


def claimed_but_absent(root: Path) -> list[dict]:
    """Sec.C leads: mechanical, evidence-pointed claims with no code.

    Two classes, both verified as IDENTIFIER ABSENCE in a defined search
    surface — never behavior inference. Deliberately dropped after the
    first testbed run: `signal-orphan` (a signal with no textual listener
    is NOT provably dead — Godot binds via .tscn ConnectSignal and via
    dynamic access, and this class re-emitted GAPS.md Sec.E's retired
    production_ready lie) and prose `doc-claim` (backtick tokens in docs
    are names, not claims; the harvest picked up the fixture's own
    strikethrough Sec.E text and file names). Under-claiming is honest;
    these two were not.

    Classes kept:
      const-dead    : `const NAME` defined with no other word-boundary
                      reference anywhere under src/
      event-claimed : a quest template's `"event"` value with no
                      `track_event("<ev>")` emitter anywhere under src/
                      (the work order's own dead-quest criterion)
    Every row cites the anchor that made the claim plus the swept surface.
    Rail 3: leads only — never promoted, never fails --fail-on-gaps.
    """
    rows = []
    if not (root / "src").is_dir():
        return rows
    blob = _src_blob(root)
    for path in sorted((root / "src").rglob("*.gd")):
        if "_scratch" in path.name:
            continue  # files the owner parked are not claim surfaces
        text = path.read_text(encoding="utf-8", errors="ignore")
        for i, ln in enumerate(text.splitlines()):
            m = CONST_DECL.match(ln.strip())
            if m and len(re.findall(rf"\b{m.group(1)}\b", blob)) <= 1:
                rows.append({"kind": "const-dead", "claim": m.group(1),
                             "evidence": f"{path.relative_to(root)}:{i + 1}",
                             "note": "defined; no other reference in src/"})
    emitters = set(TRACK_EMIT.findall(blob))
    if (root / "data").is_dir():
        for path in sorted((root / "data").glob("*.json")):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for i, ln in enumerate(text.splitlines()):
                for ev in re.findall(r'"event"\s*:\s*"([a-z_][a-z0-9_]*)"', ln):
                    if ev not in emitters:
                        rows.append({"kind": "event-claimed", "claim": ev,
                                     "evidence": f"{path.relative_to(root)}:{i + 1}",
                                     "note": "quest template event; no "
                                             "track_event emitter in src/"})
    return rows


def scan(root: Path) -> dict:
    # gate-anchor-scope-01: the anchor set is configuration, not destiny.
    dirs, exts, anchor_source = anchor_dirs(root)
    # The walk exclusions ride the same scope contract (fw-scope-01): the
    # declared roots' node_modules/vendor trees are not capability anchors.
    skip_dirs = load_skip_dirs()
    inventory = build_inventory(root, dirs, exts, skip_dirs)
    covered_caps = spec_capabilities(root)
    requirements = collect_requirements(root)
    # The hub's coverage axis (G8): a source file's markers name the
    # requirements it implements — the spec surface may live under a
    # different name than the file stem (scripts/spec_state_gate.py IS the
    # spec-state-ledger capability's implementation). A row is spaced when
    # its stem names a spec directory OR any marker-carried id resolves to
    # a declared requirement.
    covered_ids = {rid for reqs in requirements.values() for rid in reqs}
    markers = collect_markers(root)

    def _spaced(c: dict) -> bool:
        return (c["capability"] in covered_caps
                or any(i in covered_ids for i in c.get("ids", ())))

    unspaced = [c for c in inventory if not _spaced(c) and c["markers"] == 0]
    partially_tracked = [c for c in inventory
                         if not _spaced(c) and c["markers"] > 0]
    for row in unspaced + partially_tracked:
        row["evidence"] = "; ".join(f"{a['path']}:{a['line']}-{a['end_line']}"
                                    for a in row["anchors"])
    # worst-tracked first: biggest untracked surface leads (the --ratchet
    # ethic — track the bottom of the pile, not the top).
    unspaced.sort(key=lambda c: -sum(a["lines"] for a in c["anchors"]))
    partially_tracked.sort(key=lambda c: -c["markers"])

    uncovered_ids = []
    for capability, reqs in sorted(requirements.items()):
        for rid, spec in sorted(reqs.items()):
            if rid not in markers:
                uncovered_ids.append({"id": rid, "capability": capability,
                                      "evidence": str(spec.relative_to(root))})
    total_ids = sum(len(r) for r in requirements.values())

    cba = claimed_but_absent(root)
    return {
        "root": str(root),
        "inventory": {
            "capabilities": len(inventory),
            "anchor_dirs": list(dirs),
            "anchor_exts": list(exts),
            "anchor_source": anchor_source,
            "unspaced": unspaced,
            "partially_tracked": partially_tracked,
        },
        "coverage": {
            "requirement_ids": total_ids,
            "uncovered_ids": uncovered_ids,
        },
        "claimed_but_absent": cba,
        "summary": {
            "unspaced": len(unspaced),
            "partially_tracked": len(partially_tracked),
            "uncovered_ids": len(uncovered_ids),
            "claimed_but_absent": len(cba),
        },
    }


def human_table(report: dict) -> list[str]:
    s = report["summary"]
    out = [f"spec-gap-scan: {report['root']}",
           f"  anchors={len(report['inventory'].get('anchor_dirs', []))} dir(s) "
           f"from {report['inventory'].get('anchor_source', 'built-in game defaults')} "
           f"({', '.join(report['inventory'].get('anchor_dirs', [])) or 'none'})",
           f"  capabilities={report['inventory']['capabilities']} "
           f"unspaced={s['unspaced']} partially_tracked={s['partially_tracked']} "
           f"uncovered_ids={s['uncovered_ids']}/{report['coverage']['requirement_ids']} "
           f"claimed_but_absent={s['claimed_but_absent']}"]
    if report["inventory"]["unspaced"]:
        out.append("  UNSPACED capabilities (worst-tracked first):")
        for c in report["inventory"]["unspaced"][:20]:
            out.append(f"    {c['capability']}  [{c['evidence']}]")
        if s["unspaced"] > 20:
            out.append(f"    … {s['unspaced'] - 20} more (see --json)")
    if report["coverage"]["uncovered_ids"]:
        out.append("  UNCOVERED requirement IDs (in specs, no source marker):")
        for r in report["coverage"]["uncovered_ids"][:20]:
            out.append(f"    {r['id']} ({r['capability']}) [{r['evidence']}]")
        if s["uncovered_ids"] > 20:
            out.append(f"    … {s['uncovered_ids'] - 20} more (see --json)")
    if report["claimed_but_absent"]:
        out.append("  CLAIMED-BUT-ABSENT — leads only, never requirements:")
        for r in report["claimed_but_absent"][:20]:
            out.append(f"    {r['kind']}: {r['claim']} [{r['evidence']}] — {r['note']}")
        if s["claimed_but_absent"] > 20:
            out.append(f"    … {s['claimed_but_absent'] - 20} more (see --json)")
    return out


def scaffold_stub(cap: dict, root: Path, draft: bool) -> Path:
    """Evidence stub at openspec/specs/<capability>/spec.md — never prose.

    --scaffold alone leaves the requirement slot EMPTY: no `<!-- id: -->`
    marker, because a generated stub cannot claim coverage it has not
    earned (SGA-01: the scanner does not author requirement prose).
    --draft additionally fills one slot with a generated ID born
    `<!-- draft: unreviewed -->` — spec_discovery excludes those from
    every coverage count until a human deletes the marker (SGA-02).
    Either way the stub keeps evidence anchors, and scaffold output can
    never include CLAIMED-BUT-ABSENT rows (rail 3).
    """
    path = root / "openspec" / "specs" / cap["capability"] / "spec.md"
    if path.exists():
        return path  # idempotent: re-running proposes nothing over existing specs
    evidence = "\n".join(f"- `{a['path']}:{a['line']}-{a['end_line']}` "
                         f"({a['lines']} lines)" for a in cap["anchors"])
    body = [f"# {cap['capability']}",
            "",
            "<!-- scaffolded by spec_gap_scan.py — evidence pointers only. -->",
            "",
            "## Purpose",
            "",
            "Capability anchors observed in source; this stub records where,",
            "not what. Fill the requirement slot(s) after reading the code.",
            "",
            "## Requirements",
            ""]
    if draft:
        rid = f"{cap['capability']}-gap-01"
        body += [f"### Requirement: {cap['capability']} SHALL implement "
                 "its evidenced behavior",
                 f"<!-- id: {rid} -->",
                 "<!-- draft: unreviewed -->",
                 "",
                 "TODO: reviewed prose is required before this counts (delete "
                 "the draft marker).",
                 "",
                 "#### Scenario: evidence",
                 "TODO: write the scenario.",
                 ""]
    else:
        body += ["### Requirement: TODO — unreviewed scaffold, no ID issued",
                 "(no requirement is claimed until a human authors it and "
                 "adds an id marker; the text of this stub must never contain "
                 "one, even as an example — discovery would parse it)",
                 ""]
    body += ["", "## Evidence", "", evidence, ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(body), encoding="utf-8")
    return path


DEFAULT_REPORT_REL = Path(".guardrails") / "spec-gap-report.json"


def write_report(report: dict, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    tmp.replace(dest)
    return dest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--write-report", nargs="?", const="", default=None,
                        metavar="PATH",
                        help="write the JSON report to PATH (default: "
                             "<root>/.guardrails/spec-gap-report.json) for "
                             "game_session_start.py without changing stdout")
    parser.add_argument("--fail-on-gaps", action="store_true")
    parser.add_argument("--scaffold", action="store_true",
                        help="write openspec/specs/<capability>/spec.md "
                             "stubs with evidence pointers (no prose) for "
                             "every UNSPACED capability")
    parser.add_argument("--draft", action="store_true",
                        help="with --scaffold: fill requirement slots marked "
                             "<!-- draft: unreviewed --> (excluded from counts)")
    args = parser.parse_args()
    root = args.root.resolve()

    if not root.is_dir():
        print(f"spec-gap-scan: not a directory: {root}", file=sys.stderr)
        return 2
    try:
        report = scan(root)
    except json.JSONDecodeError as exc:
        # Named before ValueError: JSONDecodeError IS a ValueError, and the
        # json module's message does not say which file it choked on.
        print(f"spec-gap-scan: cannot read {ANCHOR_SCOPE_FILE}: {exc}",
              file=sys.stderr)
        return 2
    except ValueError as exc:
        # gate-anchor-scope-01: a declared scope that cannot be read is a
        # configuration error, never a silent fall back to the defaults - the
        # defaults are exactly the "unknown scope" this file was written for.
        print(f"spec-gap-scan: {exc}", file=sys.stderr)
        return 2
    if report["inventory"]["capabilities"] == 0:
        # SGA-04: an honest empty is NOT a pass — distinct wording, exit 2.
        print("spec-gap-scan: unknown scope (no anchors found) — looked at "
              f"{root}, no capability anchors under "
              f"{', '.join(report['inventory']['anchor_dirs'])} "
              f"({report['inventory']['anchor_source']})",
              file=sys.stderr)
        return 2

    if args.draft and not args.scaffold:
        print("spec-gap-scan: --draft only applies with --scaffold",
              file=sys.stderr)
        return 2
    if args.scaffold:
        wrote = 0
        for cap in report["inventory"]["unspaced"]:
            # unspaced means no spec file exists by construction; scaffold_stub
            # still refuses to overwrite anything it finds there.
            path = scaffold_stub(cap, root, args.draft)
            wrote += 1
            print(f"spec-gap-scan: scaffold {'draft ' if args.draft else 'stub '}"
                  f"for {cap['capability']} -> "
                  f"{path.relative_to(root)}")
        print(f"spec-gap-scan: wrote {wrote}/{len(report['inventory']['unspaced'])}"
              f" scaffold{' drafts' if args.draft else ' stubs'}; scaffolds are "
              "not requirements — review before counting (SGA-02)")
        # Scaffold mode writes files and exits before the report/exit-code
        # path: the gap verdict belongs to the scan run that found them.
        return 0

    if args.write_report is not None:
        dest = (Path(args.write_report) if args.write_report
                else root / DEFAULT_REPORT_REL).resolve()
        write_report(report, dest)

    if args.as_json:
        print(json.dumps(report, indent=1))
    else:
        for line in human_table(report):
            print(line)

    gaps = report["summary"]["unspaced"] + report["summary"]["partially_tracked"] \
        + report["summary"]["uncovered_ids"]
    # claimed_but_absent NEVER contributes (rail 3).
    if args.fail_on_gaps and gaps:
        return 1
    return 0


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("spec-gap-scan", main(), standard=[__file__]))

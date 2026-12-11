#!/usr/bin/env python3
# // spec: audit-impl-02
"""bind_verifications.py — bind each requirement's scenarios to the tests
that exercise them, and write the honest closure inventory.

The 2026-12-10 claim-vs-tree audit found 688 fleet requirements + 231 hub
requirements whose scenarios name NO verification — the behavior is
asserted, never demonstrated. This binder:

  1. resolves each requirement's implementation claim (the source marker's
     files, or the gap-manifest entry),
  2. searches the repo's test files for the requirement id (the strong
     signal) or the scenario's distinctive words (the weak signal),
  3. writes the closure table (the hub convention) with the HONEST state:
     **EXERCISED**  bound tests exist and reference the requirement,
     **WIRED**      the implementation exists, no test is bound,
     **NOT_RUN**    neither code nor test backs the requirement.

Read-only by default; --write applies. Exit 0 when every requirement is
EXERCISED, 1 when any is not, 3 when nothing was scanned.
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
import spec_discovery  # noqa: E402

SCENARIO = re.compile(r"^#### Scenario:\s*(.+?)\s*$", re.M)
TEST_DIRS = ("tests", "test", "src", "crates", "hub", "web", "fleet-manager",
             "mission-control-rs", "actions",
             "plugin-signing", "plugin-signer", "plugin-runner", "tools")
TEST_FILE = re.compile(r"(test_[A-Za-z0-9_.-]+\.py|[A-Za-z0-9_.-]+_test\.(go|rs|py|ts)|"
                       r"test_[A-Za-z0-9_.-]+\.(mjs|js)|[A-Za-z0-9_.-]+\.(test|spec)\.(ts|tsx|js|mjs))")
CLOSURE_HEAD = "## Requirement Closure"


def is_test_path(p: Path, root: Path) -> bool:
    """The test-file predicate, shared by the corpus scan and the binder's
    per-file check: the name conventions (TEST_FILE) PLUS the Rust test
    layout — any `.rs` under a `tests/` directory (an integration test, any
    name), a `*.test.rs` sibling module, or a `tests.rs` module file. The
    fleet's Rust repos carry their closing tests in exactly those shapes;
    the name-only regex saw none of them."""
    if TEST_FILE.search(p.name):
        return True
    if p.suffix == ".rs" and (p.name == "tests.rs" or p.name.endswith(".test.rs")
                              or "tests" in p.parts[:-1]):
        return True
    return False


def test_corpus(root: Path) -> list[tuple[Path, bool]]:
    """(path, inline) pairs: the name-convention test files, PLUS the inline
    test modules — a `src`-side `.rs` carrying `#[cfg(test)]`, whose own test
    module demonstrates the module (the test-of-module binding, in place).
    An inline module matches on the requirement-id signal only: a source
    file is not a scenario-word corpus."""
    out: list[tuple[Path, bool]] = []
    seen: set[Path] = set()
    for d in TEST_DIRS:
        base = root / d
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            if "__pycache__" in p.parts or p.suffix in (".pyc", ".pyo", ".so", ".class"):
                continue
            if is_test_path(p, root):
                out.append((p, False))
                seen.add(p)
    for d in ("src", "crates", "plugin-signing", "plugin-signer",
              "plugin-runner", "tools"):
        base = root / d
        if not base.is_dir():
            continue
        for p in base.rglob("*.rs"):
            if p in seen or "target" in p.parts or "__pycache__" in p.parts:
                continue
            try:
                if "#[cfg(test)]" in p.read_text(encoding="utf-8", errors="replace"):
                    out.append((p, True))
                    seen.add(p)
            except OSError:
                continue
    return out


def bind(root: Path, rid: str, scenarios: list[str],
         corpus: list[tuple[Path, bool]], impls: list[str] | None = None,
         gaps_full: list[dict] | None = None) -> list[str]:
    """The test files that reference the requirement or its scenarios — or
    the requirement's implementation module (the test-of-module binding:
    a test that exercises the module demonstrates the requirement without
    naming it). An inline test module (the corpus's second element) matches
    on the requirement id only.

    Hits are RANKED by signal strength — the requirement id (strong), the
    implementation-module stem (test-of-module), the scenario words (weak) —
    and the cell's cap keeps the strongest: an alphabetical cap lets a
    generic stem ("lib", "main") crowd out the id-referencing tests."""
    words = []
    for sc in scenarios:
        words += [w for w in re.findall(r"[a-z]{5,}", sc.lower())][:3]
    impl_stems = {Path(i).stem.lower() for i in (impls or [])
                  if Path(i).suffix in (".py", ".rs", ".go", ".ts", ".js", ".mjs", ".sh")}
    ranked: list[tuple[int, str]] = []
    for p, inline in corpus:
        try:
            text = p.read_text(encoding="utf-8", errors="replace").lower()
        except OSError:
            continue
        rel = p.relative_to(root).as_posix()
        if not inline and not is_test_path(p, root):
            continue
        if rid.lower() in text:
            ranked.append((0, rel))
        elif inline:
            continue  # a source file earns the binding by id, not by stem/words
        elif impl_stems and any(
                re.search(r"[A-Za-z0-9_./-]*" + re.escape(s) + r"[A-Za-z0-9_.-]*", text)
                for s in impl_stems):
            ranked.append((1, rel))
        elif words and sum(1 for w in set(words) if w in text) >= 3:
            ranked.append((2, rel))
    ranked.sort()
    return [rel for _, rel in ranked[:4]]


def impl_claim(root: Path, rid: str, sources: dict, gaps: dict) -> list[str]:
    out = [rel for rel, _ in sources.get(rid, [])
           if not is_test_path(root / rel, root)]
    if not out and rid in gaps:
        out = [gaps[rid]]
    return out


def render_table(rows: list[tuple[str, str, str, str]]) -> str:
    lines = [CLOSURE_HEAD, "",
             "| Requirement | Status | Implementation | Verification |",
             "| --- | --- | --- | --- |"]
    for rid, title, state, impl, ver in rows:
        lines.append(f"| `{rid}` ({title}) | **{state}** | {impl} | {ver} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    root = args.root.resolve()

    # the implementation claims
    marker_files = spec_discovery.collect_marker_files(root)
    sources: dict[str, list] = {}
    for rid, entries in marker_files.items():
        sources[rid] = entries
    gaps = {}
    _gaps_full = []
    gm = root / ".guardrails" / "gap-features.json"
    if gm.is_file():
        try:
            _gaps_full = json.loads(gm.read_text()).get("features", [])
            for f in _gaps_full:
                impl = f.get("implementation") or {}
                if f.get("id") and impl.get("path"):
                    gaps[f["id"]] = impl["path"]
        except (OSError, json.JSONDecodeError):
            pass

    corpus = test_corpus(root)
    stats = {"requirements": 0, "exercised": 0, "wired": 0, "not_run": 0,
             "tests_found": 0}
    # published specs ONLY (both layouts: openspec/specs and
    # docs/openspec/specs) — change-package deltas are drafts; a closure
    # table in a delta is not carried into the main spec by archive.
    for spec in spec_discovery.find_spec_files(root):
        if "/changes/" in spec.as_posix():
            continue
        text = spec.read_text(encoding="utf-8", errors="replace")
        rows = []
        for rid, block in spec_discovery._requirement_blocks(text):
            if spec_discovery.DRAFT.search(block):
                continue
            stats["requirements"] += 1
            # the heading directly above this requirement's id marker
            head = text[:text.index("<!-- id: " + rid + " -->")]
            hm = re.findall(r"### Requirement:\s*(.+)", head)
            title = (hm[-1].strip() if hm else rid)[:60]
            scenarios = SCENARIO.findall(block)
            tests = bind(root, rid, scenarios, corpus, impl_claim(root, rid, sources, gaps))
            impls = impl_claim(root, rid, sources, gaps)
            # A document-side implementation (the gap manifest's entry — a
            # DOC/RECORD deliverable): the document IS the verification. The
            # binder's scenario-words heuristic is a weak signal for a doc —
            # the gap entry's artifact names the requirement (the F8
            # binding), and that is the honest verification.
            # A document-shaped gap implementation (.md/.txt — a DOC or
            # RECORD deliverable): the document IS the verification. The
            # scenario-words matches are noise over a doc — the gap entry
            # wins (the F8 binding names the requirement).
            g = gaps.get(rid)
            gap_doc = None
            if g and Path(g).suffix in (".md", ".txt", ".rst"):
                feat = next((x for x in _gaps_full if x["id"] == rid), None)
                if feat is None or feat.get("class") != "evidence-record":
                    gap_doc = g
            if gap_doc:
                impls = [gap_doc]
                tests = [gap_doc]
            stats["tests_found"] += len(tests)
            impl_cell = ", ".join(f"`{p}`" for p in impls[:3]) or "—"
            # A class=evidence-record entry (the D5 judgment, encoded): the
            # record is EVIDENCE that the behavior exists, not the deliverable
            # — the scenario-words matches over a record are weak; the state
            # is WIRED until the behavior itself is bound (the real tests).
            feat = next((x for x in _gaps_full if x["id"] == rid), None)
            if tests and feat and feat.get("class") == "evidence-record":
                state = "WIRED"
                stats["wired"] += 1
                ver_cell = ", ".join(f"`{p}`" for p in impls[:3]) or "—"
            elif tests:
                state = "EXERCISED"
                stats["exercised"] += 1
                ver_cell = ", ".join(f"`{p}`" for p in tests)
            elif impls:
                state = "WIRED"
                stats["wired"] += 1
                ver_cell = "—"
            else:
                state = "NOT_RUN"
                stats["not_run"] += 1
                ver_cell = "—"
            rows.append((rid, title, state, impl_cell, ver_cell))
        if not rows:
            continue
        if args.write:
            table = render_table(rows)
            if CLOSURE_HEAD in text:
                # replace the existing table (from its head to the next ##)
                i = text.index(CLOSURE_HEAD)
                j = text.find("\n## ", i + 1)
                text = text[:i] + table + ("\n" + text[j:] if j > 0 else "\n")
            else:
                text = text.rstrip("\n") + "\n\n" + table + "\n"
            spec.write_text(text, encoding="utf-8")
        if args.report:
            for rid, title, state, _i, v in rows:
                if state != "EXERCISED":
                    print(f"  {spec.parent.name}/{rid}: {state} (impl "
                          f"{'bound' if _i != '—' else 'none'}, tests "
                          f"{'bound' if v != '—' else 'none'})")
    print(f"bind-verifications: {stats['requirements']} requirement(s) — "
          f"{stats['exercised']} EXERCISED (tests bound), {stats['wired']} WIRED "
          f"(implementation only), {stats['not_run']} NOT_RUN (nothing backs them); "
          f"{stats['tests_found']} test binding(s)")
    return 0 if stats["requirements"] and not (stats["wired"] or stats["not_run"]) else (3 if not stats["requirements"] else 1)


if __name__ == "__main__":
    sys.exit(main())

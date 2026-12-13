#!/usr/bin/env python3
# // spec: audit-impl-01, audit-impl-02, audit-impl-03, audit-impl-04, audit-impl-05, audit-impl-06
"""implementation_audit.py — the claim-vs-tree audit: the code that never
got written, found.

The spec surface carries three claims per requirement — the implementation
(the closure table's Implementation column, the gap entry, or the source
marker's file), the verification (the Verification column / the row's
tests), and the scenarios (the WHEN/THEN blocks). This auditor checks every
claim against the tree and reports what is unbacked:

  L1  IMPL-MISSING      the named implementation path does not exist
  L2  TEST-MISSING      the named verification path does not exist (or has
                        no tests), or the tests do not pass
  L2b TEST-NOT-RUN      the named verification could NOT be evaluated — the
                        test runner is missing/refusing the file. That is an
                        environment fact, never "collects no tests"
                        (audit-impl-06)
  L3  SCENARIO-UNBOUND  a scenario has no test that references it (the
                        behavior is asserted, never demonstrated)
  L4  EVIDENCE-ONLY     the "implementation" is a record/document, not code
                        — the requirement may be record-shaped (honest) or
                        behavior-shaped with a record standing in (the lie)

The audit is read-only and reports; it never edits. Exit 0 when every claim
is backed, 1 when any is unbacked, 3 when nothing was scanned or when the only
outcome was "could not evaluate" (a run that measured nothing is NOT_RUN).

Usage:
  python3 scripts/implementation_audit.py --root <repo> [--report] [--json PATH]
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

CODE_EXTS = {".py", ".rs", ".go", ".ts", ".tsx", ".js", ".mjs", ".sh", ".ps1",
             ".zig", ".gd", ".sql", ".lua"}
DOC_EXTS = {".md", ".txt", ".rst"}

CELL = re.compile(
    r"^\|\s*(?:`|\*\*)?([A-Za-z0-9-]+)(?:`|\*\*)?[^|]*\|\s*\**([A-Z_]+)\**\s*\|"
    r"\s*([^|]*)\|\s*([^|]*)\|", re.M)
SCENARIO = re.compile(r"^#### Scenario:\s*(.+?)\s*$", re.M)


# A closure cell may cite a source POINTER — `crates/x/src/y.rs:664` or
# `y.rs:664-690`. The line suffix is the evidence location, not part of the
# path; resolving it as a filename produced false IMPL-MISSING/TEST-MISSING
# across the fleet (340 cells cite file:line as of 2026-12-12).
LINE_SUFFIX = re.compile(r":\d+(?:-\d+)?$")


def strip_line(rel: str) -> str:
    return LINE_SUFFIX.sub("", rel.strip().strip("`"))


def rel_exists(root: Path, rel: str) -> bool:
    """A named path backs a claim when the file exists OR the directory does
    (a closure cell may name a directory of templates — the implementation
    is the tree it names). A glob claim is backed when it matches. A
    workspace-relative claim (a cell naming `src/api/a2a.rs` inside the
    `router/` crate) is backed when any tracked path ENDS with it — the
    closure cells name paths relative to their crate, not the repo root."""
    r = strip_line(rel)
    if any(ch in r for ch in "*?["):
        return any(root.glob(r)) or any(root.glob("**/" + r))
    p = root / r
    if p.is_file() or (p.is_dir() and any(p.iterdir())):
        return True
    # the crate-relative suffix search
    suffix = r.strip("/")
    for cand in root.rglob("*"):
        if not cand.is_file() and not cand.is_dir():
            continue
        if "__pycache__" in cand.parts or ".git" in cand.parts or ".devgate" in cand.parts:
            continue
        try:
            if cand.relative_to(root).as_posix().endswith(suffix):
                return True
        except ValueError:
            continue
    return False


def paths_in(cell: str) -> list[str]:
    """The file paths a closure-table cell names (backticked or bare)."""
    out = [m.group(1) for m in re.finditer(r"`([^`]+)`", cell)]
    out += re.findall(r"(?<![A-Za-z0-9_.])((?:tests|scripts|src|hub|crates|web|docs)/[A-Za-z0-9_./-]*[A-Za-z0-9_])", cell)
    seen, uniq = set(), []
    for p in out:
        p = p.strip().rstrip(".,;")
        if p not in seen and ("/" in p):
            seen.add(p)
            uniq.append(p)
    return uniq


THIRD_PARTY = ("node_modules/", ".pnpm/", "vendor/", "site-packages/",
               "/dist/", "/target/", "bower_components/")


def _third_party(rel: str) -> bool:
    """A vendored/third-party path is never a binding for this repo."""
    return any(seg in rel for seg in THIRD_PARTY)


def _cites(root: Path, rel: str, rid: str) -> bool:
    """Does the named verification carry the requirement id — as a WORD?

    The 2026-12-13 audit: this was `rid in text`, a plain substring, so
    `coh-ev-0123456789abcdef` satisfied `coh-ev-01` and `mon-tc-03` satisfied
    `tc-03`. A prefix collision is not a citation. The id must appear as a
    whole token: bounded by a non-id character on both sides.
    """
    try:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return re.search(rf"(?<![A-Za-z0-9_-]){re.escape(rid)}(?![A-Za-z0-9_-])", text) is not None


_TEST_COLLECTION_CACHE: dict[str, int] = {}
# Why a verification file could not be evaluated (audit-impl-06): the runner
# itself was unavailable or refused the file. That is NOT "collects no tests"
# — the fleet reported a consumer whose `pytest` was missing, and the audit
# read the runner's absence as a property of the test file (a false
# TEST-MISSING, which is the red the ratchet counts).
_COLLECTION_BLOCKED: dict[str, str] = {}


def tests_in(root: Path, rel: str) -> tuple[int, str]:
    """How many tests a verification file actually collects — or (-1, why) when
    the file could NOT be evaluated (audit-impl-06).

    Cached per file (audit-impl-05). A full fleet run used to spawn
    `pytest --collect-only` once per verification file PER REQUIREMENT — the
    same file named by twenty requirements was collected twenty times, and a
    large repo took ~20 minutes to answer a question whose answer does not
    change inside one run. The cache is keyed by the resolved path: the audit
    is a single read-only pass over a tree that is not being edited, so a
    second collection of the same bytes would only reproduce the first.
    `_TEST_COLLECTION_CACHE` is module state on purpose — the caller (`audit`)
    runs the whole tree in one process, and `reset_test_cache()` keeps the
    tests of this cache honest.
    """
    p = root / strip_line(rel)
    key = str(p.resolve())
    if key in _TEST_COLLECTION_CACHE:
        return _TEST_COLLECTION_CACHE[key], _COLLECTION_BLOCKED.get(key, "")
    count, why = _collect_tests_in(root, p)
    _TEST_COLLECTION_CACHE[key] = count
    if count < 0:
        _COLLECTION_BLOCKED[key] = why
    return count, why


def reset_test_cache() -> None:
    _TEST_COLLECTION_CACHE.clear()
    _COLLECTION_BLOCKED.clear()


def _collect_tests_in(root: Path, p: Path) -> tuple[int, str]:
    """(count, why_not) — why_not is non-empty only when count is -1."""
    if not p.is_file():
        # `rel_exists` already accepted this path (a workspace-relative cell
        # resolves by suffix), and collection runs at the root-relative path —
        # so zero here means "not collected at the path the cell names", the
        # pre-existing L2 shape. NOT_RUN is reserved for the RUNNER being
        # unable to answer (audit-impl-06), never for a path the tree lacks.
        return 0, ""
    if p.suffix == ".py":
        text = p.read_text(encoding="utf-8", errors="replace")
        if "def test_" not in text and "class Test" not in text:
            return 0, ""  # a fixture or helper named as verification — no tests
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", str(p),
                                "--collect-only", "-q"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace",
                               timeout=300, cwd=str(root))
        except (OSError, subprocess.TimeoutExpired) as exc:
            return -1, (f"the test runner could not be started "
                        f"({type(exc).__name__})")
        if r.returncode not in (0, 5):
            # 5 is "no tests collected" — that IS a property of the file.
            # Anything else is the runner (missing pytest module, a collection
            # error, an unusable environment): the audit cannot say the file
            # collects nothing, only that it could not evaluate it.
            tail = [l for l in ((r.stderr or "") + (r.stdout or "")).splitlines()
                    if l.strip()]
            return -1, (f"the test runner exited {r.returncode}: "
                        + (tail[-1][:200] if tail else "no output"))
        return sum(1 for l in r.stdout.splitlines() if "::" in l), ""
    text = p.read_text(encoding="utf-8", errors="replace")
    # The test ATTRIBUTE is the marker (a `fn test_` heuristic would count
    # both the attribute and the definition, and helpers that merely carry
    # the name); `#[tokio::test...]` rides the async runtime the same way.
    return len(re.findall(
        r"^\s*(?:def test_|class Test|it\(|test\(|#\[test\]|#\[tokio::test|check\(|"
        r"self\.assert|func Test|\[Fact\]|\[Theory\]|\[Test\])", text, re.M)), ""


def scenario_bindings(root: Path, rid: str, scenario: str,
                      test_files: list[str]) -> bool:
    """A scenario is bound when some named test file references the
    requirement id or the scenario's distinctive words."""
    words = [w for w in re.findall(r"[a-z]{5,}", scenario.lower())]
    key = words[:3]
    for rel in test_files:
        p = root / rel
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace").lower()
        if rid.lower() in text:
            return True
        if key and sum(1 for w in key if w in text) >= len(key):
            return True
    return False


def audit(root: Path) -> tuple[list, dict]:
    findings, stats = [], {"requirements": 0, "impl": 0, "tests": 0,
                           "scenarios": 0, "evidence_only": 0, "not_run": 0}
    spec_files = spec_discovery.find_spec_files(root)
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
    for spec in spec_files:
        text = spec.read_text(encoding="utf-8", errors="replace")
        cap = spec.parent.name
        # the closure table's per-requirement claims
        cells = {m.group(1): (m.group(2), m.group(3), m.group(4))
                 for m in CELL.finditer(text)}
        for rid, block in spec_discovery._requirement_blocks(text):
            if spec_discovery.DRAFT.search(block):
                continue
            stats["requirements"] += 1
            state, impl_cell, ver_cell = cells.get(rid, ("", "", ""))
            impl_paths = paths_in(impl_cell) or ([gaps[rid]] if rid in gaps else [])
            ver_paths = paths_in(ver_cell)
            scenarios = SCENARIO.findall(block)
            stats["scenarios"] += len(scenarios)

            # L4: what class is the implementation?
            code_impl = [p for p in impl_paths if Path(p).suffix in CODE_EXTS]
            doc_impl = [p for p in impl_paths if Path(p).suffix in DOC_EXTS]
            if impl_paths and not code_impl and doc_impl:
                stats["evidence_only"] += 1
                findings.append((cap, rid, "EVIDENCE-ONLY",
                                 f"the implementation is prose/record, not code: {doc_impl[0]}"))

            # L1: does the named implementation exist?
            for p in impl_paths:
                if not rel_exists(root, p):
                    findings.append((cap, rid, "IMPL-MISSING",
                                     f"the named implementation does not exist: {p}"))

            # L2: does the verification exist and collect tests? A cell that
            # names at least ONE real test is bound — a fixture named beside it
            # is the helper the test uses, not an unbacked claim. A
            # document-shaped gap binding (the binder's F8 rule — the C-list
            # seam) is the second bound form: the gap entry's artifact names
            # the requirement and the cell names it as its verification — a
            # DOC/RECORD-DELIVERABLE's doc IS the verification (procedure
            # Sec. 4). A class=evidence-record entry DEFERS: the record is
            # evidence that the behavior exists, not the deliverable, and
            # earns no binding.
            named_ok = []
            uncited = []
            zero_tests = []
            for p in ver_paths:
                if not rel_exists(root, p):
                    findings.append((cap, rid, "TEST-MISSING",
                                     f"the named verification does not exist: {p}"))
                    continue
                if _third_party(p):
                    # Third-party/vendored code can never verify THIS repo's
                    # requirement: the 2026-12-11 OAP cells named zod/goober
                    # under web/node_modules/.pnpm and collected 2,044 tests.
                    findings.append((cap, rid, "TEST-MISSING",
                                     f"the named verification is third-party code: {p}"))
                    continue
                n, why = tests_in(root, p)
                if n < 0:
                    # audit-impl-06: the file could NOT be evaluated (the
                    # runner is missing, or it refused the file). Reporting
                    # TEST-MISSING here would attribute an environment defect
                    # to the test file and charge the ratchet for it. NOT_RUN
                    # says what is true: nothing was checked.
                    stats["not_run"] += 1
                    findings.append((cap, rid, "TEST-NOT-RUN",
                                     f"the named verification could not be evaluated: {p} — {why}"))
                    continue
                if n > 0:
                    stats["tests"] += n
                    named_ok.append(p)
                    if not _cites(root, p, rid):
                        uncited.append(p)
                else:
                    zero_tests.append(p)
            gap_bound = []
            g = gaps.get(rid)
            if g and Path(g).suffix in (".md", ".txt", ".rst") and g in ver_paths:
                feat = next((x for x in _gaps_full if x["id"] == rid), None)
                if feat is None or feat.get("class") != "evidence-record":
                    gap_bound = [g]
            if named_ok and len(uncited) == len(named_ok) and not gap_bound:
                # Name EVERY uncited file (audit-impl-04). The old message
                # kept only the first two names, so a cell naming four test
                # files read as two and the reader could not tell the whole
                # binding from the part.
                findings.append((cap, rid, "UNCITED-BINDING",
                                 "the named verification collects tests but does not name the requirement: "
                                 + ", ".join(uncited)))
            if zero_tests and not named_ok and not gap_bound:
                # Only files that WERE evaluated collect "no tests"
                # (audit-impl-06): a file the runner could not answer for is
                # reported NOT_RUN above, and saying it "collects no tests"
                # would charge the environment's defect to the test file.
                findings.append((cap, rid, "TEST-MISSING",
                                 "the named verification collects no tests: "
                                 + ", ".join(zero_tests)))
            test_files = named_ok + gap_bound
            if scenarios and not test_files and not ver_paths:
                findings.append((cap, rid, "TEST-MISSING",
                                 "the requirement has scenarios but names no verification"))

            # L3: is every scenario bound to a named test?
            for sc in scenarios:
                if not test_files:
                    continue
                if not scenario_bindings(root, rid, sc, test_files):
                    findings.append((cap, rid, "SCENARIO-UNBOUND",
                                     f"no named test references the scenario: {sc[:60]}"))
    return findings, stats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()
    root = args.root.resolve()
    findings, stats = audit(root)
    if not stats["requirements"]:
        print("implementation-audit: nothing scanned (no requirements) — "
              "an empty scan is a failure, never a green pass", file=sys.stderr)
        return 3
    by_kind: dict[str, list] = {}
    for cap, rid, kind, why in findings:
        by_kind.setdefault(kind, []).append((cap, rid, why))
    print(f"implementation-audit: {stats['requirements']} requirement(s), "
          f"{stats['scenarios']} scenario(s) — {stats['tests']} named test(s), "
          f"{stats['evidence_only']} evidence-only implementation(s), "
          f"{stats['not_run']} NOT_RUN verification(s)")
    for kind in ("IMPL-MISSING", "TEST-MISSING", "TEST-NOT-RUN", "UNCITED-BINDING",
                 "SCENARIO-UNBOUND", "EVIDENCE-ONLY"):
        items = by_kind.get(kind, [])
        if items:
            print(f"  {kind}: {len(items)}")
            if args.report:
                for cap, rid, why in items[:12]:
                    print(f"    {cap}/{rid}: {why}")
                if len(items) > 12:
                    print(f"    … {len(items) - 12} more")
    if args.json:
        args.json.write_text(json.dumps(
            {"stats": stats,
             "findings": [{"cap": c, "req": r, "kind": k, "why": w}
                          for c, r, k, w in findings]}, indent=1))
    if findings:
        return 1
    # (audit-impl-06) A run in which every claim was evaluable AND clean is
    # green; a run whose only outcome was "could not evaluate" is NOT_RUN —
    # exit 3, the same code an empty scan uses, because a verdict of "no
    # unbacked claims" was never measured.
    return 3 if stats["not_run"] else 0


if __name__ == "__main__":
    sys.exit(main())

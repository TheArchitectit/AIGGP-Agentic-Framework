#!/usr/bin/env python3
# // spec: gate-size-01
"""regression_sizes.py — file-size limits + severity formatting.

Helper module for scripts/regression_check.py, split out to keep every file
under DevGate's own 500-line hard limit (this gate must pass its own check).
Language-agnostic: limits apply to whatever source extensions exist in whatever
source directories the project happens to have.

Configure the limits here:

    SRC_SOFT = 300    # soft limit (lines) — warning
    SRC_HARD = 500    # hard limit (lines) — blocks commit
    TEST_HARD = 600   # test files hard limit

Hard-limit breaches are classified by whether the diff under review TOUCHES the
file: touched files are blocking errors (new and modified code must obey the
limit), while pre-existing oversize files the diff never touched stay warnings,
so legacy debt cannot block an unrelated release.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Shared SKIP_DIRS — load, never redeclare (fw-scope-01). The old
# FILE_SIZE_SKIP_PARTS tuple was a second list that drifted (it alone knew
# about worktrees; scope.json alone knew about .crew/.git).
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate_common import load_size_overrides, load_skip_dirs  # noqa: E402

SKIP_DIRS = load_skip_dirs()
FILE_SIZE_SKIP_SUFFIXES = (".d.ts", ".min.js", ".min.mjs", ".map")

# File-size limits — configurable. These apply to ALL source file types.
SRC_SOFT = 300
SRC_HARD = 500
TEST_HARD = 600

# Source file extensions to check (language-agnostic)
#
# The gate-vacuous-01 shape, twice: `.sh` (FAIL-8f9249ca) and `.html` were each
# absent while the gate reported "0 over hard limit". `.mjs`, `.cjs` and `.css`
# were the same gap one generation later: at 2026-11-10 that was 18 tracked
# files here, including every `.mjs` gate entry point and seven of their tests,
# so the framework's own scanners had never been sized.
#
# `.mjs` and `.test.mjs`/`.spec.mjs` MUST land together. Adding `.mjs` alone
# would judge `tests/test_*.mjs` at SRC_HARD while its `.py` sibling gets
# TEST_HARD -- the FAIL-8f9249ca inconsistency, re-introduced.
SOURCE_EXTENSIONS = (".ts", ".tsx", ".py", ".rs", ".go", ".gd", ".java", ".kt",
                     ".rb", ".php", ".js", ".jsx", ".swift", ".c", ".cpp", ".h", ".cs",
                     ".sh", ".zig", ".html", ".mjs", ".cjs", ".css")

# Test-file extensions for the PREFIX convention ("test_*.py" / "test_*.sh").
# A tuple because the convention is about naming, not about Python.
TEST_PREFIX_EXTENSIONS = (".py", ".sh", ".zig", ".mjs")


def format_severity(severity: str) -> str:
    """Colourize a severity label when stdout is a TTY."""
    colors = {"critical": "\033[91m", "high": "\033[93m", "medium": "\033[94m",
              "low": "\033[90m", "error": "\033[91m", "warning": "\033[93m"}
    reset = "\033[0m"
    if sys.stdout.isatty():
        return f"{colors.get(severity.lower(), '')}{severity.upper()}{reset}"
    return severity.upper()


def _classify_file(rel_path: str,
                   overrides: dict[str, dict] | None = None) -> tuple[int | None, int | None]:
    """Return (soft, hard) line limits for a repo-relative path."""
    if overrides:
        key = rel_path.replace(os.sep, "/")
        spec = overrides.get(key)
        if spec is not None:
            return (spec.get("soft"), spec["hard"])
    parts = rel_path.split(os.sep)
    for skip in SKIP_DIRS:
        if skip in parts:
            return (None, None)
    for suf in FILE_SIZE_SKIP_SUFFIXES:
        if rel_path.endswith(suf):
            return (None, None)
    is_test = rel_path.endswith(("_test.py", "_test.go", "_test.rs",
                                 # Zig: the `_test` infix is the same shape as
                                 # _test.go / _test.py, so it sits in the same
                                 # tuple. Without it a Zig test file is judged at
                                 # SRC_HARD -- the FAIL-8f9249ca inconsistency,
                                 # one language later.
                                 "_test.zig"))
    # The requirement's naming list is PATTERN-shaped: `test_*.py`, `*_test.py`,
    # `_test.go`, `*.test.*`, `*.spec.*`, `*_test.rs`. The middle two are
    # generic; enumerating a fixed extension tuple instead judged
    # `thing.test.go`, `thing.spec.go` and `thing_test.rs` at SRC_HARD while
    # `thing.test.ts` got TEST_HARD (DG02-U-104). The infix segments
    # `test`/`spec` express `*.test.*` / `*.spec.*` for every scanned
    # extension at once (the old explicit .test.ts/.spec.mjs/... list is that
    # same rule, one extension at a time).
    infix = os.path.basename(rel_path).split(".")[1:-1]
    if any(seg in ("test", "spec") for seg in infix):
        is_test = True
    # The test naming convention is a PREFIX ("test_*.py", "test_*.sh") —
    # endswith() can never express it, and a glob passed to endswith() is a
    # dead literal that silently classified every pytest file as source
    # (FAIL-f6228dda). Shell tests follow the same convention (FAIL-8f9249ca):
    # adding `.sh` to the scope without this would judge tests/test_x.sh at
    # SRC_HARD while tests/test_x.py at the same size got TEST_HARD.
    base = os.path.basename(rel_path)
    if base.startswith("test_") and base.endswith(TEST_PREFIX_EXTENSIONS):
        is_test = True
    if is_test:
        return (None, TEST_HARD)
    return (SRC_SOFT, SRC_HARD)


def check_file_sizes(repo_root: Path, source_dirs: list[str],
                     touched: set[str] | None = None,
                     overrides: dict[str, dict] | None = None) -> list[dict]:
    """Size every source file; classify hard-limit breaches by touched-ness.

    A file OVER the hard limit that this diff actually touches is an ERROR
    (kind='hard'). A pre-existing oversize file the diff never touched stays a
    WARNING (kind='hard-untouched'). Passing touched=None preserves the original
    behaviour of treating every breach as blocking.

    ``overrides`` (from ``load_size_overrides``) raises the limit for named
    files; a breach under an override reports ``kind='overridden'`` as a
    warning carrying the reason, so the exception stays visible.
    """
    if overrides is None:
        overrides = load_size_overrides()
    violations: list[dict] = []
    warnings: list[dict] = []

    def _size_file(abs_path: Path, rel_path: str) -> None:
        soft, hard = _classify_file(rel_path, overrides)
        if hard is None:
            return
        try:
            with open(abs_path, encoding="utf-8", errors="replace") as f:
                # Generated files ("// Code generated ... DO NOT EDIT.") are
                # build artifacts, not hand-maintained code — exempt from
                # line limits (they otherwise keep --all permanently red).
                if "code generated" in f.read(1024).lower():
                    return
                f.seek(0)
                line_count = sum(1 for _ in f)
        except OSError:
            return
        default_soft, default_hard = _classify_file(rel_path, {})
        override = (overrides or {}).get(rel_path.replace(os.sep, "/"))
        if line_count > hard:
            edited = (touched is None
                      or rel_path in touched
                      or rel_path.replace("/", os.sep) in touched)
            if edited:
                violations.append({"file": rel_path, "lines": line_count, "soft": soft,
                                   "hard": hard, "severity": "error", "kind": "hard"})
            else:
                warnings.append({"file": rel_path, "lines": line_count, "soft": soft,
                                 "hard": hard, "severity": "warning",
                                 "kind": "hard-untouched"})
        elif override and default_hard is not None and line_count > default_hard:
            # Under the raised limit but over the default — keep the exception
            # visible (reason travels with the finding).
            warnings.append({"file": rel_path, "lines": line_count, "soft": soft,
                             "hard": hard, "severity": "warning",
                             "kind": "overridden", "reason": override.get("reason", "")})
        elif soft is not None and line_count > soft:
            warnings.append({"file": rel_path, "lines": line_count, "soft": soft,
                             "hard": hard, "severity": "warning", "kind": "soft"})

    for top in source_dirs:
        base = repo_root / top
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            # Prune in place so os.walk does not descend at all.
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                if not name.endswith(SOURCE_EXTENSIONS):
                    continue
                abs_path = Path(dirpath) / name
                try:
                    rel_path = abs_path.relative_to(repo_root).as_posix()
                except ValueError:
                    continue
                _size_file(abs_path, rel_path)

    # Root-level FILES are a walk root of their own (FAIL-3619d624): the
    # candidate list names directories, so a single-file artifact at
    # <root>/index.html was invisible while the gate reported "0 over hard
    # limit" — the vacuous-green class. Directories outside the walk are
    # scope-gap errors below; only top-level files need this pass, and only
    # when the walk is not already the root (no double counting).
    if "." not in {d.replace(os.sep, "/") for d in source_dirs}:
        try:
            root_entries = sorted(repo_root.iterdir())
        except OSError:
            root_entries = []
        for abs_path in root_entries:
            if not abs_path.is_file():
                continue
            name = abs_path.name
            if name.startswith(".") or not name.endswith(SOURCE_EXTENSIONS):
                continue
            _size_file(abs_path, name)

    warnings.extend(check_scope_coverage(repo_root, source_dirs))
    violations.sort(key=lambda d: d["lines"], reverse=True)
    warnings.sort(key=lambda d: d.get("lines", 0), reverse=True)
    return violations + warnings


def check_scope_coverage(repo_root: Path, source_dirs: list[str]) -> list[dict]:
    """Flag top-level dirs that hold source files but sit outside the walk.

    This is the class fix for the directory-scope gap: a new source root
    (``web/``, ``infra/``, …) must not hide from the size gate just because
    nobody remembered to add it to the candidate list. Returns one
    ``kind='scope-gap'`` ERROR per uncovered directory — a gap means the walk
    never entered part of the tree, so "0 over hard limit" from a scoped-out
    tree is a lie (WARNING until 2026-11-15; that blind spot already reddened
    main once). Submodule checkouts (a directory containing ``.git``) are
    first-party-exempt by definition.
    """
    covered = {d.replace(os.sep, "/") for d in source_dirs}
    if "." in covered:
        return []
    skip = set(SKIP_DIRS)
    gaps: list[dict] = []
    try:
        entries = sorted(repo_root.iterdir())
    except OSError:
        return []
    for p in entries:
        if not p.is_dir() or p.name.startswith(".") or p.name in skip:
            continue
        if p.name in covered:
            continue
        if (p / ".git").exists():
            continue  # submodule or nested repo — never first-party scope
        count = 0
        for dirpath, dirnames, filenames in os.walk(p):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for name in filenames:
                if name.endswith(SOURCE_EXTENSIONS):
                    count += 1
        if count:
            gaps.append({"file": f"{p.name}/", "lines": count, "soft": None,
                         "hard": None, "severity": "error", "kind": "scope-gap"})
    return gaps


def print_file_size_report(size_issues: list[dict], scope_empty: bool = False) -> None:
    """Report file sizes. `scope_empty` marks a run whose diff scope evaluated
    zero files: the listing below is then size INVENTORY only — no file can be
    classified touched/untouched against a diff that does not exist, and the
    summary must not claim a "(blocks commit)" verdict (gate-vacuous-01)."""
    if not size_issues:
        print("✓ All source files within soft/hard line limits")
        return
    hard_count = sum(1 for i in size_issues if i["kind"] == "hard")
    untouched_count = sum(1 for i in size_issues if i["kind"] == "hard-untouched")
    soft_count = sum(1 for i in size_issues if i["kind"] == "soft")
    over_count = sum(1 for i in size_issues if i["kind"] == "overridden")
    gap_count = sum(1 for i in size_issues if i["kind"] == "scope-gap")
    print("\n" + "=" * 70)
    print("FILE-SIZE CHECK")
    print("=" * 70)
    if scope_empty:
        print("NOTE: scope evaluated zero files — size INVENTORY only. No diff")
        print("was evaluated, so nothing below is classified touched/untouched")
        print("and this is NOT a verdict on any change.")
    for issue in size_issues:
        severity = format_severity(issue["severity"])
        if issue["kind"] == "hard":
            tag = "OVER HARD LIMIT"
            limit = issue["hard"]
        elif issue["kind"] == "hard-untouched":
            tag = ("over hard limit (not classified — scope empty)" if scope_empty
                   else "over hard limit (pre-existing; not touched by this diff)")
            limit = issue["hard"]
        elif issue["kind"] == "overridden":
            tag = f"over default limit (override: {issue.get('reason', '')})"
            limit = issue["hard"]
        elif issue["kind"] == "scope-gap":
            print(f"  {severity}  {issue['file']}  ({issue['lines']} source files)  "
                  f"NOT IN SIZE-GATE SCOPE — add to source_dirs or extra_source_dirs")
            continue
        else:
            tag = "over soft limit"
            limit = issue["soft"]
        print(f"  {severity}  {issue['file']}  ({issue['lines']} lines, "
              f"limit {limit})  {tag}")
    print("-" * 70)
    if scope_empty:
        print(f"  scope empty: no files classified against a diff "
              f"(inventory: {untouched_count} oversize, {soft_count} soft, "
              f"{over_count} overrides, {gap_count} gaps)")
    else:
        print(f"  {hard_count} over hard limit (blocks commit), "
              f"{untouched_count} pre-existing oversize (warning), "
              f"{soft_count} over soft limit (warning), "
              f"{over_count} reasoned overrides (warning), "
              f"{gap_count} scope gaps (ERROR; blocks commit)")
    print("=" * 70)

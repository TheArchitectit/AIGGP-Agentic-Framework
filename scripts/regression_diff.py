#!/usr/bin/env python3
# // spec: gate-allwindow-01, base-open-01
"""regression_diff.py — hunk-accurate diff parsing + failure-registry matching.

Helper module for scripts/regression_check.py, split out to keep both files
under DevGate's own 500-line hard limit. Language-agnostic: nothing here assumes
a language, package manager, or directory layout.

What lives here:

  * parse_diff / get_added_lines — extract ADDED lines from a unified diff as
    (path, new_line_number, text). Hunk-accurate, so findings report the REAL
    line number rather than an offset into a concatenated blob.
  * compile_registry_patterns / check_added_against_registry — compile each
    failure-registry entry's `regression_pattern` and match it against added
    lines, honouring the entry's optional `file_glob` scoping. DevGate has
    always STORED regression_pattern; this is what reads it. An entry with no
    `file_glob` does not scan prose (PROSE_GLOBS) — a document quoting a pattern
    is describing the failure, not re-adding it.
  * load_failure_registry / load_active_failures — registry loading split by
    status: patterns are enforced for active AND resolved entries (a resolved
    bug is exactly the one that must not come back), while the affected-files
    advisory stays active-only.

The per-line prevention-pattern contract (test-file scope, comment-line scope,
check_diff_against_patterns) lives in scripts/regression_patterns.py — split
out again to keep both modules under the 500-line hard limit. It is
re-exported below so callers keep importing one module.

Only ADDED lines are ever scanned, so pre-existing legitimate code is never
flagged — only new introductions.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Shared primitives — one implementation (scripts/gate_common.py). The old
# local line_has_allow / glob_matches / _expand_globstars lived here and in
# game_regression.py with two tolerances for the annotation colon; the shared
# form requires reason text (FAIL-9231181d).
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate_common import glob_matches, line_has_allow, read_jsonl_registry  # noqa: E402
import legacy_status  # noqa: E402

# Files that DEFINE the regression patterns. Scanning their own added lines
# would self-match every pattern they declare, so they are skipped.
SELF_REFERENTIAL = (
    ".guardrails/failure-registry.jsonl",
    ".guardrails/prevention-rules/pattern-rules.json",
)

# Prose is not a re-introduction of a bug. A registry entry whose pattern a
# document QUOTES — to describe the failure, or to record the fix — is the
# opposite of a regression. An entry that scopes itself with `file_glob` gets
# exactly that scope, including docs if it names them; an entry with no scope
# would otherwise fire on every audit and postmortem that mentions the bug,
# which makes the failure impossible to write down honestly.
#
# Observed in the wild: a spec quoting its own registry entry verbatim failed
# the gate on that quote, and the first write-up of the resulting false
# positive then failed the gate on ITSELF for the same reason.
#
# DELIBERATELY NOT INCLUDED: *.txt. `glob_matches` tests the basename, so a
# `*.txt` entry here would silently exempt requirements.txt, constraints.txt
# and similar dependency/config manifests — files that are not prose and are
# exactly where a banned pin or a re-added secret should still be caught. A
# project that wants .txt matched can name it explicitly in a file_glob.
PROSE_GLOBS = ("*.md", "*.markdown", "*.mdx", "*.rst")

# Opting an entry back into prose means naming the extension in `file_glob`.
# To scope an entry to "everything, including docs", use ("*",) — a bare "*"
# matches both the basename and the repo-relative path (see glob_matches).

# Registry statuses whose regression_pattern is compiled and enforced.
SCANNED_STATUSES = ("active", "resolved")


def parse_diff(diff: str) -> list[tuple[str, int, str]]:
    """Extract ADDED lines from a unified diff as (path, new_line_number, text).

    Hunk-accurate: '+++' headers set the current file and '@@' headers reset the
    new-file line counter, so a violation is reported at its REAL line number
    instead of an offset into a concatenated blob. Context lines advance the
    counter; removed lines do not (they don't exist in the new file).
    """
    added: list[tuple[str, int, str]] = []
    path = ""
    lineno = 0
    for raw in diff.split("\n"):
        if raw.startswith("+++ "):
            target = raw[4:].strip()
            path = "" if target == "/dev/null" else re.sub(r"^b/", "", target)
            continue
        if raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            lineno = int(m.group(1)) if m else 0
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            if path:
                added.append((path, lineno, raw[1:]))
            lineno += 1
        elif raw.startswith("-") and not raw.startswith("---"):
            continue
        elif raw.startswith(" "):
            lineno += 1
    return added


# The well-known empty tree. Used as the --all base when a repo has no tags
# and fewer than HEAD~20 commits: diffing it against HEAD scans the whole
# reachable tree as added lines, which is the honest drift sweep for a small
# repo. A crash ("HEAD~20 does not exist") used to make the gate unrunnable
# there — the exact repos with the least history to audit.
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def resolve_all_base(run_git) -> str:
    """Base ref for --all: the most recent tag, else HEAD~20, else the root.

    An EMPTY range is legitimate (the tag IS HEAD) and must NOT trigger a
    fallback: rescanning released history would flag long-standing code as newly
    added. Only when NO tag exists do we fall back to HEAD~20 — and when the
    repo has 20 or fewer commits, HEAD~20 does not exist, so we fall back to
    the empty tree (scan everything reachable) instead of crashing.
    """
    rc, stdout, _ = run_git(["describe", "--tags", "--abbrev=0"])
    base = stdout.strip() if rc == 0 and stdout.strip() else ""
    if base:
        return base
    rc, stdout, _ = run_git(["rev-list", "--count", "HEAD"])
    try:
        count = int(stdout.strip()) if rc == 0 else 0
    except ValueError:
        count = 0
    return "HEAD~20" if count > 20 else EMPTY_TREE


def _collect_git_scope(run_git, *, staged: bool, unstaged: bool,
                      all_scope: bool, base: str | None,
                      git_range: str | None) -> list[str]:
    """Shared endpoint validation for get_added_lines and get_changed_files.

    Runs each requested scope's `git diff` and returns the raw stdout blobs to
    parse. Every scope fails loud on a git exit that is not 0/1
    (gate-vacuous-01): an unresolvable ref/range — or a staged scope that
    cannot be read (lock contention, corrupt index, rc 128) — must never read
    as 'scanned, found nothing'. rc 0 (no diff / plain `git diff`) and 1
    (diff exists under --exit-code-style wrappers) are data; the old
    `if rc == 0: append` silently dropped both an error AND a diff seen by a
    rc-1 git, emptying the scope exactly like the mode-only parse bug this
    module also carries a regression class for.
    """
    outputs: list[str] = []

    def _scope(cmd: list[str], what: str) -> str:
        rc, stdout, stderr = run_git(cmd)
        if rc not in (0, 1):
            raise RuntimeError(
                f"git {' '.join(cmd)} failed (rc {rc}): "
                f"{(stderr or stdout).strip()[:200]} — the {what} scope "
                "cannot be read and must not read as an empty one "
                "(gate-vacuous-01)"
            )
        return stdout

    if staged:
        outputs.append(_scope(["diff", "--cached"], "staged"))
    if unstaged:
        outputs.append(_scope(["diff"], "unstaged"))
    if all_scope:
        all_base = resolve_all_base(run_git)
        # The empty tree is not a commit, so merge-base (...) syntax cannot
        # resolve it; two-dot diff is exact there. Either way an undiffable
        # base (e.g. a tag missing from a shallow checkout) must fail loud —
        # silently skipping used to report success while scanning zero lines.
        rng = f"{all_base}...HEAD" if all_base != EMPTY_TREE else f"{all_base} HEAD"
        rc, stdout, stderr = run_git(["diff"] + rng.split())
        if rc != 0:
            raise RuntimeError(
                f"--all regression scan could not diff {rng}: "
                f"{(stderr or stdout).strip()} (is the checkout shallow? "
                f"fetch full history + tags before running the gate)"
            )
        outputs.append(stdout)
    if base:
        rng = f"{base}...HEAD"
        rc, stdout, stderr = run_git(["diff", rng])
        if rc != 0:
            raise RuntimeError(
                f"--base regression scan could not diff {rng}: "
                f"{(stderr or stdout).strip()} (does the ref exist in this "
                f"checkout? fetch it before running the gate)"
            )
        outputs.append(stdout)
    if git_range:
        # Explicit CI range (task 2.3 / audit 7bis.1): passed to git verbatim
        # — A..B, A...B, or a bare commit — and resolved by `git diff` itself,
        # so no separate resolve probe is needed: rc 0 (no diff) and 1 (diff
        # exists) both mean it resolved; anything else is fatal.
        rc, stdout, stderr = run_git(["diff", git_range])
        if rc != 0:
            raise RuntimeError(
                f"--range regression scan could not diff {git_range}: "
                f"{(stderr or stdout).strip()} (do the endpoints exist in this "
                f"checkout? fetch them before running the gate)"
            )
        outputs.append(stdout)
    return outputs


def get_added_lines(run_git, staged: bool = True, unstaged: bool = False,
                    all_scope: bool = False,
                    base: str | None = None,
                    git_range: str | None = None) -> list[tuple[str, int, str]]:
    """Collect ADDED diff lines with accurate line numbers for the given scope.

    `run_git` is injected (regression_check.run_git_command) so this module
    stays free of subprocess/cwd assumptions and is trivially testable.
    `git_range` is an explicit revision range scanned verbatim (CI events);
    see _collect_git_scope for the fail-loud contract on every scope.
    """
    return [line for blob in _collect_git_scope(
        run_git, staged=staged, unstaged=unstaged, all_scope=all_scope,
        base=base, git_range=git_range) for line in parse_diff(blob)]


def get_changed_files(run_git, staged: bool = True, unstaged: bool = False,
                      git_range: str | None = None,
                      base: str | None = None,
                      all_scope: bool = False) -> list[str]:
    """Names of files the requested scope's diff touches.

    Same fail-loud contract as get_added_lines (shared _collect_git_scope), so
    an unresolvable --range surfaces as an error, not as 'no changed files'.
    `base` matters here for the same reason it exists at all: on a clean pushed
    checkout the staged scope is empty, and without the base range in this
    file set the known-bug and pattern checks would evaluate nothing while the
    run still printed a clean pass.

    A path is in scope when the diff NAMES it — including hunks that carry no
    `+++` target at all: git omits the ---/+++ pair entirely for a pure mode
    change (old mode/new mode only), and a pure deletion's only `+++` target
    is /dev/null. Parsing just the `+++` headers dropped both, so a
    metadata-only push read as an EMPTY scope and --fail-if-empty failed a
    real change (measured 2026-10-27: AIGGP run 40562221604, the exec-bit fix
    88c3223 → "NOTHING SCANNED — the selected scope contains 0 changed files"
    → exit 2). The `diff --git a/<old> b/<new>` header names the path on both
    sides in every form, so its b/ side is taken too (post-image name — the
    same rename semantics as the `+++` parse; the set dedupes). A header pair
    quoting a path with spaces stays ambiguous in git's own format and is
    only resolved when its `+++` line names the file, matching the previous
    parse.
    """
    names: set[str] = set()
    for blob in _collect_git_scope(run_git, staged=staged, unstaged=unstaged,
                                   all_scope=all_scope, base=base,
                                   git_range=git_range):
        for raw in blob.split("\n"):
            if raw.startswith("+++ "):
                target = raw[4:].strip()
                if target != "/dev/null":
                    names.add(re.sub(r"^b/", "", target))
            elif raw.startswith("diff --git ") and " b/" in raw:
                target = raw.split(" b/", 1)[1].strip()
                if target and not target.startswith('"') and target != "/dev/null":
                    names.add(re.sub(r"^b/", "", target))
    return sorted(names)


def _diff_or_raise(run_git, cmd: list[str]) -> str:
    """Run one git diff; rc 0 (no diff) and 1 (diff) are data, else raise.

    The silent variant of this used to return "" on any other rc — lock
    contention, corrupt index — so the pattern check scanned nothing while the
    run reported success (gate-vacuous-01). A scope that cannot be read must
    not read as an empty one.
    """
    rc, stdout, stderr = run_git(cmd)
    if rc not in (0, 1):
        raise RuntimeError(
            f"git {' '.join(cmd)} failed (rc {rc}): "
            f"{(stderr or stdout).strip()[:200]} — a diff scope that cannot "
            "be read must not read as an empty one (gate-vacuous-01)"
        )
    return stdout


def get_diff_content(run_git, file_path: str, staged: bool = True,
                     unstaged: bool = False,
                     git_range: str | None = None,
                     base: str | None = None,
                     all_scope: bool = False) -> str:
    """One file's diff text for the selected scope ('' if it has none).

    Scopes are additive, matching _collect_git_scope: with --base a file can
    differ in the base range, the index, and the worktree, and the pattern
    check must see every hunk. Under --all the same "every change since the
    last tag" range the added-lines collector scans is collected too — the
    per-file channels (prevention patterns, known-bug paths) used to see only
    the index and worktree hunks, so a COMMITTED release diff (the diff
    deploy.sh's `--all --pre-commit` gate exists to evaluate) was scanned by
    nothing while the run printed a clean pass (rel-target-01: every gate
    SHALL evaluate the consumer's diff). Index and worktree hunks are
    collected as well — the old binary choice (--cached OR worktree) let a
    file's unstaged violations pass the per-file scan that its staged ones
    failed, in the same run.
    """
    blobs: list[str] = []
    if git_range:
        blobs.append(_diff_or_raise(run_git, ["diff", git_range, "--", file_path]))
    else:
        if all_scope:
            all_base = resolve_all_base(run_git)
            rng = (f"{all_base}...HEAD" if all_base != EMPTY_TREE
                   else f"{all_base} HEAD")
            blobs.append(_diff_or_raise(run_git, ["diff"] + rng.split() +
                                        ["--", file_path]))
        if staged:
            blobs.append(_diff_or_raise(run_git, ["diff", "--cached", "--", file_path]))
        if unstaged or not staged:
            blobs.append(_diff_or_raise(run_git, ["diff", "--", file_path]))
    if base:
        blobs.append(_diff_or_raise(run_git, ["diff", f"{base}...HEAD", "--", file_path]))
    return "".join(blobs)


def compile_registry_patterns(entries: list[dict]) -> tuple[list[dict], list[str]]:
    """Compile each entry's `regression_pattern` into a matcher.

    An invalid regex is reported as a warning, never fatal — one malformed
    pattern must not take the whole gate down.
    """
    compiled: list[dict] = []
    warnings: list[str] = []
    for entry in entries:
        pattern = (entry.get("regression_pattern") or "").strip()
        if not pattern:
            continue
        try:
            rx = re.compile(pattern)
        except re.error as exc:
            warnings.append(
                f"invalid regression_pattern in {entry.get('failure_id', '?')} "
                f"({exc}): {pattern}"
            )
            continue
        if ("\n" in pattern or "\r" in pattern
                or r"\n" in pattern or r"\r" in pattern):
            # The scanner matches ADDED lines one at a time: a pattern that
            # spans lines can never fire. Say so every run rather than let a
            # dead guard read as live protection (the behavioral control is
            # the real guard for those shapes).
            warnings.append(
                f"inert regression_pattern in {entry.get('failure_id', '?')} "
                f"(multi-line pattern; the line-based scanner can never "
                f"match it) — the behavioral test is the guard"
            )
        compiled.append({"entry": entry, "rx": rx,
                         "file_glob": entry.get("file_glob") or [],
                         "exclude_glob": entry.get("exclude_glob") or []})
    return compiled, warnings


def check_added_against_registry(added: list[tuple[str, int, str]],
                                 compiled: list[dict],
                                 skipped_prose: dict[str, int] | None = None) -> list[dict]:
    """Match compiled registry patterns against ADDED lines.

    A hit means a previously fixed bug's signature is being re-added. Entries
    scoped with a `file_glob` only fire for matching files, so a doc or helper
    script may quote a pattern without tripping the gate. An entry with NO
    scope skips prose entirely (see PROSE_GLOBS) for the same reason — naming
    `*.md` in a `file_glob` opts a pattern back into documentation. A line
    carrying a `guardrails-allow <failure_id|prevention_rule>:` annotation is
    skipped — the same escape hatch game_regression.py honours, so a comment
    asserting the anti-pattern is ABSENT doesn't read as a re-add.

    `skipped_prose` is an optional accumulator: when supplied, it records the
    number of added lines the prose exclusion suppressed, keyed by path. Counted
    once per line, and only when at least one unscoped entry actually exists —
    otherwise no coverage was lost and there is nothing to report. A gate that
    silently narrows its own coverage is the thing this framework exists to
    catch, so callers should report this rather than dropping it.
    """
    violations: list[dict] = []
    # Only unscoped entries can be suppressed by the prose exclusion, so their
    # absence means a prose line skipped nothing and must not be counted.
    unscoped_exists = any(not item["file_glob"] for item in compiled)
    for path, lineno, text in added:
        if path in SELF_REFERENTIAL:
            continue
        prose_here = unscoped_exists and glob_matches(path, PROSE_GLOBS)
        if prose_here and skipped_prose is not None:
            skipped_prose[path] = skipped_prose.get(path, 0) + 1
        for item in compiled:
            if item["file_glob"]:
                if not glob_matches(path, item["file_glob"]):
                    continue
            elif prose_here:
                continue
            if item["exclude_glob"] and glob_matches(path, item["exclude_glob"]):
                continue
            entry = item["entry"]
            if line_has_allow(text, entry.get("failure_id", ""),
                              entry.get("prevention_rule", "")):
                continue
            if not item["rx"].search(text):
                continue
            violations.append({
                "file": path,
                "line": lineno,
                "failure_id": entry.get("failure_id", "?"),
                "severity": entry.get("severity", "high"),
                "error_message": entry.get("error_message", ""),
                "prevention_rule": entry.get("prevention_rule", ""),
                "pattern": entry.get("regression_pattern", ""),
                "added": text.strip()[:120],
            })
    return violations


# The per-line prevention-pattern contract moved to
# scripts/regression_patterns.py (500-line cap split); re-exported here so
# callers (regression_check.py, tests) keep importing one helper module.
from regression_patterns import check_diff_against_patterns  # noqa: E402,F401


def effective_status(entry: dict) -> str:
    """The status this scan acts on: a sealed historical `open` row is READ AS
    `active` (base-open-01), so the compatibility cannot leave its pattern
    dead. Every filter below goes through this one function."""
    return entry.get("_effective_status") or entry.get("status", "")


def load_failure_registry(registry_path: Path,
                          project_root: Path | None = None) -> list[dict]:
    """Load registry entries whose status is scanned (active or resolved).

    A RESOLVED entry is exactly the one whose pattern must not come back, so
    both statuses are loaded. Parse goes through gate_common so a corrupted
    line behaves the same here as in the hygiene gate.

    With ``project_root``, the project overlay's legacy-status seal is applied
    first, so a sealed historical `open` row is loaded as `active`. Without it
    the registry is read strictly (no exemption), which is the explicit
    single-file mode.
    """
    entries, _errors = read_jsonl_registry(registry_path)
    for entry in entries:
        entry.pop("_effective_status", None)
    from gate_overlay import is_project_overlay
    if project_root is not None and is_project_overlay(project_root, registry_path):
        overlay_ids = legacy_status.overlay_row_ids(project_root)
        legacy_status.apply_seal(
            entries, overlay_ids,
            legacy_status.evaluate(project_root, overlay_ids=overlay_ids))
    return [e for e in entries if effective_status(e) in SCANNED_STATUSES]


def load_active_failures(entries: list[dict]) -> list[dict]:
    """The subset used for the affected-files cross-reference (active only).

    Preserves DevGate's original behaviour: only ACTIVE failures produce the
    "this file has known bug history" advisory, so resolved bugs don't spam the
    report for every file they ever touched. A sealed legacy `open` row is
    active here too (base-open-01): a known, unfixed bug in a file must still
    be named when that file changes.
    """
    return [e for e in entries if effective_status(e) == "active"]

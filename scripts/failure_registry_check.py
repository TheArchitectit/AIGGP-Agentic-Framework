#!/usr/bin/env python3
# // spec: base-own-01, base-open-01, base-open-03, rel-fixcommit-01, rel-fixcommit-02
"""
failure_registry_check.py — hygiene gate for .guardrails/failure-registry.jsonl.

Verifies the registry is well-formed and self-consistent without requiring any
particular language or tooling (only git for fix_commit validation). Language-
agnostic: DevGate's own registry is the canonical reference.

Exit codes:
    0  — clean
    1  — findings (parse errors, missing fields, duplicates, invalid status,
          non-existent paths, broken fix_commits)

`base-own-01` splits the two path/commit verdicts by SOURCE, not by severity:
a BUNDLED (baseline) entry must reference only this repository's paths and
bugs, so a stale path or a fix_commit absent from this repo's history there is
an ERROR ("a hygiene gate SHALL fail when a bundled entry references a path
absent from this tree"). A project OVERLAY entry keeps the older lenient rule
for PATHS — its stale paths warn, because an overlay legitimately goes stale
as the project renames files and the overlay is the thing the project
refreshes. Fix_commit VERIFICATION is different and applies to every source
(rel-fixcommit-01): every hex 7-40 character fix_commit is resolved against
the repository that OWNS the entry, and an owner with no git history fails
closed — unverifiable is not verified.

Environment:
    FAILURE_REGISTRY_PATH   check this ONE file only (no bundled+overlay merge)

With no override, the DevGate bundled registry and the project's
.guardrails/failure-registry.jsonl overlay are checked as MERGED (an overlay
entry replacing a same-id baseline entry is the contract, not a duplicate),
and each entry's fix_commit / affected_files are validated against the repo
that owns it. See gate_overlay.py.

Supports both shapes of `affected_files` seen in DevGate's own registry:
    * a JSON list  e.g. ["a.go", "b.go"]
    * a comma-joined string  e.g. "a.go,b.go,go/internal/c.go"
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

# Project root by LAYOUT CONTRACT (root-anchor-01/-03) — identical reasoning to
# regression_check.py and scene_inventory.py. The old _find_project_root() walked
# up from Path.cwd() for the first .git it found, so this gate's overlay
# resolution was both cwd-dependent and free to escape to a parent directory
# above the checkout. This file is not an optional helper: ci.yml runs it on every
# push, which is what makes the shared-contract conformance load-bearing here.
sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from project_root import project_root_for  # noqa: E402  # guardrails-allow PREVENT-024: shared root-contract module defined in scripts/lib/project_root.py, not an external package
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate_common import read_jsonl_registry  # noqa: E402

PROJECT_ROOT = project_root_for(Path(__file__).resolve().parent.parent)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import legacy_status  # noqa: E402  # guardrails-allow PREVENT-024: sibling module in this scripts/ dir, not an external package

# Sentinel SHA values that are allowed without git verification.
DUMMY_COMMITS = frozenset({"pending", "a1b2c3d", "0000000"})

REQUIRED_FIELDS = frozenset({
    "failure_id", "timestamp", "category", "severity",
    "error_message", "root_cause", "affected_files",
    "fix_commit", "regression_pattern", "prevention_rule", "status",
})

VALID_STATUSES = frozenset({"active", "resolved", "deprecated"})

# How many finding lines main() prints before summarizing. A consumer whose
# checkout simply lacks the history (a re-inited .devgate, a shallow clone) can
# legitimately produce one NOT_RUN line per row; the SCOPE line above carries
# the count, so a capped detail list hides nothing.
NOT_RUN_PRINT_CAP = 25


def _git_cat_file_t(repo_root: Path, sha: str) -> bool:
    """Return True when `git cat-file -t <sha>` exits 0 in repo_root."""
    try:
        result = subprocess.run(
            ["git", "cat-file", "-t", sha],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=str(repo_root), timeout=10,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _sha_state(repo_root: Path, sha: str) -> str:
    """How a fix_commit resolves against the repo that OWNS the row (rel-fixcommit-02).

    Object PRESENCE is not verification. The two bundled rows the fleet
    reported (`FAIL-85c13236`, `FAIL-e2521720`) cited commits that a rebase had
    orphaned: the objects still existed in a developer clone, so
    `git cat-file -t` said "yes", and no ref carried them — a fresh clone got
    "could not get object info" and every consumer's gate failed on another
    repository's data. The states are distinguished because they demand
    different actions:

      "verified"         reachable from a ref here — the claim is checkable
      "unreachable"      the object exists but no ref carries it: a fresh
                         clone will not have it (re-base the row)
      "absent"           a non-shallow checkout does not have it at all
      "shallow-absent"   this checkout is shallow, so absence proves nothing
      "no-git"           there is no history here to ask
    """
    if not _is_git_repo(repo_root):
        return "no-git"
    if _git_cat_file_t(repo_root, sha):
        # `rev-list <sha> --not --all` prints the sha only when no ref reaches
        # it — the dangling-object test, without walking the whole history.
        try:
            r = subprocess.run(
                ["git", "rev-list", "-1", sha, "--not", "--all"],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", cwd=str(repo_root), timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return "unreachable"
        return "unreachable" if (r.stdout or "").strip() else "verified"
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--is-shallow-repository"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=str(repo_root), timeout=10)
        shallow = (r.stdout or "").strip() == "true"
    except (OSError, subprocess.TimeoutExpired):
        shallow = False
    return "shallow-absent" if shallow else "absent"


def _is_owner(owner: Path, label: str, project_root: Path, devgate_root: Path) -> bool:
    """May THIS checkout repair the row's claim?

    A bundled ("devgate") row is another repository's record when the framework
    runs as a submodule inside a consumer: the consumer cannot re-base it and
    must not be failed for it. The owner is the framework's own checkout
    (standalone layout, where project root IS the devgate root), or the
    project's own overlay row in any layout.
    """
    if label != "devgate":
        return True
    try:
        return Path(project_root).resolve() == Path(devgate_root).resolve()
    except OSError:
        return False


_SHA_CHARS = frozenset("0123456789abcdefABCDEF")


def _looks_like_sha(value: str) -> bool:
    """True when `value` is a git SHA prefix (7-40 hex chars).

    Short prefixes count. Every foreign entry the 2026-10-25 `base-own-01`
    sweep found carried a 7-char SHA, which a 40-hex-only rule never resolved.
    """
    return 7 <= len(value) <= 40 and all(c in _SHA_CHARS for c in value)


def _is_git_repo(repo_root: Path) -> bool:
    """True when `git rev-parse --git-dir` succeeds in repo_root.

    Separates "this SHA is absent from the repo" (a finding) from "there is no
    git history here to ask". Both are gate failures under rel-fixcommit-01 —
    with distinct reasons, because only the first is evidence about the SHA.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=str(repo_root), timeout=10,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _parse_affected_files(raw) -> list[str]:
    """Normalise `affected_files` to a list regardless of its original shape.

    Handles three shapes seen in the wild:
      * ["a.go", "b.go"]                — plain list
      * "a.go,b.go"                      — comma-joined string
      * ["a.go,b.go,c.go"]               — list whose element(s) are comma-joined
    """
    if isinstance(raw, str):
        return [f.strip() for f in raw.split(",") if f.strip()]
    if isinstance(raw, list):
        out: list[str] = []
        for item in raw:
            out.extend(f.strip() for f in str(item).split(",") if f.strip())
        return out
    return []


def _load_entries(registry_path: Path) -> tuple[list[dict], list[str]]:
    """Parse JSONL registry. Shared semantics in gate_common.read_jsonl_registry."""
    return read_jsonl_registry(registry_path)


def check(registry_path: Path | None = None, *,
          devgate_root: Path | None = None,
          project_root: Path | None = None,
          scope: dict | None = None) -> tuple[int, list[str]]:
    """Run all hygiene checks over the EFFECTIVE registry — bundled baseline +
    project overlay merged by failure_id (the overlay entry replacing a same-id
    baseline entry is the overlay contract, not a duplicate; duplicates are
    only errors WITHIN one source file). An explicit registry_path checks that
    one file only.

    `devgate_root` / `project_root` are injectable for tests; they default to
    this file's checkout and the root-anchor contract.

    Returns (exit_code, findings).  findings are one-line messages for stdout/stderr.
    Exit 0 means clean; exit 1 means at least one ERROR was emitted.

    `base-own-01` decides which findings are errors: a BUNDLED ("devgate") entry
    with a stale affected_files path is an ERROR and the same finding on a
    project overlay entry is a WARNING, because an overlay goes stale as its
    project renames files. Fix_commit verification (rel-fixcommit-01) is not
    split by source: every non-sentinel 7-40 hex fix_commit must resolve in
    the owning repository's history, or the gate fails.

    Every entry is validated against the repo that OWNS it (DevGate entries
    against .devgate's git history and files, project entries against the
    project's) — merged entries reference commits/paths in different repos.
    """
    errors: list[str] = []
    warnings: list[str] = []
    if project_root is None:
        project_root = PROJECT_ROOT
    if devgate_root is None:
        devgate_root = Path(__file__).resolve().parent.parent

    if registry_path is not None:
        # An EXPLICITLY named registry that does not exist is a configuration
        # error, never a skip (audit finding: a typo'd FAILURE_REGISTRY_PATH
        # yielded zero entries, zero errors, exit 0 — a vacuous green from the
        # hygiene gate itself). The old guard only covered the "devgate" label.
        if not registry_path.exists():
            if scope is not None:
                scope.update(entries=0, sources={},
                             note=f"registry not found: {registry_path}")
            return 1, [f"registry not found: {registry_path}"]
        sources = [("registry", registry_path, project_root)]
    else:
        sources = [("devgate", devgate_root / ".guardrails" / "failure-registry.jsonl", devgate_root)]
        overlay = project_root / ".guardrails" / "failure-registry.jsonl"
        if overlay.exists() and overlay.resolve() != sources[0][1].resolve():
            sources.append(("project", overlay, project_root))

    # Parse every source; a source that fails to parse is reported and skipped
    # (like before), but any parse error is still a hard failure at the end.
    # merged: list of (entry, owner_repo, label, lineno), id -> position, with
    # overlay replacing a same-id baseline entry in place.
    merged: list[tuple[dict, Path, str, int]] = []
    pos_by_id: dict[str, int] = {}
    had_parse_error = False
    parsed_per_source: dict[str, int] = {}
    # spec: gate-scope-line-01
    # Scope is recorded as it is discovered, so main() can print an honest line
    # on every exit path - including the early ones. This gate used to print
    # NOTHING on a clean run, which made "validated 72 entries" and "found no
    # registry, shrugged" indistinguishable from CI; the consumer's workflow had
    # to count the merged input by hand to avoid a vacuous green.
    if scope is not None:
        scope.update(sources={label: 0 for label, _p, _o in sources},
                     entries=0, errors=0, warnings=0, note="")
    for label, path, owner in sources:
        if not path.exists():
            if label == "devgate":
                errors.append(f"registry not found: {path}")
                return 1, errors + warnings
            continue
        entries, parse_errors = _load_entries(path)
        if scope is not None:
            scope["sources"][label] = len(entries)
        errors.extend(f"{label}: {e}" for e in parse_errors)
        if parse_errors:
            had_parse_error = True
            continue
        seen_ids: set[str] = set()
        for lineno, entry in enumerate(entries, 1):
            eid = entry.get("failure_id", "")
            if not eid:
                errors.append(f"{label}:line {lineno}: missing or empty failure_id")
            elif eid in seen_ids:
                errors.append(f"{label}:line {lineno}: duplicate failure_id '{eid}'")
            else:
                seen_ids.add(eid)
            if eid and eid in pos_by_id:
                merged[pos_by_id[eid]] = (entry, owner, label, lineno)  # overlay replaces
            elif eid:
                pos_by_id[eid] = len(merged)
                merged.append((entry, owner, label, lineno))
            else:
                merged.append((entry, owner, label, lineno))
    if had_parse_error:
        if scope is not None:
            scope.update(entries=len(merged), errors=len(errors))
        return 1, errors + warnings

    # 2. Required fields (+ duplicate failure_id reported at merge time)
    for entry, _owner, label, lineno in merged:
        eid = entry.get("failure_id", "")
        missing = REQUIRED_FIELDS - set(entry.keys())
        if missing:
            errors.append(
                f"{label}:line {lineno} [{eid or '?'}]: missing field(s): {', '.join(sorted(missing))}"
            )

    # 3. Explicit files and bundled entries never receive overlay compatibility.
    overlay_ids = {e["failure_id"] for e, _, source, _ in merged
                   if source == "project" and e.get("failure_id")} if registry_path is None else set()
    seal = legacy_status.evaluate(project_root, overlay_ids=overlay_ids) if registry_path is None else {}
    errors.extend(f"legacy-status-seal: {why}" for why in
                  [*seal.get("problems", []), *seal.get("stale", {}).values()])
    legacy_sealed = 0
    not_run_seal = list(seal.get("unsealed", []))
    for entry, _owner, label, lineno in merged:
        status = entry.get("status", "")
        if status in VALID_STATUSES:
            continue
        if label == "project" and legacy_status.is_sealed(seal, entry, overlay_ids):
            legacy_sealed += 1
            continue
        reason = " (base-open-01: no verified historical binding)" if status == "open" else ""
        errors.append(f"{label}:line {lineno} [{entry.get('failure_id', '?')}]: "
                      f"invalid status '{status}' — expected one of {sorted(VALID_STATUSES)}{reason}")

    # 4. fix_commit via git — in the repo that OWNS the entry (rel-fixcommit-01).
    # EVERY hex fix_commit of 7-40 characters, bundled or overlay, is resolved
    # against the owner repository's history; documented sentinel values are
    # the only exemption. rel-fixcommit-02 splits the cannot-verify cases by
    # WHO CAN REPAIR THEM:
    #
    #   * this checkout owns the row (standalone layout, or any overlay row) ->
    #     an absent, unreachable or unaskable commit is an ERROR. The owner
    #     must re-base the row; a fresh clone cannot resolve it.
    #   * the row is bundled and this checkout is a CONSUMER (a submodule) ->
    #     the consumer cannot re-base another repository's record, so the
    #     claim is NOT_RUN with the row, the sha and the owner named. Exit 3,
    #     never 0: an unverifiable claim is not a verified one.
    not_run: list[str] = []
    for entry, owner, label, lineno in merged:
        fix = (entry.get("fix_commit") or "").strip()
        eid = entry.get("failure_id", "?")
        if not fix:
            errors.append(
                f"{label}:line {lineno} [{eid}]: empty fix_commit"
            )
        elif fix in DUMMY_COMMITS:
            pass  # documented sentinel — exempt from verification
        elif _looks_like_sha(fix):
            state = _sha_state(owner, fix)
            if state == "verified":
                continue
            consumer_row = not _is_owner(owner, label, project_root, devgate_root)
            reason = {
                "unreachable":
                    f"fix_commit '{fix}' exists as an object but no ref carries "
                    f"it — a fresh clone cannot resolve it (a rebase orphaned "
                    f"the row; re-base it to the commit on a branch)",
                "absent":
                    f"fix_commit '{fix}' not found in git history of {owner}",
                "shallow-absent":
                    f"fix_commit '{fix}' is not in this shallow checkout "
                    f"(fetch-depth is bounded, so absence is not evidence)",
                "no-git":
                    f"fix_commit '{fix}' CANNOT BE VERIFIED — no git history "
                    f"at {owner} (rel-fixcommit-01: verification is mandatory; "
                    f"use a documented sentinel such as 'pending' for a fix "
                    f"that is not landed)",
            }[state]
            line = f"{label}:line {lineno} [{eid}]: {reason}"
            if consumer_row:
                not_run.append(
                    line + f"  (rel-fixcommit-02 — bundled row: the owner "
                           f"({owner.name or owner}) must repair it; this "
                           f"checkout cannot, and does not read it as a "
                           f"verification)")
            elif state == "shallow-absent":
                not_run.append(line + "  (rel-fixcommit-02 — a shallow "
                                     "checkout cannot verify; fetch the history)")
            else:
                errors.append(line)
        # else: unusual value — accept but don't validate

    # 5. affected_files: path existence. base-own-01 makes a stale path in the
    # BUNDLED baseline an error ("a hygiene gate SHALL fail when a bundled entry
    # references a path absent from this tree"); an overlay keeps the warning.
    for entry, owner, label, lineno in merged:
        raw = entry.get("affected_files")
        if raw is None:
            continue  # caught as missing-field above
        paths = _parse_affected_files(raw)
        for p in paths:
            abs_path = owner / p
            if abs_path.exists():
                continue
            message = (
                f"{label}:line {lineno} [{entry.get('failure_id','?')}]: "
                f"affected_files path not found: '{p}'"
            )
            if label == "devgate":
                errors.append(
                    message + "  (base-own-01 — bundled entry references a path"
                              " absent from this tree)"
                )
            else:
                warnings.append(message + "  (warning — stale entry)")

    findings = errors + warnings
    if scope is not None:
        scope.update(entries=len(merged), errors=len(errors), warnings=len(warnings),
                     not_run=not_run, legacy_sealed=legacy_sealed,
                     legacy_declared=len(seal.get("rows") or {}),
                     legacy_problems=list(seal.get("problems") or [])
                     + list(seal.get("stale", {}).values()),
                     legacy_not_run=not_run_seal)
    # base-open-02: the exemption channel reports its own coverage. A legacy
    # `open` row the overlay carries and the seal does not name is NOT_RUN —
    # the gate read a row that no exemption covers, and saying so is not the
    # same as the vocabulary finding (which the caller still receives). It
    # cannot outrank an error: a FAIL stays a FAIL.
    not_run += not_run_seal
    if errors:
        return 1, findings + not_run
    if not_run:
        # rel-fixcommit-02: nothing FAILED, and nothing was verified either.
        # NOT_RUN (exit 3) is the honest verdict — a green here would be a
        # claim about another repository's data that this checkout cannot read.
        return 3, findings + not_run
    return 0, findings


def _run() -> tuple[int, dict]:
    """Run the gate and return (exit_code, scope).

    The scope is returned so ``__main__`` can report the gate's OWN
    evaluated-input count to gate-report (zero inputs must never read green).
    """
    env_path = os.getenv("FAILURE_REGISTRY_PATH", "")
    registry_path = Path(env_path) if env_path else None
    scope: dict = {}
    exit_code, findings = check(registry_path, scope=scope)
    # gate-scope-line-01: printed BEFORE the findings and on every exit path, so
    # `run-gate.sh` can require it and a green run cannot mean "scanned nothing".
    breakdown = ", ".join(f"{label} {n}" for label, n in scope.get("sources", {}).items())
    note = f" ({scope['note']})" if scope.get("note") else ""
    print(f"failure-registry: scope: {scope.get('entries', 0)} merged entries"
          f" [{breakdown}]; {scope.get('errors', 0)} error(s), "
          f"{scope.get('warnings', 0)} warning(s), "
          f"{len(scope.get('not_run', []))} not-run claim(s), "
          f"{scope.get('legacy_sealed', 0)}/{scope.get('legacy_declared', 0)} "
          f"legacy row(s) sealed{note}")
    for why in scope.get("legacy_problems", []) or []:
        print(f"legacy-status-seal: {why}", file=sys.stderr)
    if scope.get("not_run"):
        print("failure-registry: NOT_RUN (rel-fixcommit-02) — these fix_commit "
              "claims cannot be verified from this checkout; the verdict on "
              "them is 'not checked', never 'checked and clean'.")
    shown = 0
    for f in findings:
        if shown >= NOT_RUN_PRINT_CAP:
            print(f"  ... and {len(findings) - NOT_RUN_PRINT_CAP} more "
                  f"(the scope line carries the count)", file=sys.stderr)
            break
        print(f, file=sys.stderr if "not found" in f or "not found in git" in f else sys.stdout)
        shown += 1
    return exit_code, scope


def main() -> int:
    return _run()[0]


if __name__ == "__main__":
    import gate_report
    code, scope = _run()
    sys.exit(gate_report.finish("failure-registry", code,
                                standard=[__file__],
                                checked=scope.get("entries", 0)))

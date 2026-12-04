#!/usr/bin/env python3
# // spec: base-write-01, game-reg-04, game-reg-06
"""log_failure.py — append one entry to the DevGate failure registry.

The registry header points at this script ("Use scripts/log_failure.py to add
entries consistently"). It writes exactly one valid JSON line to
.guardrails/failure-registry.jsonl (override with the FAILURE_REGISTRY_PATH env
var, the same variable scripts/regression_check.py honours). The registry is
APPEND-ONLY: this script never rewrites, reorders, or deletes existing lines.

Every bug fix should be logged here. The `regression_pattern` field is what
scripts/regression_check.py compiles and matches against newly ADDED lines of a
diff, so a fix without an entry is a fix that can silently regress.

Language-agnostic: nothing here assumes a package manager, language, or
directory layout. Paths passed to --affected-files are recorded verbatim
(repo-relative paths are the convention, so the file_glob matching in
regression_check.py can scope patterns to them).

Usage:
  python3 scripts/log_failure.py \\
      --error-message "guardrails scan matched absolute paths against relative globs" \\
      --category lint --severity high \\
      --root-cause "walk() yields absolute paths; globMatch expected repo-relative" \\
      --affected-files scripts/guardrails-scan.mjs \\
      --fix-commit 80b0c9b \\
      --regression-pattern 'globMatch\\(rule\\.file_glob, absolutePath\\)' \\
      --file-glob '*.mjs' \\
      --prevention-rule "strip the repo root before glob-matching" \\
      --status resolved

Gameplay-crash entries (game-reg-06) are a different contract: a crash without
the seed and input trace of the run that produced it is not comparable, so
`--gameplay-crash` makes `--seed` and `--input-trace` required and the writer
refuses the entry (exit 1, naming what is missing) instead of registering a
regression that can never be replayed.

Prints the generated failure_id, then the registry file that received the
entry (base-write-01: "the tool SHALL report which file received the entry").
Exit 0 on success, 1 on write error or a refused gameplay-crash entry.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# scripts/ lives directly under the DevGate root. DEFAULT target (H8 fix,
# fix-vacuous-and-broken-gates): the PROJECT's own overlay registry at
# <project>/.guardrails/failure-registry.jsonl — a consumer's bugs belong in
# the consumer's overlay, not in the shared baseline shipped to everyone (the
# old default wrote into the submodule and is how the shipped registry
# accumulated entries referencing other repos' files). Consumers of DevGate
# ITSELF (this repo, standalone layout) resolve to the same file the old
# default used. Opt into the baseline explicitly with --baseline.
# FAILURE_REGISTRY_PATH still overrides everything.
DEVGATE_ROOT = Path(__file__).resolve().parent.parent
if DEVGATE_ROOT.name == ".devgate":
    PROJECT_ROOT = DEVGATE_ROOT.parent
else:
    PROJECT_ROOT = DEVGATE_ROOT
DEFAULT_REGISTRY = PROJECT_ROOT / ".guardrails" / "failure-registry.jsonl"
BASELINE_REGISTRY = DEVGATE_ROOT / ".guardrails" / "failure-registry.jsonl"

CATEGORIES = ("build", "runtime", "test", "type", "lint", "deploy", "config", "regression")
SEVERITIES = ("low", "medium", "high", "critical")
STATUSES = ("active", "resolved", "deprecated")


def registry_path(baseline: bool = False) -> Path:
    """The registry to append to: FAILURE_REGISTRY_PATH, else the project
    overlay (or the bundled baseline with --baseline)."""
    override = os.environ.get("FAILURE_REGISTRY_PATH")
    if override:
        return Path(override)
    return BASELINE_REGISTRY if baseline else DEFAULT_REGISTRY


def build_entry(args: argparse.Namespace) -> dict:
    """Assemble one registry entry matching the shape already in the registry.

    Field order and names mirror the existing entries (failure_id, timestamp,
    category, severity, error_message, root_cause, affected_files, fix_commit,
    regression_pattern, prevention_rule, status, updated_at) so a hand-written
    line and a generated line are indistinguishable. `file_glob` is only
    included when supplied — it is an optional scoping field read by
    regression_check.py.
    """
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = {
        "failure_id": args.failure_id or "FAIL-" + uuid.uuid4().hex[:8],
        "timestamp": now,
        "category": args.category,
        "severity": args.severity,
        "error_message": args.error_message,
        "root_cause": args.root_cause,
        # Normalize: each --affected-files value may carry several
        # comma-separated paths (the natural way to record a file list), and
        # the registry's own hygiene gate requires one real path per element.
        # A comma-joined string recorded verbatim becomes one nonexistent
        # "path" and reds failure_registry_check downstream.
        "affected_files": [
            part for value in args.affected_files
            for part in (p.strip() for p in value.split(",")) if part
        ],
        "fix_commit": args.fix_commit,
        "regression_pattern": args.regression_pattern,
        "prevention_rule": args.prevention_rule,
        "status": args.status,
        "updated_at": now,
    }
    if args.file_glob:
        entry["file_glob"] = args.file_glob
    if getattr(args, "seed", ""):
        entry["seed"] = args.seed
    if getattr(args, "stream_id", ""):
        entry["stream_id"] = args.stream_id
    if getattr(args, "input_trace", ""):
        entry["input_trace"] = args.input_trace
    if getattr(args, "gameplay_crash", False):
        entry["kind"] = "gameplay-crash"
    return entry


def gameplay_crash_errors(args: argparse.Namespace) -> list:
    """game-reg-06: determinism evidence is required for gameplay crashes.

    A gameplay-crash entry without the seed and input trace of the run that
    produced it cannot be replayed, so it must not be registered as a
    regression at all. Non-gameplay entries keep seed/trace optional.
    """
    if not getattr(args, "gameplay_crash", False):
        return []
    missing = []
    if not (getattr(args, "seed", "") or "").strip():
        missing.append("--seed")
    if not (getattr(args, "input_trace", "") or "").strip():
        missing.append("--input-trace")
    if missing:
        return [
            "gameplay-crash entry missing {}: a crash without the seed and "
            "input trace of the run that produced it is not comparable; "
            "refusing to register it as a regression - rerun seeded and log "
            "the replay".format(", ".join(missing))
        ]
    return []


def build_parser() -> argparse.ArgumentParser:
    """The CLI surface. Split out of main() so the flag contract is testable."""
    ap = argparse.ArgumentParser(
        description="append an entry to the DevGate failure registry (append-only)"
    )
    ap.add_argument("--error-message", required=True, help="the actual error message")
    ap.add_argument("--category", default="regression", choices=CATEGORIES)
    ap.add_argument("--severity", default="medium", choices=SEVERITIES)
    ap.add_argument("--root-cause", default="", help="why the failure occurred")
    ap.add_argument(
        "--affected-files",
        action="append",
        default=[],
        metavar="PATH",
        help="repo-relative file involved (repeatable; comma-separated lists are split)",
    )
    ap.add_argument("--fix-commit", default="", help="git SHA of the fixing commit")
    ap.add_argument(
        "--regression-pattern",
        default="",
        help="regex that regression_check.py matches against ADDED diff lines",
    )
    ap.add_argument(
        "--file-glob",
        action="append",
        default=[],
        metavar="GLOB",
        help="restrict regression_pattern to matching files (repeatable, optional)",
    )
    ap.add_argument("--prevention-rule", default="", help="rule preventing recurrence")
    ap.add_argument("--status", default="resolved", choices=STATUSES)
    ap.add_argument(
        "--failure-id",
        default="",
        help="explicit failure_id (default: generated FAIL-<uuid8>)",
    )
    ap.add_argument(
        "--seed",
        default="",
        help="session seed for play-side / red-eye regressions (optional, "
             "required with --gameplay-crash)",
    )
    ap.add_argument(
        "--stream-id",
        default="",
        help="capture stream_id joining to .guardrails/sessions.jsonl (optional)",
    )
    ap.add_argument(
        "--input-trace",
        default="",
        help="input trace of the run that produced the failure (optional, "
             "required with --gameplay-crash)",
    )
    ap.add_argument(
        "--gameplay-crash",
        action="store_true",
        help="this entry is a gameplay crash: --seed and --input-trace become "
             "required, and an unseeded crash is refused (game-reg-06)",
    )
    # base-write-01 names the flag `--upstream`; --baseline is kept as an
    # accepted alias so existing callers, agent instructions and CI steps that
    # learned the older spelling keep working. Same destination either way.
    ap.add_argument(
        "--upstream",
        "--baseline",
        dest="baseline",
        action="store_true",
        help="append to the shared DevGate baseline registry instead of the "
             "project overlay (for maintainers of DevGate itself)",
    )
    ap.add_argument(
        "--registry",
        dest="registry",
        default=None,
        metavar="PATH",
        help="explicit registry path (same as FAILURE_REGISTRY_PATH env)",
    )
    return ap


def main() -> int:
    args = build_parser().parse_args()

    # game-reg-06: refuse an unseeded/traceless gameplay crash BEFORE anything
    # is written - the registry must never hold a regression that cannot be
    # replayed. The refusal names exactly what is missing.
    for error in gameplay_crash_errors(args):
        print(f"error: {error}", file=sys.stderr)
        return 1

    entry = build_entry(args)

    # One entry MUST be exactly one line: a newline would corrupt the JSONL.
    line = json.dumps(entry, ensure_ascii=False)
    if "\n" in line:
        print("error: serialized entry contains a newline", file=sys.stderr)
        return 1

    path = Path(args.registry) if args.registry else registry_path(args.baseline)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
        with path.open("a", encoding="utf-8") as fh:
            # Newline repair: if a previous writer left the file without a
            # trailing newline, appending directly would merge two entries.
            if existing and not existing.endswith("\n"):
                fh.write("\n")
            fh.write(line + "\n")
    except OSError as exc:
        print(f"error: could not append to {path}: {exc}", file=sys.stderr)
        return 1

    print(entry["failure_id"])
    print(f"registry: {path}")  # base-write-01: name the file that received it
    return 0


if __name__ == "__main__":
    sys.exit(main())

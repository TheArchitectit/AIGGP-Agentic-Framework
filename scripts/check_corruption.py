#!/usr/bin/env python3
# spec: fw-corruption-01
"""Corruption scanner (fw-corruption-01).

The content scan detects lossy decoding, mojibake, controls, and invisible
reordering characters. The diff scan detects suspicious substitutions,
mass rewrites, and bulk mutations. Empty scans fail closed; baselines only
decrease. Gitlink-only and pure-rename diffs pass with a note.

Allowlist dispositions are LINE-scoped (corruption_allow.py): a row pins the
exact digest-bearing line(s) that legitimately rotate, or declares a genuinely
generated file. Content corruption, a non-digest flip, and a rewrite the line
scope does not cover are never exempt.

Hunk parsing, diff judgement, and allowlist loading live in corruption_diff.py
and corruption_allow.py and are re-exported here for callers and tests.

Exit: 0 clean; 1 violations; 2 usage.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# Sibling-module bootstrap (the regression_diff.py idiom): make the split-out
# modules importable both when run as a script (its dir is sys.path[0]) and
# when loaded via importlib by the tests (dir NOT on sys.path).
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from corruption_allow import (  # noqa: E402
    AllowEntry, AllowlistError, load_allowlist, stale_line_dispositions)
from corruption_diff import (  # noqa: E402
    BULK_MUTATION_FILES, EXIT_OK, EXIT_VIOLATIONS, FLIP_DIFF_RATIO,
    FLIP_LEN_TOLERANCE, MASS_REWRITE_MIN_LINES, ReviewModeError, _GITLINK_META,
    _added_lines, _checksum_line_parts, _diff_hunks, _gitlink_update_count,
    _removed_lines, _rename_update_count, _replacement_blocks, scan_diff,
    validate_review_mode)

EXIT_USAGE = 2

BASELINE = Path(".guardrails") / "corruption-baseline.json"

REPLACEMENT = "\ufffd"
# C1 controls are almost always mojibake (UTF-8 continuation bytes 0x80-0xBF
# decoded as Latin-1). C0 controls other than tab/LF/CR are never intended.
C1 = re.compile(r"[\u0080-\u009f]")
C0 = re.compile(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]")
ZW_BIDI = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
MOJIBAKE = re.compile(
    r"\u00c2[\u00a0-\u00bf]"          # A-circumflex + latin-1 (section sign etc)
    r"|\u00e2\u20ac[\u0080-\u00ff]?"  # a-circumflex + euro (curly quotes)
    r"|\u00c3[\u0080-\u00bf]"         # A-tilde + high byte (e-acute, e-grave)
    r"|\u00ef\u00bb\u00bf"            # BOM mis-read as Latin-1
)


def _load_gate_common():
    here = Path(__file__).resolve()
    for cand in (here.parent, here.parent.parent / "scripts"):
        if (cand / "gate_common.py").is_file():
            sys.path.insert(0, str(cand))
            break
    import gate_common  # noqa: E402
    return gate_common


def tracked_files(root: Path) -> list[str]:
    r = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode != 0:
        print(f"check-corruption: FAIL - git ls-files failed: {r.stderr}",
              file=sys.stderr)
        sys.exit(EXIT_USAGE)
    return [f for f in r.stdout.split("\0") if f]


def load_json_map(root: Path, name: Path, kind: str) -> dict:
    path = root / name
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"check-corruption: FAIL - {kind} unreadable: {exc}", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    return data


def load_baseline(root: Path) -> dict[str, int]:
    data = load_json_map(root, BASELINE, "baseline")
    files = data.get("files") or {}
    if not isinstance(files, dict):
        print("check-corruption: FAIL - baseline 'files' must be an object",
              file=sys.stderr)
        sys.exit(EXIT_USAGE)
    return {k: int(v) for k, v in files.items()}


def _load_dispositions(root: Path) -> dict[str, AllowEntry] | None:
    """Load the line-scoped allowlist; None is a usage failure, never empty."""
    try:
        return load_allowlist(root)
    except AllowlistError as exc:
        print(f"check-corruption: FAIL - allowlist unreadable: {exc}",
              file=sys.stderr)
        return None


def content_findings(text: str) -> list[str]:
    out: list[str] = []
    if REPLACEMENT in text:
        out.append(f"U+FFFD replacement char x{text.count(REPLACEMENT)} "
                   f"(lossy decode)")
    m = MOJIBAKE.findall(text)
    if m:
        out.append(f"mojibake sequence x{len(m)} (UTF-8 re-decoded as Latin-1)")
    c1 = C1.findall(text)
    if c1:
        out.append(f"C1 control char x{len(c1)} (near-certain mojibake)")
    c0 = C0.findall(text)
    if c0:
        out.append(f"C0 control char x{len(c0)}")
    zw = ZW_BIDI.findall(text)
    if zw:
        out.append(f"zero-width/bidi char x{len(zw)} (invisible)")
    if "\x00" in text:
        out.append(f"NUL byte x{text.count(chr(0))} in a text file")
    return out


def scan_content(root: Path, gc, skip_dirs, allow: dict[str, AllowEntry],
                 baseline: dict[str, int], max_report: int) -> int:
    files = [f for f in tracked_files(root) if gc.is_text_file(f)]
    # Match the skip list against the path RELATIVE to the scanned root.
    # `git ls-files` already yields repo-relative paths; a caller that hands
    # scan_content an absolute path is normalised the same way. Matching raw
    # absolute parts made any repo living under a directory whose name
    # appears in the list (e.g. /mnt/data/git/...) match every file and scan
    # zero anchors (#76, 2026-12-12); calling relative_to() unconditionally
    # then crashed on the relative paths (2026-12-17).
    def _repo_relative(f: str) -> Path:
        p = Path(f)
        if not p.is_absolute():
            return p
        try:
            return p.relative_to(root)
        except ValueError:
            return p

    files = [f for f in files
             if not any(part in skip_dirs for part in _repo_relative(f).parts)]
    per_file: dict[str, list[str]] = {}
    scanned = 0
    for rel in files:
        try:
            data = (root / rel).read_bytes()
        except OSError:
            continue
        scanned += 1
        # Content corruption is NEVER exempt: the allowlist scopes DIFF-line
        # digest rotations only. The old whole-path skip let an allowlisted
        # file carry any content damage unexamined.
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            per_file[rel] = [f"not valid UTF-8 at byte {exc.start}"]
            continue
        found = content_findings(text)
        if found:
            per_file[rel] = found
    if scanned == 0:
        print("check-corruption: FAIL - zero text files scanned (no vacuous green)",
              file=sys.stderr)
        return EXIT_VIOLATIONS
    over = {k: v for k, v in per_file.items() if len(v) > baseline.get(k, 0)}
    improved = {k for k in baseline
                if len(per_file.get(k, [])) < baseline[k]}
    if over:
        total = sum(len(v) for v in over.values())
        print(f"check-corruption: FAIL - {len(over)} file(s) exceed their "
              f"corruption baseline (fw-corruption-01); {total} finding(s)")
        shown = 0
        for rel in sorted(over):
            for f in over[rel]:
                if shown >= max_report:
                    break
                print(f"  {rel}: {f}")
                shown += 1
        if shown < total:
            print(f"  ... and {total - shown} more")
        print("  fix: restore the file from git history and re-encode it "
              "(lossy decode is not reversible); the corruption allowlist "
              "never exempts content - it scopes diff-line digest rotations only")
        return EXIT_VIOLATIONS
    if improved:
        print(f"check-corruption: note - {len(improved)} file(s) improved below "
              f"baseline; tighten .guardrails/corruption-baseline.json")
    # A disposition that no longer matches its line is dead weight, never an
    # exemption: report it so the writer refreshes the pin (CI runs --check).
    stale = stale_line_dispositions(root, allow)
    for note in stale[:max_report]:
        print(f"check-corruption: note - stale disposition: {note}")
    if len(stale) > max_report:
        print(f"  ... and {len(stale) - max_report} more stale disposition(s)")
    grand = sum(baseline.get(k, 0) for k in per_file)
    print(f"check-corruption: OK - {scanned} text file(s) within baseline "
          f"({grand} grandfathered finding(s))")
    return EXIT_OK


def main() -> int:
    ap = argparse.ArgumentParser(
        prog="check_corruption",
        description="data-corruption + bad-flip gate (fw-corruption-01)")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--range", help="git revision range A..B (diff scan)")
    ap.add_argument("--reviewed-transitions", action="store_true",
                    help="apply protected reviews to exact substitutions in a committed range")
    ap.add_argument("--repository-id", help="canonical OWNER/REPO identity; enables exact range mode")
    ap.add_argument("--review-file", help="detached trusted review JSON outside --repo")
    ap.add_argument("--review-sha256", help="authority-supplied SHA-256 for --review-file")
    ap.add_argument("--staged", action="store_true", help="scan the staged diff")
    ap.add_argument("--no-baseline", action="store_true")
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--strict-mass-rewrite", action="store_true",
                    help="treat a single whole-file rewrite as fatal (default: warn)")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    try:
        review_mode = validate_review_mode(args)
    except ReviewModeError as exc:
        ap.error(str(exc))
    gc = _load_gate_common()
    try:
        skip_dirs = gc.load_skip_dirs()
    except Exception as exc:
        print(f"check-corruption: FAIL - cannot load scope contract: {exc}",
              file=sys.stderr)
        return EXIT_USAGE

    max_report = 10**9 if args.list else 30

    if args.range or args.staged:
        if review_mode == "protected":
            try:
                import corruption_reviews
                return corruption_reviews.run_protected_range(
                    root, args.range, max_report, args.strict_mass_rewrite, scan_diff)
            except (ImportError, OSError, ValueError, RecursionError) as exc:
                print(f"check-corruption: FAIL - protected review: {exc}",
                      file=sys.stderr)
                return EXIT_USAGE
        if review_mode == "detached":
            try:
                import corruption_review
                return corruption_review.run_detached_range(
                    root, args.range, args.repository_id, args.review_file,
                    args.review_sha256, max_report, args.strict_mass_rewrite,
                    scan_diff)
            except (ImportError, OSError, ValueError, RecursionError) as exc:
                print(f"check-corruption: FAIL - exact range review: {exc}",
                      file=sys.stderr)
                return EXIT_USAGE
        allow = _load_dispositions(root)
        if allow is None:
            return EXIT_USAGE
        cmd = ["git", "-C", str(root), "diff", "--no-color", "--unified=0"]
        if args.range:
            cmd.append(args.range)
        else:
            cmd.append("--cached")
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print(f"check-corruption: FAIL - git diff failed: {r.stderr}",
                  file=sys.stderr)
            return EXIT_USAGE
        return scan_diff(r.stdout, allow, max_report, args.strict_mass_rewrite)

    if args.write_baseline:
        files = [f for f in tracked_files(root) if gc.is_text_file(f)]
        files = [f for f in files
                 if not any(p in skip_dirs for p in Path(f).parts)]
        per: dict[str, int] = {}
        for rel in files:
            try:
                text = (root / rel).read_bytes().decode("utf-8")
            except (OSError, UnicodeDecodeError):
                per[rel] = per.get(rel, 0) + 1
                continue
            n = len(content_findings(text))
            if n:
                per[rel] = n
        doc = {"api_version": "devgate.corruption-baseline/v1",
               "note": ["fw-corruption-01 ratchet: grandfathered corruption.",
                        "May only DECREASE."],
               "files": dict(sorted(per.items()))}
        (root / BASELINE).write_text(json.dumps(doc, indent=1) + "\n",
                                     encoding="utf-8")
        print(f"check-corruption: wrote baseline - {len(per)} file(s), "
              f"{sum(per.values())} finding(s)")
        return EXIT_OK

    allow = _load_dispositions(root)
    if allow is None:
        return EXIT_USAGE
    baseline = {} if args.no_baseline else load_baseline(root)
    return scan_content(root, gc, skip_dirs, allow, baseline, max_report)


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("corruption", main(), standard=[__file__]))

#!/usr/bin/env python3
# spec: fw-corruption-01
"""Corruption scanner (fw-corruption-01).

The content scan detects lossy decoding, mojibake, controls, and invisible
reordering characters. The diff scan detects suspicious substitutions,
mass rewrites, and bulk mutations. Empty scans fail closed; baselines only
decrease. Gitlink-only and pure-rename diffs pass with a note.

Hunk parsing and substitution pairing live in corruption_diff.py and are
re-exported here for callers and tests.

Exit: 0 clean; 1 violations; 2 usage.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

# Sibling-module bootstrap (the regression_diff.py idiom): make the split-out
# diff parser importable both when run as a script (its dir is sys.path[0]) and
# when loaded via importlib by the tests (dir NOT on sys.path).
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

EXIT_OK = 0
EXIT_VIOLATIONS = 1
EXIT_USAGE = 2

BASELINE = Path(".guardrails") / "corruption-baseline.json"
ALLOWLIST = Path(".guardrails") / "corruption-allowlist.json"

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

FLIP_LEN_TOLERANCE = 0.15
FLIP_DIFF_RATIO = 0.60
MASS_REWRITE_RATIO = 0.60
MASS_REWRITE_MIN_LINES = 8
# A single commit that rewrites this many whole files is the bulk-mutation
# (ransomware / runaway-script) shape, not an edit.
BULK_MUTATION_FILES = 10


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


def load_allowlist(root: Path) -> dict[str, str]:
    data = load_json_map(root, ALLOWLIST, "allowlist")
    entries = data.get("entries") or []
    out: dict[str, str] = {}
    for row in entries:
        if not isinstance(row, dict) or not str(row.get("reason", "")).strip():
            print(f"check-corruption: FAIL - allowlist row without a reason: {row!r}",
                  file=sys.stderr)
            sys.exit(EXIT_USAGE)
        p = row.get("path")
        if not p:
            print(f"check-corruption: FAIL - allowlist row without a path: {row!r}",
                  file=sys.stderr)
            sys.exit(EXIT_USAGE)
        out[p] = row["reason"]
    return out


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


def scan_content(root: Path, gc, skip_dirs, allow: dict[str, str],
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
        if rel in allow:
            continue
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
              "(lossy decode is not reversible); if the bytes are a deliberate "
              "fixture, add a reasoned row to .guardrails/corruption-allowlist.json")
        return EXIT_VIOLATIONS
    if improved:
        print(f"check-corruption: note - {len(improved)} file(s) improved below "
              f"baseline; tighten .guardrails/corruption-baseline.json")
    grand = sum(baseline.get(k, 0) for k in per_file)
    print(f"check-corruption: OK - {scanned} text file(s) within baseline "
          f"({grand} grandfathered finding(s))")
    return EXIT_OK


# The hunk-level diff parser (_GITLINK_META, _diff_hunks and the hunk/line
# helpers built on it) moved to scripts/corruption_diff.py (500-line cap
# split); re-exported here so callers and tests keep importing one module.
from corruption_diff import (  # noqa: E402
    ReviewModeError, _GITLINK_META, _added_lines, _diff_hunks, _gitlink_update_count,
    validate_review_mode,
    _removed_lines, _rename_update_count, _replacement_blocks)

# A checksum-manifest line: a fixed-width hex digest, whitespace, then a path.
# Used to tell "a digest was updated" apart from "content was flipped", which
# character comparison cannot do on its own (see scan_diff).
_CHECKSUM_LINE = re.compile(r"^([0-9a-fA-F]{32,128})[ \t]+(\S.*)$")


def _checksum_line_parts(line: str) -> tuple[str, str] | tuple[None, None]:
    """Return (digest, path) if this is a checksum line, else (None, None)."""
    m = _CHECKSUM_LINE.match(line.strip())
    if not m:
        return None, None
    return m.group(1), m.group(2)


def scan_diff(diff: str, allow: dict[str, str], max_report: int,
              strict_mass_rewrite: bool = False,
              exact_review: dict | None = None, reviews=None) -> int:
    if exact_review is not None and reviews is not None:
        raise ValueError("protected and detached review modes are mutually exclusive")
    added = list(_added_lines(diff))
    removed = list(_removed_lines(diff))
    if not added and not removed:
        if reviews is not None:
            reviews.check_current()
        # Pin bumps and 100% renames are real ranges with nothing textual to
        # judge (the moved bytes are covered by the full-tree content scan);
        # zero lines with neither means an empty range - vacuous, so FAILS.
        gitlinks = _gitlink_update_count(diff)
        if gitlinks:
            print(f"check-corruption: OK - diff scan: {gitlinks} submodule "
                  f"pointer update(s) (gitlink) - nothing textual to judge")
            return EXIT_OK
        renames = _rename_update_count(diff)
        if renames:
            print(f"check-corruption: OK - diff scan: {renames} file move(s) "
                  f"(100% rename) - nothing textual to judge")
            return EXIT_OK
        print("check-corruption: FAIL - diff scan evaluated zero lines "
              "(no vacuous green)", file=sys.stderr)
        return EXIT_VIOLATIONS

    fails: list[str] = []
    warnings: list[str] = []
    flips: list[str] = []
    mass_rewrites: list[dict] = []
    reviewed: list[tuple[str, int, str]] = []

    # Flip detection: pair removed/added lines ONLY inside the contiguous -/+
    # run git reports, in order; a same-length line with a high character-level
    # difference is a substitution flip. A run is scoped to a hunk, because a
    # pure insertion replaces nothing and must not be paired with anything.
    from collections import defaultdict
    rem_by_file: dict[str, int] = defaultdict(int)
    add_by_file: dict[str, int] = defaultdict(int)
    for p, _ln, _t in removed:
        rem_by_file[p] += 1
    for p, _ln, _t in added:
        add_by_file[p] += 1

    # Whole-file rewrites assert no line correspondence (see
    # _replacement_blocks): their equal-size alignment blocks pair unrelated
    # lines and invent substitution flips. They are judged by the mass-rewrite
    # rule below alone (warn by default, fatal under --strict-mass-rewrite,
    # counted toward BULK MUTATION).
    rewrite_paths = {
        p for p in add_by_file
        if add_by_file[p] >= MASS_REWRITE_MIN_LINES
        and rem_by_file[p] >= MASS_REWRITE_MIN_LINES
    }

    for path, hunk in _diff_hunks(diff):
        if path in allow or path in rewrite_paths:
            continue
        for rems, adds in _replacement_blocks(hunk):
            for i in range(min(len(rems), len(adds))):
                ln, new = adds[i]
                old = rems[i]
                if len(old) < 8:
                    continue
                # PRECISION, not weakening: a checksum manifest's whole purpose
                # is that its digest column changes when content changes. A
                # line shaped "<digest>  <path>" whose PATH is unchanged and
                # whose digest moved is an updated checksum, not a data flip —
                # and character comparison cannot tell them apart, because a
                # hex digest is fixed-length, so a legitimate update lands at
                # ~60-65% characters changed with 0% length delta. That is
                # EXACTLY the flip signature. Skip only when BOTH sides carry a
                # digest AND the path column matches; a digest line whose path
                # also changed, or a non-digest line, is still a flip. Proved
                # by negative control both ways.
                old_d, old_p = _checksum_line_parts(old)
                new_d, new_p = _checksum_line_parts(new)
                if old_d and new_d and old_p == new_p:
                    continue
                ratio = 1.0 - SequenceMatcher(None, old, new).ratio()
                len_delta = abs(len(new) - len(old)) / max(1, len(old))
                if len_delta <= FLIP_LEN_TOLERANCE and ratio >= FLIP_DIFF_RATIO:
                    finding = (f"{path}:{ln}: substitution flip "
                               f"({ratio*100:.0f}% of characters changed, "
                               f"length within {len_delta*100:.0f}%)")
                    flips.append(finding)
                    identity = reviews.match(path, ln) if reviews is not None else None
                    if identity is not None:
                        reviewed.append((path, ln, identity))
                    else:
                        fails.append(finding)

    bulk_files = 0
    for path in sorted(add_by_file):
        if path in allow:
            continue
        # A whole-file rewrite: many added AND many removed lines at once.
        if (add_by_file[path] >= MASS_REWRITE_MIN_LINES
                and rem_by_file[path] >= MASS_REWRITE_MIN_LINES):
            bulk_files += 1
            mass_rewrites.append({"path": path, "added": add_by_file[path],
                                  "removed": rem_by_file[path]})
            msg = (f"{path}: MASS REWRITE - {add_by_file[path]} added / "
                   f"{rem_by_file[path]} removed line(s) in one change")
            (fails if strict_mass_rewrite else warnings).append(msg)

    if bulk_files >= BULK_MUTATION_FILES:
        fails.append(
            f"BULK MUTATION - {bulk_files} whole files rewritten in one change "
            f"(ransomware / runaway-script shape)")

    if exact_review is not None:
        inventory = {
            "flips": sorted(flips),
            "mass_rewrites": mass_rewrites,
            "strict_mass_rewrite": strict_mass_rewrite,
            "bulk_mutation": ({"files": bulk_files,
                               "threshold": BULK_MUTATION_FILES}
                              if bulk_files >= BULK_MUTATION_FILES else None),
            "failures": sorted(fails),
            "warnings": sorted(warnings),
        }
        if exact_review["inventory"] == inventory:
            print(f"check-corruption: REVIEWED - {exact_review['review_id']} "
                  "matches the exact committed range findings")
            for finding in [*fails, *warnings]:
                print(f"  REVIEWED: {finding}")
            print(f"check-corruption: OK - detached review covers {len(flips)} "
                  f"substitution flip(s), {bulk_files} mass rewrite(s)")
            return EXIT_OK
        print("check-corruption: detached review identity matched but finding "
              "inventory differed; full range findings remain enforced")

    if reviews is not None:
        reviews.check_current()
        # spec: scan-corruption-reviewed-visible-01
        for path, line, identity in reviewed[:max_report]:
            print(f"check-corruption: VIOLATED EXCEPTION-ADVISORY {path}:{line} "
                  f"substitution flip; exception={identity}")
        if len(reviewed) > max_report:
            print(f"check-corruption: {len(reviewed)} reviewed substitutions total; "
                  "use --list for all")

    if fails:
        print(f"check-corruption: FAIL - {len(fails)} data-flip / "
              f"bulk-mutation finding(s) (fw-corruption-01)")
        for f in fails[:max_report]:
            print(f"  {f}")
        print("  fix: verify the change is intentional; a substitution flip or "
              "bulk mutation is the shape of corruption, not an edit")
        return EXIT_VIOLATIONS

    for w in warnings[:max_report]:
        print(f"check-corruption: WARNING - {w}")
    if reviewed:
        print(f"check-corruption: OK - diff scan passed with {len(reviewed)} "
              "reviewed substitution(s) and no blocking findings")
        return EXIT_OK
    skipped = _gitlink_update_count(diff)
    print(f"check-corruption: OK - diff scan clean "
          f"({len(added)} added / {len(removed)} removed line(s), "
          f"{bulk_files} whole-file rewrite(s) warned"
          + (f", {skipped} gitlink pin update(s) skipped" if skipped else "")
          + ")")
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
        allow = load_allowlist(root)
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

    allow = load_allowlist(root)

    if args.write_baseline:
        files = [f for f in tracked_files(root) if gc.is_text_file(f)]
        files = [f for f in files
                 if not any(p in skip_dirs for p in Path(f).parts)]
        per: dict[str, int] = {}
        for rel in files:
            if rel in allow:
                continue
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

    baseline = {} if args.no_baseline else load_baseline(root)
    return scan_content(root, gc, skip_dirs, allow, baseline, max_report)


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("corruption", main(), standard=[__file__]))

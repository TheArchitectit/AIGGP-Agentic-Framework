#!/usr/bin/env python3
# spec: fw-corruption-01
"""corruption_diff.py — hunk-accurate diff parsing and judgement for the
corruption gate (fw-corruption-01).

Split out of scripts/check_corruption.py to keep both under DevGate's own
500-line hard limit (check_corruption.py stood at 518). One file, one concern:
turning a unified diff into hunks of (kind, lineno, text) records, the
aligned replacement pairing the substitution-flip judgement needs, and the
diff verdict itself (flip / mass-rewrite / bulk-mutation).

check_corruption.py re-exports the helpers below, so callers and tests keep
importing one module.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from difflib import SequenceMatcher

EXIT_OK = 0
EXIT_VIOLATIONS = 1

FLIP_LEN_TOLERANCE = 0.15
FLIP_DIFF_RATIO = 0.60
MASS_REWRITE_MIN_LINES = 8
# A single commit that rewrites this many whole files is the bulk-mutation
# (ransomware / runaway-script) shape, not an edit.
BULK_MUTATION_FILES = 10

# Gitlink metadata in a unified diff: a commit pointer, not a text file
# (measured flip false positive - see the gitlink test in test_check_corruption).
_GITLINK_META = re.compile(
    r"^(?:index \S+\.\.\S+|new file mode|deleted file mode) 160000$")


class ReviewModeError(ValueError):
    """Review mode arguments conflict before any authority or scope is read."""


# spec: scan-corruption-reviewed-default-01
def validate_review_mode(args) -> str | None:
    protected = bool(args.reviewed_transitions)
    detached = (args.repository_id is not None or args.review_file is not None
                or args.review_sha256 is not None)
    if protected and detached:
        raise ReviewModeError("protected and detached review modes are mutually exclusive")
    if args.review_file is not None and args.review_sha256 is None:
        raise ReviewModeError("--review-file requires --review-sha256")
    if args.review_sha256 is not None and args.review_file is None:
        raise ReviewModeError("--review-sha256 requires --review-file")
    if ((args.review_file is not None or args.review_sha256 is not None)
            and args.repository_id is None):
        raise ReviewModeError("detached review requires --repository-id")
    mode = "protected" if protected else "detached" if detached else None
    if mode is not None:
        if not args.range or args.staged:
            raise ReviewModeError(f"{mode} review mode requires only a committed --range")
        if args.write_baseline or args.no_baseline:
            raise ReviewModeError(f"{mode} review mode cannot be combined with baseline options")
    return mode


def _diff_hunks(diff: str):
    """Yield ``(path, [(kind, lineno, text), ...])`` once per hunk.

    The single diff parser in this gate. ``kind`` is ``+``, ``-`` or a space
    (context). Header lines are recognised ONLY before the first hunk of a
    file, so a removed line whose content begins with ``--`` (``--- a note``
    in Markdown) is data, not a file header.

    Hunks stay separate because the flip judgement is about a place in a file,
    not about a file: see ``_replacement_blocks``.
    """
    path = None
    old_path = None
    hunk: list[tuple[str, int, str]] = []
    old_no = new_no = 0
    seen_plus = False
    gitlink = False
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            if hunk and path is not None and not gitlink:
                yield path, hunk
            hunk = []
            path = old_path = None
            seen_plus = False
            gitlink = False
            continue
        if not seen_plus and not line.startswith("@@"):
            if _GITLINK_META.match(line):
                gitlink = True         # commit pointer, not text: skip hunks
            elif line.startswith("--- "):
                p = line[4:].removesuffix("\t")
                old_path = p[2:] if p.startswith("a/") else p
            elif line.startswith("+++ "):
                p = line[4:].removesuffix("\t")
                newp = p[2:] if p.startswith("b/") else p
                path = old_path if newp == "/dev/null" else newp
                seen_plus = True
            continue                    # index/new-file-mode/binary metadata
        seen_plus = True
        if line.startswith("@@"):
            if hunk and path is not None and not gitlink:
                yield path, hunk
            hunk = []
            m = re.search(r"-(\d+)(?:,\d+)? \+(\d+)", line)
            old_no = int(m.group(1)) if m else 0
            new_no = int(m.group(2)) if m else 0
        elif line.startswith("\\"):
            continue                    # "\ No newline at end of file"
        elif line.startswith("+"):
            hunk.append(("+", new_no, line[1:]))
            new_no += 1
        elif line.startswith("-"):
            hunk.append(("-", old_no, line[1:]))
            old_no += 1
        else:
            hunk.append((" ", new_no, line[1:]))
            old_no += 1
            new_no += 1
    if hunk and path is not None and not gitlink:
        yield path, hunk


def _gitlink_update_count(diff: str) -> int:
    """Submodule pointer updates in the diff (gitlink blocks, mode 160000)."""
    return sum(any(_GITLINK_META.match(ln) for ln in b.splitlines())
               for b in diff.split("diff --git ")[1:])


def _rename_update_count(diff: str) -> int:
    """File moves in the diff (blocks carrying a `rename from` header).

    Only meaningful in the zero-text-lines case: a rename WITH edits carries
    hunks and is judged line-by-line, so the caller only reaches here when
    every rename is a 100%-similarity move - a real range with nothing
    textual to judge, same as a gitlink pin bump.
    """
    return sum(any(ln.startswith("rename from ") for ln in b.splitlines())
               for b in diff.split("diff --git ")[1:])


def _added_lines(diff: str):
    """Yield (path, new_lineno, text) for added lines, hunk-accurate."""
    for path, hunk in _diff_hunks(diff):
        for kind, lineno, text in hunk:
            if kind == "+":
                yield path, lineno, text


def _removed_lines(diff: str):
    """Yield (path, old_lineno, text) for removed lines, hunk-accurate."""
    for path, hunk in _diff_hunks(diff):
        for kind, lineno, text in hunk:
            if kind == "-":
                yield path, lineno, text


def _replacement_blocks(hunk):
    """Yield ``(removed_lines, added_lines)`` for each ALIGNED replacement.

    A substitution flip can only exist where a line was actually replaced by a
    line. Two things are therefore required before two lines may be compared:

    1. They must sit in the same hunk. A pure insertion replaces nothing, so
       pairing it against lines a later hunk removed invents replacements
       (measured: a 15-line comment block above one edited line produced three
       false findings at scripts/check_charset.py:149,151,152).
    2. They must be ALIGNED to each other. Within one change block git emits
       every removal then every addition, so a rewritten function is a single
       run of N removals and M additions; pairing those by index drifts as
       soon as N != M and compares unrelated lines (measured on
       scripts/check_corruption.py itself: ``elif line.startswith("@@@"):``
       was paired with ``path = old_path = None``).

    The alignment is a line-level SequenceMatcher over the hunk's two sides.
    Only a ``replace`` opcode whose sides have EQUAL length is paired, because
    a character substitution replaces k lines with k lines in place. A
    same-length pair is compared index-wise inside that block and nowhere
    else.

    Named limit: an in-place substitution buried inside a block whose line
    counts differ is NOT compared, and so is not reported. That is a deliberate
    false-negative for the false-positive this gate shipped; whole-file
    rewrites remain covered by the mass-rewrite rule in scan_diff. The caller
    also skips flip pairing for whole-file rewrites outright (scan_diff): a
    rewrite asserts no line correspondence at all, so its equal-size
    alignment blocks pair unrelated lines (measured 2026-10-27 on the
    invites.ts barrel split — a deleted 'This replaces the Phase-1
    FIXTURE_INVITES map…' comment paired with an added 'Every public name
    this module historically exported…' comment: 78% "changed", length
    within 3%, called a substitution flip). Those files are judged by the
    mass-rewrite rule alone.
    """
    rems = [text for kind, _ln, text in hunk if kind == "-"]
    adds = [(ln, text) for kind, ln, text in hunk if kind == "+"]
    if not rems or not adds:
        return
    matcher = SequenceMatcher(None, rems, [text for _ln, text in adds],
                              autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "replace":
            continue
        if (i2 - i1) != (j2 - j1):
            continue        # unequal sizes: no correspondence to assert
        yield rems[i1:i2], adds[j1:j2]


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


def scan_diff(diff: str, allow, max_report: int,
              strict_mass_rewrite: bool = False,
              exact_review: dict | None = None, reviews=None) -> int:
    """Judge a committed/staged diff: substitution flips, rewrites, bulk.

    ``allow`` maps a path to a corruption_allow.AllowEntry. A line-scoped
    entry permits a substitution flip ONLY on the exact post-image line whose
    digest it pins, and only when that line carries a digest; a whole-file
    entry permits a generated file's mass rewrite. Nothing else is exempt:
    an allowlisted path is still content-scanned, its non-digest flips still
    fail, and a rewrite its line scope does not fully cover is counted like
    any other rewrite (warning by default, fatal under
    --strict-mass-rewrite, fatal at BULK_MUTATION_FILES).
    """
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
    allowed_rotations = 0
    covered_rewrites = 0
    generated_rewrites = 0
    generated_rotations = 0

    # Flip detection: pair removed/added lines ONLY inside the contiguous -/+
    # run git reports, in order; a same-length line with a high character-level
    # difference is a substitution flip. A run is scoped to a hunk, because a
    # pure insertion replaces nothing and must not be paired with anything.
    rem_by_file: dict[str, int] = defaultdict(int)
    add_by_file: dict[str, int] = defaultdict(int)
    add_lines_by_file: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for p, _ln, _t in removed:
        rem_by_file[p] += 1
    for p, ln, t in added:
        add_by_file[p] += 1
        add_lines_by_file[p].append((ln, t))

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
        # The allowlist is the control data every judgement here reads. A
        # re-pin rotates the exact digests a disposition pins, so judging its
        # own rotating lines as substitution flips makes the control fail on
        # its own maintenance. It is still content-scanned in full-tree mode;
        # a non-digest edit there is caught by the content scan, and any such
        # change is reviewed like every other control edit.
        if path == ".guardrails/corruption-allowlist.json":
            continue
        if path in rewrite_paths:
            continue
        entry = allow.get(path)
        if entry is not None and entry.whole_file:
            # A declared generated file has no line correspondence: its
            # generator rewrites every byte, so a digest-shaped substitution is
            # a rotation, not corruption. The mass-rewrite rule below reads the
            # same row; content is still scanned in full-tree mode.
            generated_rotations += 1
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
                # whose digest moved is an updated checksum, not a data flip -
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
                    # A line-scoped disposition permits exactly this rotation:
                    # the post-image line must carry a digest and hash to the
                    # pinned bytes. Any other line in the same file still
                    # fails this rule (fw-corruption-01's missing control).
                    if entry is not None and entry.allows_line(ln, new):
                        allowed_rotations += 1
                        continue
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
        # A whole-file rewrite: many added AND many removed lines at once.
        if (add_by_file[path] < MASS_REWRITE_MIN_LINES
                or rem_by_file[path] < MASS_REWRITE_MIN_LINES):
            continue
        entry = allow.get(path)
        if entry is not None and entry.whole_file:
            # A generator rewrites every byte; the row names the generator and
            # reasons about it, so this is a declared write, not a mutation.
            generated_rewrites += 1
            continue
        if entry is not None and entry.covers_rewrite(add_lines_by_file[path]):
            # Every added line is pinned: the writer declared the whole
            # post-image, so the rewrite shape carries no unexplained byte.
            covered_rewrites += 1
            continue
        # An allowlisted path is NOT skipped here: a line-scoped row that does
        # not cover the rewrite leaves it counted like any other file.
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
    detail = (f"{len(added)} added / {len(removed)} removed line(s), "
              f"{bulk_files} whole-file rewrite(s) warned")
    if allowed_rotations:
        detail += f", {allowed_rotations} line-scoped digest rotation(s) allowed"
    if covered_rewrites:
        detail += f", {covered_rewrites} fully line-pinned rewrite(s)"
    if generated_rewrites:
        detail += f", {generated_rewrites} generated-file rewrite(s)"
    if generated_rotations:
        detail += f", {generated_rotations} generated-file hunk(s) exempt"
    print(f"check-corruption: OK - diff scan clean ({detail}"
          + (f", {skipped} gitlink pin update(s) skipped" if skipped else "")
          + ")")
    return EXIT_OK

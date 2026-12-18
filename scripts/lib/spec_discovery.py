#!/usr/bin/env python3
"""Shared openspec coverage discovery — the single implementation the
traceability gate and the gap scanner both import (SGA-05: the two gates
must never report different coverage numbers for the same tree).

Discovers requirement IDs across both standard OpenSpec layouts:
  openspec/specs/<capability>/spec.md          (published specs)
  openspec/changes/<change>/specs/**/*.md      (change packages, archive/ skipped)
and the source markers that cover them (`// spec:` / `# spec:` comment lines).

DRAFT EXCLUSION (SGA-02): a requirement block whose text carries a
`<!-- draft: unreviewed -->` marker is excluded from discovery entirely —
generated drafts cannot inflate the coverage numbers that judge them.
`find_spec_files`/raw text readers still see the file; only the ID map is
filtered. Reviewing a draft means deleting the marker, which admits it.
"""
# spec: sga-05, rule-marker-01, spec-fmt-01, spec-fmt-06
import re
from pathlib import Path

# ID shape is case-preserving: `add-gitlab-forge-support` writes `GLF-01`,
# everything else writes kebab-case, and the original lowercase-only class
# could read neither the marker nor its `// spec: GLF-01` coverage line — the
# seven requirements were discovered as nothing, so the gate reported 187
# where the tree holds 194. IDs are compared exactly (case-sensitive), so a
# marker must spell the ID the way its spec does.
REQ_ID = re.compile(r"<!--\s*id:\s*([A-Za-z0-9-]+)\s*-->")
DRAFT = re.compile(r"<!--\s*draft:\s*unreviewed\s*-->")
# One marker line may carry several IDs: `// spec: a-01, b-02, c-03`.
# Anchored to the ID shape and comma-separated so a trailing comment
# (`// spec: a-01 -- why`) is not swallowed into the match. `//`
# (C-family, JS), `#` (Python, shell), and `--` (SQL, Lua) comment prefixes
# are accepted — H6 / rule-marker-01: the `//`-only grammar locked Python
# consumers out of blocking mode.
# `.sh` files use the same `# // spec:` shape (see
# scripts/specs-validate-negative-control.sh); the extension list below is
# widened to match the shipped gate surface.
MARKER = re.compile(r"(?://|#|--)\s*spec:[ \t]*([A-Za-z0-9-]+(?:[ \t]*,[ \t]*[A-Za-z0-9-]+)*)")
# The same grammar, applied per line — the file-tracking proof gate records the
# line each marker sits on, so it searches line by line rather than the whole
# text. Identical grammar; only the application differs.
MARKER_LINE = re.compile(r"(?://|#|--)[ \t]*spec:[ \t]*([A-Za-z0-9-]+(?:[ \t]*,[ \t]*[A-Za-z0-9-]+)*)")
ID = re.compile(r"[A-Za-z0-9-]+")
# `.gd` joined the set for the gap-scanner work (SGA-07 acceptance 4): game
# repos mark coverage in GDScript source, and a marker the discovery cannot
# read is an uncovered requirement forever. No .gd file exists in this repo
# and MergeKingdom has no markers yet, so no existing number shifts.
SCAN_EXTS = {".rs", ".py", ".mjs", ".js", ".ts", ".tsx", ".sh", ".zig", ".gd", ".sql", ".lua", ".go"}
# `.claude` holds agent tooling and, in a developer checkout, the untracked
# agent worktrees (`.claude/worktrees/<agent>/...`) -- full copies of the tree.
# Walking them binds a requirement to every copy and multiplies the marker
# count; a ledger built that way carries paths that do not exist in a clean
# clone, so every proven requirement reads as hash drift there (the 1.9.3
# proof-gate repo-red). Agent worktrees are not implementation sources.
SCAN_SKIP = {"target", "node_modules", ".git", "openspec", ".devgate", ".claude"}
YAML_EXTS = {".yml", ".yaml"}
YAML_SOURCE_ROOTS = {
    (".github", "workflows"),
    ("templates", "github-workflows"),
    ("templates", "gitlab-ci"),
}
YAML_EXCLUDED_PARTS = {
    "doc", "docs", "test", "tests", "fixture", "fixtures",
    "example", "examples", "generated", "archive", "archives",
}
YAML_PREAMBLE_MARKER = re.compile(
    r"^#[ \t]*spec:[ \t]*([A-Za-z0-9-]+(?:[ \t]*,[ \t]*[A-Za-z0-9-]+)*)"
    r"(?=$|[ \t])"
)


def find_spec_files(root: Path) -> list[Path]:
    """All spec files in the standard OpenSpec layouts (SGA-05).

    openspec/specs/<capability>/spec.md plus openspec/changes/<change>/specs/**/*.md,
    skipping archived changes (their requirements already live, or are being
    moved, under openspec/specs/). The docs/openspec/ layout (radicalopenmcp-
    platform's docs-tree OpenSpec) is discovered the same way: named
    docs/openspec/specs/<capability>/spec.md plus flat
    docs/openspec/specs/<file>.md packages (capability = file stem).
    """
    files = sorted((root / "openspec" / "specs").glob("*/spec.md"))
    changes = root / "openspec" / "changes"
    if changes.is_dir():
        for spec in sorted(changes.glob("*/specs/**/*.md")):
            if "archive" not in spec.relative_to(changes).parts:
                files.append(spec)
    docs_specs = root / "docs" / "openspec" / "specs"
    if docs_specs.is_dir():
        files.extend(sorted(docs_specs.glob("*/spec.md")))
        files.extend(sorted(docs_specs.glob("*.md")))
    return files


def _capability_of(spec: Path) -> str:
    # specs/<cap>/spec.md -> capability dir; flat change specs/<file>.md
    # -> file stem (DevGate's own change packages use that flat layout).
    return spec.parent.name if spec.name == "spec.md" else spec.stem


_CODE_SPAN = re.compile(r"`+[^`]*`+")


def _mask_code_spans(text: str) -> str:
    """Blank out code-span content (offsets preserved) so a marker QUOTED in
    prose — a scenario's GIVEN example inside backticks — is not parsed as a
    requirement marker. The mask is for discovery only: block text is sliced
    from the ORIGINAL text, so the quoted marker stays readable prose."""
    out = list(text)
    for m in _CODE_SPAN.finditer(text):
        for i in range(m.start(), m.end()):
            if out[i] != "\n":
                out[i] = " "
    return "".join(out)


def _requirement_blocks(text: str) -> list[tuple[str, str]]:
    """(id, block_text) per REQ_ID marker; a block runs to the next marker.
    A marker quoted inside a code span (a scenario's example) is not a
    marker — the discovery reads the marker LINES, not the prose quotes."""
    masked = _mask_code_spans(text)
    marks = list(REQ_ID.finditer(masked))
    return [(m.group(1), text[m.start():marks[i + 1].start() if i + 1 < len(marks) else len(text)])
            for i, m in enumerate(marks)]


def collect_requirements(root: Path) -> dict:
    """capability -> {req_id: spec_path}, across both OpenSpec layouts.

    Requirements whose block carries `<!-- draft: unreviewed -->` are not
    counted (SGA-02). Returns the same shape spec_traceability has always
    produced for non-draft trees.
    """
    out = {}
    drafts = 0
    for spec in find_spec_files(root):
        capability = _capability_of(spec)
        ids = _requirement_blocks(spec.read_text(encoding="utf-8"))
        out.setdefault(capability, {})
        for rid, block in ids:
            if DRAFT.search(block):
                drafts += 1
                continue
            out[capability][rid] = spec
    collect_requirements.draft_count = drafts
    return out


def _yaml_preamble_markers(text: str) -> set[str]:
    """Find file-level markers before the first YAML content line.

    This intentionally does not try to tokenize YAML. The reviewed workflow
    markers are comments in the leading preamble; after YAML content begins,
    marker-shaped lines belong to YAML scalar values and must not count.
    """
    markers = set()
    for index, line in enumerate(text.split("\n")):
        if index == 0:
            line = line.removeprefix("\ufeff")
        if not line.strip(" \t"):
            continue
        if line.lstrip(" \t").startswith("#"):
            # Only an unindented, standalone top-level comment can annotate
            # the file. Indented comments remain part of the preamble but do
            # not provide coverage.
            if not line.startswith((" ", "\t")):
                match = YAML_PREAMBLE_MARKER.match(line)
                if match:
                    markers.update(ID.findall(match.group(1)))
            continue
        break
    return markers


def _is_owned_yaml_source(root: Path, path: Path) -> bool:
    if path.is_symlink() or path.suffix.lower() not in YAML_EXTS:
        return False
    try:
        relative = path.relative_to(root)
    except ValueError:
        return False
    if any(part in SCAN_SKIP for part in relative.parts):
        return False
    parts = relative.parts
    if any(part.lower() in YAML_EXCLUDED_PARTS for part in parts):
        return False
    return any(parts[:len(source_root)] == source_root
               and len(parts) > len(source_root)
               for source_root in YAML_SOURCE_ROOTS)


def collect_markers(root: Path) -> set:
    markers = set()
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if path.suffix.lower() in YAML_EXTS:
            if not _is_owned_yaml_source(root, path):
                continue
            try:
                markers.update(_yaml_preamble_markers(path.read_text(encoding="utf-8")))
            except (OSError, UnicodeError):
                continue
            continue
        if path.suffix not in SCAN_EXTS:
            continue
        # Skip by the path RELATIVE to the root. An absolute path carries the
        # root's own ancestors, and a framework checked out as `.devgate/`
        # sits under its own skip list — every file would be skipped.
        if any(part in SCAN_SKIP for part in relative.parts):
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        for group in MARKER.findall(text):
            markers.update(ID.findall(group))
    return markers


def collect_marker_files(root: Path) -> dict:
    """req_id -> sorted [(relpath, lineno), ...] of the source markers carrying it.

    The SAME discovery scan as collect_markers — the same extensions, the same
    SCAN_SKIP, the same YAML preamble contract — but tracking the file and line
    each marker sits on. The sha256 proof gate (openspec_proof_gate.py) hashes
    exactly these files, so the proof and the traceability gate can never
    disagree about what covers a requirement (SGA-05: one discovery, two
    consumers). Additive: collect_markers is unchanged.
    """
    result: dict = {}

    def add(rid, rel, lineno):
        result.setdefault(rid, []).append((rel, lineno))

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if path.suffix.lower() in YAML_EXTS:
            if not _is_owned_yaml_source(root, path):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            for index, line in enumerate(text.split("\n")):
                if index == 0:
                    line = line.removeprefix("\ufeff")
                if not line.strip(" \t"):
                    continue
                if line.lstrip(" \t").startswith("#"):
                    if not line.startswith((" ", "\t")):
                        match = YAML_PREAMBLE_MARKER.match(line)
                        if match:
                            for rid in ID.findall(match.group(1)):
                                add(rid, rel, index + 1)
                    continue
                break
            continue
        if path.suffix not in SCAN_EXTS:
            continue
        # Relative parts only — see collect_markers (a root named `.devgate`
        # must not skip its own tree via an ancestor path component).
        if any(part in SCAN_SKIP for part in path.relative_to(root).parts):
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.split("\n"), 1):
            match = MARKER_LINE.search(line)
            if match:
                for rid in ID.findall(match.group(1)):
                    add(rid, rel, lineno)
    for rid in result:
        result[rid].sort()
    return result

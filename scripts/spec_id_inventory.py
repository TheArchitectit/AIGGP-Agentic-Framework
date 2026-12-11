"""Compare canonical requirement headings with the pinned OpenSpec CLI inventory."""
# spec: spec-fmt-05
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.spec_discovery import DRAFT, _requirement_blocks
ID_LINE = re.compile(r"^\s*<!--\s*id:\s*(.*?)\s*-->\s*$")
ID_DIRECTIVE = re.compile(r"<!--\s*id:", re.I)
HEADING = re.compile(r"^### Requirement:\s*(.+?)\s*$", re.M)
SUPPORTED_ID = re.compile(r"[A-Za-z0-9-]+\Z")
UNSUPPORTED_ID = {"...", "…"}


def canonical_inventory(root: Path) -> tuple[dict[str, list[str]], dict[str, list[str]], list[str]]:
    """Return capability -> headings, capability -> ids, and actionable
    local format errors."""
    headings: dict[str, list[str]] = {}
    ids_by_cap: dict[str, list[str]] = {}
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    for path in sorted((root / "openspec/specs").glob("*/spec.md")):
        capability = path.parent.name
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        entries = list(HEADING.finditer(text))
        headings[capability] = [m.group(1) for m in entries]
        assigned_lines: set[int] = set()
        local_ids: list[str] = []
        for i, match in enumerate(entries):
            label = f"{capability}: {match.group(1)}"
            end = entries[i + 1].start() if i + 1 < len(entries) else len(text)
            requirement_text = text[match.end():end]
            heading_line = text.count("\n", 0, match.start())
            marker_line = heading_line + 1
            while marker_line < len(lines) and not lines[marker_line].strip():
                marker_line += 1
            raw_marker = lines[marker_line] if marker_line < len(lines) else ""
            marker = ID_LINE.fullmatch(raw_marker)
            if not marker:
                if ID_DIRECTIVE.search(raw_marker):
                    assigned_lines.add(marker_line)
                    detail = "unclosed" if "-->" not in raw_marker else "malformed"
                    errors.append(f"{label}: {detail} ID marker immediately below the requirement heading")
                else:
                    errors.append(f"{label}: missing ID marker immediately below the requirement heading")
                continue
            assigned_lines.add(marker_line)
            rid = marker.group(1).strip()
            if not SUPPORTED_ID.fullmatch(rid) or rid in UNSUPPORTED_ID:
                errors.append(f"{label}: malformed or unsupported ID marker {rid!r}")
                continue
            if rid in seen_ids:
                errors.append(f"{label}: duplicate ID {rid!r} (also {seen_ids[rid]})")
            seen_ids[rid] = label
            if not DRAFT.search(requirement_text):
                local_ids.append(rid)
        in_fence = False
        for line_number, line in enumerate(lines):
            if re.match(r"^\s*(```|~~~)", line):
                in_fence = not in_fence
                continue
            if (not in_fence and line_number not in assigned_lines
                    and line.lstrip().startswith("<!--") and ID_DIRECTIVE.search(line)):
                if "-->" not in line:
                    errors.append(f"{capability}: unclosed extra ID marker outside a requirement heading")
                elif ID_LINE.fullmatch(line):
                    errors.append(f"{capability}: extra ID marker outside a requirement heading")
                else:
                    errors.append(f"{capability}: malformed extra ID marker outside a requirement heading")
        shared_ids = [rid for rid, block in _requirement_blocks(text) if not DRAFT.search(block)]
        if shared_ids != local_ids:
            errors.append(
                f"{capability}: shared parser IDs {shared_ids!r} differ from heading IDs {local_ids!r}"
            )
        ids_by_cap[capability] = local_ids
    return headings, ids_by_cap, errors


def cli_identity(req: dict) -> str | None:
    """The CLI requirement's identity — the axis the CLI shape carries.

    The pinned CLI's `name` key when it has one; else the id marker the
    hub convention pins directly under the requirement heading — the CLI
    `text` starts at that marker (this file's own local rule, spec-fmt-05).
    A requirement carrying neither is a rejection, never a silent skip:
    the old `req["name"]` KeyError'd the whole gate on the hub's shape
    (openspec 1.13+: requirements carry text+scenarios, no name) —
    exit 2 "ERROR: 'name'", a gate that only worked in one CLI shape (G8).
    """
    name = req.get("name")
    if isinstance(name, str) and name.strip():
        return name.strip()
    text = req.get("text") or ""
    lines = text.splitlines()
    if lines:
        m = ID_LINE.fullmatch(lines[0].strip())
        if m:
            return m.group(1).strip()
    return None


def cli_inventory(executable: str = "openspec") -> tuple[dict[str, list[str]], list[str]]:
    """Read canonical requirement names/counts through OpenSpec CLI JSON."""
    def run(*args: str) -> dict:
        result = subprocess.run([executable, *args], cwd=ROOT, capture_output=True,
                                text=True, check=False)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip())
        return json.loads(result.stdout)

    listed = run("list", "--specs", "--json")["specs"]
    inventory: dict[str, list[str]] = {}
    errors: list[str] = []
    for spec in listed:
        capability = spec["id"]
        detail = run("show", capability, "--type", "spec", "--json")
        names = []
        for req in detail["requirements"]:
            ident = cli_identity(req)
            if ident is None:
                raise RuntimeError(
                    f"{capability}: a CLI requirement carries neither a name "
                    f"nor an id marker at the start of its text — an unknown "
                    f"shape, not an empty one")
            names.append(ident)
        if detail["requirementCount"] != len(names) or spec["requirementCount"] != len(names):
            errors.append(f"{capability}: CLI count disagrees with returned requirements")
        inventory[capability] = names
    return inventory, errors


def cli_axis(cli: dict[str, list[str]]) -> str:
    """The comparison axis the CLI names carry: 'id' when every name is
    id-shaped (the hub's text-derived markers), 'name' otherwise (the
    heading-bearing shape). The axes never mix — a heading carries spaces
    and SHALLs, an id does not."""
    for names in cli.values():
        for name in names:
            if not SUPPORTED_ID.fullmatch(name):
                return "name"
    return "id"


def validate(local: dict[str, list[str]], cli: dict[str, list[str]], errors: list[str]) -> list[str]:
    failures = list(errors)
    for capability in sorted(set(local) | set(cli)):
        ours, theirs = local.get(capability, []), cli.get(capability, [])
        if ours != theirs:
            failures.append(f"{capability}: CLI headings {theirs!r} differ from marker inventory {ours!r}")
    return failures


def validate_ids(local_ids: dict[str, list[str]], cli: dict[str, list[str]],
                 errors: list[str]) -> list[str]:
    """The id-axis comparison: same capabilities, same requirement ids,
    in order (the local ids exclude drafts; the CLI's text carries every
    id marker — a draft in the tree would surface as a mismatch, which is
    the honest reading of the two surfaces)."""
    failures = list(errors)
    for capability in sorted(set(local_ids) | set(cli)):
        ours, theirs = local_ids.get(capability, []), cli.get(capability, [])
        if ours != theirs:
            failures.append(f"{capability}: CLI requirement ids {theirs!r} differ from marker inventory {ours!r}")
    return failures


def main() -> int:
    executable = sys.argv[1] if len(sys.argv) > 1 else "openspec"
    try:
        local, local_ids, errors = canonical_inventory(ROOT)
        cli, cli_errors = cli_inventory(executable)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f"spec ID inventory: ERROR: {exc}", file=sys.stderr)
        return 2
    axis = cli_axis(cli)
    if axis == "id":
        failures = validate_ids(local_ids, cli, errors + cli_errors)
    else:
        failures = validate(local, cli, errors + cli_errors)
    if failures:
        print("spec ID inventory: FAILED")
        for failure in failures:
            print(f"- {failure}")
        return 1
    total = sum(map(len, local.values()))
    print(f"spec ID inventory: PASS ({len(local)} capabilities, {total} requirements)")
    return 0


if __name__ == "__main__":
    import gate_report
    raise SystemExit(gate_report.finish("spec-id-inventory", main(), standard=[__file__]))

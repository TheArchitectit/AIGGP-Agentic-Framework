# // spec: spec-fmt-05
"""The requirement identity inventory's behavioral controls (spec-fmt-05).

Every canonical `### Requirement:` heading carries exactly one valid,
unique ID marker; the inventory comparison rejects missing, malformed,
duplicate or extra identities and preserves the valid ones through repair.
The real function (`scripts/spec_id_inventory.py::canonical_inventory`)
runs against synthetic spec trees in tmp — the same parser CI compares
against the pinned CLI inventory.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from spec_id_inventory import canonical_inventory  # noqa: E402

SPEC = """# demo Specification

## Purpose
The demo capability.

## Requirements

### Requirement: The good one
<!-- id: demo-01 -->
The good requirement SHALL demo.

### Requirement: The missing one
The requirement with no identity at all SHALL be reported.

### Requirement: The placeholder one
<!-- id: ... -->
The requirement whose marker is a placeholder SHALL be reported.

### Requirement: The duplicate one
<!-- id: demo-01 -->
The requirement reusing a sealed identity SHALL be reported.
"""

REPAIRED = """# demo Specification

## Purpose
The demo capability.

## Requirements

### Requirement: The good one
<!-- id: demo-01 -->
The good requirement SHALL demo.

### Requirement: The missing one
<!-- id: demo-02 -->
The requirement with no identity at all SHALL be reported.

### Requirement: The placeholder one
<!-- id: demo-03 -->
The requirement whose marker is a placeholder SHALL be reported.

### Requirement: The duplicate one
<!-- id: demo-04 -->
The requirement reusing a sealed identity SHALL be reported.
"""


def _tree(tmp: Path, spec: str) -> Path:
    root = tmp / "repo"
    d = root / "openspec" / "specs" / "demo"
    d.mkdir(parents=True)
    (d / "spec.md").write_text(spec, encoding="utf-8")
    return root


def test_spec_fmt_05_missing_or_malformed_identity_is_reported(tmp_path):
    """Scenario: missing or malformed identity.

    A heading with no marker, a heading whose marker is the unsupported
    placeholder, and a heading reusing a sealed identity: the inventory
    reports the capability AND the heading for each, and the valid identity
    survives the report untouched.
    """
    root = _tree(tmp_path, SPEC)
    headings, ids_by_cap, errors = canonical_inventory(root)
    assert headings["demo"] == ["The good one", "The missing one",
                                "The placeholder one", "The duplicate one"], \
        headings
    joined = "\n".join(errors)
    assert "demo: The missing one: missing ID marker" in joined, errors
    assert "demo: The placeholder one: malformed or unsupported ID" in joined, \
        errors
    assert "demo: The duplicate one: duplicate ID 'demo-01'" in joined, errors
    # The valid identity is preserved through the report.
    assert "demo-01" in ids_by_cap["demo"], ids_by_cap


def test_spec_fmt_05_valid_identity_is_preserved_through_repair(tmp_path):
    """Scenario: valid identity is preserved.

    The missing identities are repaired after the reference search: every
    existing valid ID remains unchanged (demo-01 is still demo-01, on the
    same heading), each repaired heading receives exactly one unique ID,
    and the inventory reports no errors — the repair changed nothing the
    references could not follow.
    """
    root = _tree(tmp_path, SPEC)
    _, ids_before, errors_before = canonical_inventory(root)
    assert errors_before, "the broken tree must report first"

    (root / "openspec" / "specs" / "demo" / "spec.md").write_text(
        REPAIRED, encoding="utf-8")
    headings, ids_by_cap, errors = canonical_inventory(root)
    assert errors == [], errors
    assert "demo-01" in ids_by_cap["demo"], ids_by_cap
    assert len(set(ids_by_cap["demo"])) == len(ids_by_cap["demo"]), \
        ids_by_cap
    # The preserved identity: demo-01 still names the SAME heading.
    text = (root / "openspec" / "specs" / "demo" / "spec.md").read_text(
        encoding="utf-8")
    idx = text.index("<!-- id: demo-01 -->")
    assert "### Requirement: The good one" in text[:idx], text[:idx][-80:]
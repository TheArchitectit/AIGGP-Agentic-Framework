"""The audit's binding-honesty controls (2026-12-11).

Two dishonest bindings the fleet shipped and the audit could not see:

1. a cell naming THIRD-PARTY code as its verification — OAP's cells named
   zod/goober under `web/node_modules/.pnpm` and the detector counted 2,044
   "tests" for a Go requirement;
2. a cell naming a carrier that collects tests but never mentions the
   requirement — the file exists, tests are collected, nothing is proven.

Each control builds a fixture tree, runs the REAL CLI (`--json`), and
asserts the finding kind. The third case is the negative control: a carrier
that cites the requirement must not be flagged.
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
AUDIT = REPO / "scripts" / "implementation_audit.py"


def spec(cap: str, rid: str, impl: str, ver: str) -> str:
    return f"""# {cap}

## Requirements

### Requirement: The {rid} behaviour
<!-- id: {rid} -->
#### Scenario: it holds
- **WHEN** the control runs
- **THEN** the outcome is asserted

| Requirement | State | Implementation | Verification |
| --- | --- | --- | --- |
| `{rid}` (The {rid} behaviour) | **EXERCISED** | `{impl}` | `{ver}` |
"""


def run(root: Path) -> dict:
    out = root / "audit.json"
    subprocess.run([sys.executable, str(AUDIT), "--root", str(root), "--json", str(out)],
                   capture_output=True, text=True, check=False)
    return json.loads(out.read_text())


def _disk(rel: str) -> str:
    """The path a cell's pointer names, without its `:line` suffix."""
    import re
    return re.sub(r":\d+(?:-\d+)?$", "", rel)


def build(tmp: Path, cap: str, rid: str, impl: str, ver: str, ver_body: str) -> None:
    (tmp / "openspec" / "specs" / cap).mkdir(parents=True, exist_ok=True)
    (tmp / "openspec" / "specs" / cap / "spec.md").write_text(spec(cap, rid, impl, ver))
    impl_path, ver_path = _disk(impl), _disk(ver)
    (tmp / impl_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp / impl_path).write_text("# the implementation\n")
    (tmp / ver_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp / ver_path).write_text(ver_body)


def kinds(doc: dict, rid: str) -> set[str]:
    return {f["kind"] for f in doc["findings"] if f["req"] == rid}


def test_third_party_verification_is_not_a_binding(tmp_path: Path) -> None:
    build(tmp_path, "cap", "r1", "src/a.py", "web/node_modules/p.test.js",
          "def test_x():\n    assert True\n")
    assert "TEST-MISSING" in kinds(run(tmp_path), "r1")


def test_uncited_carrier_is_reported(tmp_path: Path) -> None:
    build(tmp_path, "cap", "r2", "src/a.py", "tests/collective.py",
          "def test_y():\n    assert True\n")
    assert "UNCITED-BINDING" in kinds(run(tmp_path), "r2")


def test_file_line_pointer_resolves(tmp_path: Path) -> None:
    """A cell may cite `file.rs:664` — the line is evidence, not the path.

    Before 2026-12-12 the suffix was treated as part of the filename, so a
    correctly cited pointer read as IMPL-MISSING/TEST-MISSING. 340 cells
    across the fleet cite file:line.
    """
    build(tmp_path, "cap", "r4", "src/a.py:12", "tests/own.py:7",
          "# spec: r4\ndef test_z():\n    assert True\n")
    k = kinds(run(tmp_path), "r4")
    assert "IMPL-MISSING" not in k and "TEST-MISSING" not in k


def test_cited_carrier_is_not_flagged(tmp_path: Path) -> None:
    build(tmp_path, "cap", "r3", "src/a.py", "tests/own.py",
          "# spec: r3\ndef test_z():\n    assert True\n")
    k = kinds(run(tmp_path), "r3")
    assert "UNCITED-BINDING" not in k and "TEST-MISSING" not in k

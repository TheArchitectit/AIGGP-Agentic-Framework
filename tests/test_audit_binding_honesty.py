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

2026-12-12 (audit-impl-04/05): the UNCITED message names EVERY carrier, and
the pytest collection is cached per file - a second requirement naming the
same file must not spawn a second collection.
"""
# spec: audit-impl-04, audit-impl-05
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


def test_a_prefix_collision_is_not_a_citation(tmp_path: Path) -> None:
    """`coh-ev-012345` must not satisfy `coh-ev-01` (2026-12-13 audit).

    The matcher was `rid in text`, so a longer id — or an unrelated id sharing
    a prefix (`mon-tc-03` vs `tc-03`) — counted as a binding. Three hub
    requirements were "bound" this way.
    """
    build(tmp_path, "cap", "coh-ev-01", "src/a.py", "tests/own.py",
          "# spec: coh-ev-012345\ndef test_z():\n    assert True\n")
    assert "UNCITED-BINDING" in kinds(run(tmp_path), "coh-ev-01")


def test_an_unrelated_id_sharing_a_tail_is_not_a_citation(tmp_path: Path) -> None:
    build(tmp_path, "cap", "tc-03", "src/a.py", "tests/own.py",
          "# spec: mon-tc-03\ndef test_z():\n    assert True\n")
    assert "UNCITED-BINDING" in kinds(run(tmp_path), "tc-03")


def test_cited_carrier_is_not_flagged(tmp_path: Path) -> None:
    build(tmp_path, "cap", "r3", "src/a.py", "tests/own.py",
          "# spec: r3\ndef test_z():\n    assert True\n")
    k = kinds(run(tmp_path), "r3")
    assert "UNCITED-BINDING" not in k and "TEST-MISSING" not in k


# --- audit-impl-04: the finding names EVERY uncited file -------------------

def test_every_uncited_carrier_is_named(tmp_path: Path) -> None:
    """A cell naming four uncited carriers must read as four, not two.

    The pre-2026-12-12 message printed `uncited[:2]`, so a reader could not
    tell the whole binding from the part — the audit under-reported the very
    work it asked for.
    """
    ver = "`tests/a.py`, `tests/b.py`, `tests/c.py`, `tests/d.py`"
    (tmp_path / "openspec" / "specs" / "cap").mkdir(parents=True)
    (tmp_path / "openspec" / "specs" / "cap" / "spec.md").write_text(
        spec("cap", "r5", "src/a.py", ver))
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("# the implementation\n")
    for name in ("a", "b", "c", "d"):
        p = tmp_path / "tests" / f"{name}.py"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"def test_{name}():\n    assert True\n")
    doc = run(tmp_path)
    why = [f["why"] for f in doc["findings"]
           if f["req"] == "r5" and f["kind"] == "UNCITED-BINDING"]
    assert why, doc["findings"]
    for name in ("a", "b", "c", "d"):
        assert f"tests/{name}.py" in why[0], why[0]


# --- audit-impl-05: the per-file collection cache --------------------------

def test_test_collection_is_cached_per_file(tmp_path: Path, monkeypatch) -> None:
    """Two requirements naming one file collect it ONCE.

    The fleet run spawned `pytest --collect-only` per file per requirement;
    the hub's own audit took ~20 minutes because the same carrier was
    collected again for every requirement that named it.
    """
    sys.path.insert(0, str(REPO / "scripts"))
    import implementation_audit as ia  # noqa: E402

    ia.reset_test_cache()
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "one.py").write_text("def test_a():\n    assert True\n")
    (tmp_path / "tests" / "two.py").write_text(
        "def test_b():\n    assert True\n\ndef test_c():\n    assert True\n")

    calls: list[list] = []
    real_run = ia.subprocess.run

    def counting(argv, *a, **k):
        if isinstance(argv, list) and "--collect-only" in argv:
            calls.append(argv)
        return real_run(argv, *a, **k)

    monkeypatch.setattr(ia.subprocess, "run", counting)
    # (count, why_not): why_not is non-empty only when the runner could not
    # evaluate the file (audit-impl-06) — an evaluated file carries "".
    assert ia.tests_in(tmp_path, "tests/one.py") == (1, "")
    assert ia.tests_in(tmp_path, "tests/one.py") == (1, "")
    assert len(calls) == 1, calls
    # a different file is a different collection, and its own count
    assert ia.tests_in(tmp_path, "tests/two.py") == (2, "")
    assert len(calls) == 2, calls


def test_the_cache_never_invents_a_count_for_a_missing_file(tmp_path: Path) -> None:
    sys.path.insert(0, str(REPO / "scripts"))
    import implementation_audit as ia  # noqa: E402

    ia.reset_test_cache()
    # A path the tree lacks is zero (the L2 "not collected here" shape), never
    # a NOT_RUN: the runner was never asked (audit-impl-06).
    assert ia.tests_in(tmp_path, "tests/nope.py") == (0, "")
    assert ia.tests_in(tmp_path, "tests/nope.py") == (0, "")

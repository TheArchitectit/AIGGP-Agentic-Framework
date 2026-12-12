"""The regeneration's discovery control (spec-state-14, 2026-12-12).

`regenerate_openspec.py --root <repo>` is the one ceremony command every repo
in the fleet runs after spec work. It decided whether the tree had a spec
universe to regenerate by globbing `root/openspec/**/spec.md` — so a docs-tree
repo (specs under `docs/openspec/specs/`, the radicalopenmcpplatform layout)
evaluated nothing and read NOT_RUN at exit 3 while carrying a full spec tree.
NOT_RUN is the honest verdict for an empty scan; the defect was that the scan
was the wrong scan.

The fix routes the discovery through the shipped
`scripts/lib/spec_discovery.py::find_spec_files`, the same discovery the
traceability, proof and state gates read — one discovery, both layouts
(SGA-05). This control fails if the tool reverts to a single-layout glob.
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import regenerate_openspec as regen  # noqa: E402

# spec: spec-state-14
SPEC = """# {cap} Specification

## Purpose
A control fixture.

## Requirements

### Requirement: The {rid} behaviour
<!-- id: {rid} -->
#### Scenario: it holds
- **WHEN** the control runs
- **THEN** the outcome is asserted
"""


def run_cli(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(REPO / "scripts" / "regenerate_openspec.py"),
         "--root", str(root), "--check"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(root))


def docs_tree(tmp_path: Path) -> Path:
    """The docs-tree layout only — no `openspec/` directory at all."""
    cap = tmp_path / "docs" / "openspec" / "specs" / "cap"
    cap.mkdir(parents=True)
    (cap / "spec.md").write_text(SPEC.format(cap="cap", rid="doc-req-01"),
                                 encoding="utf-8")
    return tmp_path


def test_a_docs_tree_repo_is_discovered(tmp_path: Path) -> None:
    root = docs_tree(tmp_path)
    found = regen.discover_specs(root)
    assert found == [root / "docs" / "openspec" / "specs" / "cap" / "spec.md"]


def test_the_cli_does_not_read_not_run_on_a_docs_tree(tmp_path: Path) -> None:
    # The defect: this exit code was 3 ("nothing scanned") for a tree with a
    # published spec. The proof/index checks below it may still fail (the
    # fixture is not a bound tree); what must not happen is the tool refusing
    # to look at the specs at all.
    r = run_cli(docs_tree(tmp_path))
    assert r.returncode != 3, r.stdout + r.stderr
    assert "discovered 1 spec file(s)" in r.stdout, r.stdout + r.stderr
    assert "nothing scanned" not in r.stderr, r.stderr


def test_the_standard_layout_is_still_discovered(tmp_path: Path) -> None:
    cap = tmp_path / "openspec" / "specs" / "cap"
    cap.mkdir(parents=True)
    (cap / "spec.md").write_text(SPEC.format(cap="cap", rid="std-req-01"),
                                 encoding="utf-8")
    assert regen.discover_specs(tmp_path) == [cap / "spec.md"]


def test_an_active_change_delta_is_discovered(tmp_path: Path) -> None:
    delta = tmp_path / "openspec" / "changes" / "a-change" / "specs" / "cap"
    delta.mkdir(parents=True)
    (delta / "spec.md").write_text(SPEC.format(cap="cap", rid="delta-01"),
                                   encoding="utf-8")
    archived = tmp_path / "openspec" / "changes" / "archive" / "old" / "specs"
    archived.mkdir(parents=True)
    (archived / "spec.md").write_text(SPEC.format(cap="cap", rid="old-01"),
                                      encoding="utf-8")
    found = [p.relative_to(tmp_path).as_posix() for p in regen.discover_specs(tmp_path)]
    assert "openspec/changes/a-change/specs/cap/spec.md" in found
    assert not any("archive" in p for p in found), found


def test_an_empty_tree_is_still_not_run(tmp_path: Path) -> None:
    # The honest zero-input verdict is preserved: a tree with no specs in
    # either layout is a failure (exit 3), never a green regeneration.
    r = run_cli(tmp_path)
    assert r.returncode == 3, r.stdout + r.stderr
    assert "nothing scanned" in r.stderr

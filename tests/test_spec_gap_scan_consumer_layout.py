"""Consumer-layout regression: an ancestor directory name in skip_dirs must not
suppress the anchor scan (#76, found 2026-12-12 on a repo under /mnt/data/git)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "lib"))
import spec_gap_scan as g  # noqa: E402


def _make(root: Path) -> None:
    (root / "scanner").mkdir(parents=True, exist_ok=True)
    (root / "scanner" / "telemetry.gd").write_text("extends Node\n", encoding="utf-8")


def test_ancestor_skip_name_does_not_suppress_scan(tmp_path: Path) -> None:
    root = tmp_path / "build" / "consumer"
    _make(root)
    rows = g.build_inventory(root, dirs=("scanner",), exts=(".gd",),
                             skip_dirs=frozenset({"build"}))
    assert rows, "an ancestor named 'build' suppressed every anchor"


def test_nested_skip_dir_still_pruned(tmp_path: Path) -> None:
    root = tmp_path / "consumer"
    _make(root)
    before = g.build_inventory(root, dirs=("scanner",), exts=(".gd",),
                               skip_dirs=frozenset({"build"}))
    (root / "scanner" / "build").mkdir()
    (root / "scanner" / "build" / "gen.gd").write_text("extends Node\n", encoding="utf-8")
    after = g.build_inventory(root, dirs=("scanner",), exts=(".gd",),
                              skip_dirs=frozenset({"build"}))
    assert len(after) == len(before), "nested build/ was not pruned"

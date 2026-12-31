#!/usr/bin/env python3
"""Tests for runner-scratch-sweep.py.

Run: python3 -m pytest scripts/test_runner_scratch_sweep.py
  or: python3 scripts/test_runner_scratch_sweep.py
"""
from __future__ import annotations

import os
import importlib.util
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
TOOL = HERE / "runner-scratch-sweep.py"


def _load():
    spec = importlib.util.spec_from_file_location("runner_scratch_sweep", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _aged(path: Path, minutes: int = 600) -> None:
    """Backdate a directory and its contents by ``minutes``."""
    stamp = time.time() - minutes * 60
    os.utime(path, (stamp, stamp))
    for child in path.rglob("*"):
        os.utime(child, (stamp, stamp))


def _make(roots: dict[str, int]) -> Path:
    """Build a scratch dir: {name: size_bytes}; names decide the class."""
    scratch = Path(tempfile.mkdtemp(prefix="sweep-test-"))
    for name, size in roots.items():
        d = scratch / name
        d.mkdir()
        (d / "payload.bin").write_bytes(b"x" * size)
        _aged(d)
    return scratch


def test_removes_only_the_two_orphan_classes():
    scratch = _make(
        {
            "rustilio-rebuild-target-aaaa": 10,
            "aiggp-gates.AbCdEf": 10,
            "notes-rustilio-rebuild-target-x": 10,  # prefix must anchor at start
            "rustilio-rebuild-target": 10,  # no trailing id: not a mkdtemp name
            "unrelated-dir": 10,
            "rustilio-rebuild-target-BBBB.txt": 0,  # a file, not a directory
        }
    )
    # the ".txt" entry was made a directory by _make; turn it into a file
    txt = scratch / "rustilio-rebuild-target-BBBB.txt"
    shutil_rmtree(txt)
    txt.write_text("not a directory")
    _aged(txt)
    module = _load()
    removed = module.sweep(scratch, min_age_minutes=0, dry_run=False)
    assert removed == 2
    assert not (scratch / "rustilio-rebuild-target-aaaa").exists()
    assert not (scratch / "aiggp-gates.AbCdEf").exists()
    for kept in (
        "notes-rustilio-rebuild-target-x",
        "rustilio-rebuild-target",
        "unrelated-dir",
        "rustilio-rebuild-target-BBBB.txt",
    ):
        assert (scratch / kept).exists(), kept


def test_dry_run_removes_nothing():
    scratch = _make({"rustilio-rebuild-target-cccc": 10})
    module = _load()
    removed = module.sweep(scratch, min_age_minutes=0, dry_run=True)
    assert removed == 0
    assert (scratch / "rustilio-rebuild-target-cccc").exists()


def test_dry_run_sums_eligible_bytes_without_deleting():
    module = _load()
    with tempfile.TemporaryDirectory(prefix="sweep-test-") as root:
        scratch = Path(root)
        sizes = {scratch / "aiggp-gates.abc": 640_000_000,
                 scratch / "rustilio-rebuild-target-def": 1_340_000_000}
        busy = scratch / "aiggp-gates.busy"
        for entry in (*sizes, busy):
            entry.mkdir()
            _aged(entry)
        output = StringIO()
        with (
            patch.object(module, "_live_process_paths", return_value={str(busy.resolve())}),
            patch.object(module, "_size_bytes", side_effect=sizes.__getitem__),
            patch.object(module.shutil, "rmtree") as delete,
            redirect_stdout(output),
        ):
            removed = module.sweep(scratch, min_age_minutes=30, dry_run=True)
        assert removed == 0
        delete.assert_not_called()
        assert all(entry.is_dir() for entry in (*sizes, busy))
        lines = output.getvalue().splitlines()
        assert sum("runner-scratch-sweep: would remove " in line for line in lines) == 2
        assert lines[-1].startswith("runner-scratch-sweep: would free 2.0 GB in 2 directories on ")


def test_symlink_to_directory_is_excluded_from_preview_and_removal(tmp_path, capsys):
    module = _load()
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    target = tmp_path / "outside"
    target.mkdir()
    payload = target / "data"
    payload.write_text("keep me")
    link = scratch / "aiggp-gates.link"
    link.symlink_to(target, target_is_directory=True)
    _aged(target)
    for dry_run, verb in ((True, "would free"), (False, "freed")):
        with patch.object(module, "_size_bytes", wraps=module._size_bytes) as size:
            assert module.sweep(scratch, min_age_minutes=30, dry_run=dry_run) == 0
            size.assert_not_called()
        output = capsys.readouterr().out
        assert f"{verb} 0.0 GB in 0 directories" in output
        assert str(link) not in output
        assert link.is_symlink() and payload.read_text() == "keep me"


def test_skips_recent_directory():
    scratch = Path(tempfile.mkdtemp(prefix="sweep-test-"))
    fresh = scratch / "rustilio-rebuild-target-fresh"
    fresh.mkdir()
    (fresh / "payload.bin").write_bytes(b"x" * 10)
    old = scratch / "rustilio-rebuild-target-old"
    old.mkdir()
    (old / "payload.bin").write_bytes(b"x" * 10)
    _aged(old)
    module = _load()
    removed = module.sweep(scratch, min_age_minutes=30, dry_run=False)
    assert removed == 1
    assert fresh.exists()
    assert not old.exists()


def test_skips_directory_a_live_process_is_using():
    scratch = Path(tempfile.mkdtemp(prefix="sweep-test-"))
    busy = scratch / "rustilio-rebuild-target-busy"
    busy.mkdir()
    (busy / "payload.bin").write_bytes(b"x" * 10)
    _aged(busy)
    idle = scratch / "rustilio-rebuild-target-idle"
    idle.mkdir()
    (idle / "payload.bin").write_bytes(b"x" * 10)
    _aged(idle)
    # a child process parks its cwd inside `busy` so the sweep must see it
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], cwd=busy)
    try:
        module = _load()
        removed = module.sweep(scratch, min_age_minutes=0, dry_run=False)
        assert removed == 1
        assert busy.exists(), "a directory with a live process inside was removed"
        assert not idle.exists()
    finally:
        child.kill()
        child.wait()


def test_missing_scratch_directory_is_not_an_error():
    module = _load()
    assert module.sweep(Path("/nonexistent-sweep-path-xyz"), 0, False) == 0


def test_cli_exit_zero_and_df():
    scratch = _make({"rustilio-rebuild-target-dddd": 10})
    result = subprocess.run(
        [sys.executable, str(TOOL), "--scratch", str(scratch), "--min-age-minutes", "0", "--df"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "removed" in result.stdout
    assert "Filesystem" in result.stdout  # df ran
    assert not (scratch / "rustilio-rebuild-target-dddd").exists()


def shutil_rmtree(path: Path) -> None:
    import shutil

    shutil.rmtree(path)


if __name__ == "__main__":
    import pytest

    sys.exit(pytest.main([__file__, "-q"]))

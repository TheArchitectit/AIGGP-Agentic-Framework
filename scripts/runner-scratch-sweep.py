#!/usr/bin/env python3
"""Sweep orphaned build artifacts from a runner lane's scratch directory.

Why this exists
---------------
A lane's scratch directory (`/tmp` inside the runner container) accumulates
orphaned build output. Two sources were measured on the rustilio lane on
2026-12-30, when the volume reached 94% and the linker died with
`ld terminated with signal 7 [Bus error]`:

* `rebuild.py` creates a per-run target directory with `mkdtemp` and removes
  it in a `finally`. A job that is cancelled or killed never reaches the
  `finally`, so its target directory is orphaned. Twenty-three such
  directories, 279 GB, were found on one lane.
* `run-aiggp-gates.sh` creates a per-gate log directory with `mktemp -d` and
  never removes it.

This tool removes both classes. It removes nothing else.

Safety
------
* Only the two named prefixes are ever considered. Everything else in the
  scratch directory is left alone.
* A directory with a live process whose cwd or open file is inside it is
  skipped: that directory belongs to a running job.
* A directory modified more recently than ``--min-age-minutes`` is skipped
  for the same reason, in case a process is not visible from this
  container's view of ``/proc``.
* ``--dry-run`` reports and removes nothing.

Usage
-----
    runner-scratch-sweep.py                 # sweep, print what was removed
    runner-scratch-sweep.py --dry-run       # report only
    runner-scratch-sweep.py --scratch /tmp --min-age-minutes 30

The GitHub Actions runner calls this after every job when the lane sets
``ACTIONS_RUNNER_HOOK_JOB_COMPLETED`` to this script's path. The hook runs
with the job's environment; this tool reads nothing from it except an
optional ``RUNNER_NAME`` for the log line, so it is safe to call by hand.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

# The two orphan classes. A prefix is matched against the entry NAME, so a
# path like /tmp/rustilio-rebuild-target-ab12cd is matched but
# /tmp/notes-rustilio-rebuild-target is not.
PREFIXES = ("rustilio-rebuild-target-", "aiggp-gates.")

DEFAULT_MIN_AGE_MINUTES = 30


def _live_process_paths() -> set[str]:
    """Paths that some live process is using (cwd and open files).

    Returns a set of resolved paths. Best effort: ``/proc`` entries that
    cannot be read are skipped, and a missing ``/proc`` yields an empty set
    (the age guard below still applies).
    """
    live: set[str] = set()
    proc = Path("/proc")
    if not proc.is_dir():
        return live
    for pid in proc.iterdir():
        if not pid.name.isdigit():
            continue
        for link in (pid / "cwd", pid / "root"):
            try:
                live.add(os.readlink(link))
            except OSError:
                pass
        fd_dir = pid / "fd"
        try:
            for fd in fd_dir.iterdir():
                try:
                    live.add(os.readlink(fd))
                except OSError:
                    pass
        except OSError:
            pass
    return live


def _is_live(path: Path, live: set[str]) -> bool:
    """True when a live process is using ``path`` or anything below it."""
    resolved = str(path.resolve())
    return any(p == resolved or p.startswith(resolved + os.sep) for p in live)


def _age_minutes(path: Path, now: float) -> float:
    try:
        return (now - path.stat().st_mtime) / 60.0
    except OSError:
        return 0.0


def _size_bytes(path: Path) -> int:
    total = 0
    for child in path.rglob("*"):
        try:
            if child.is_file() and not child.is_symlink():
                total += child.stat().st_size
        except OSError:
            pass
    return total


def sweep(scratch: Path, min_age_minutes: float, dry_run: bool) -> int:
    """Sweep ``scratch``. Returns the number of directories removed."""
    if not scratch.is_dir():
        print(f"runner-scratch-sweep: {scratch} is not a directory; nothing to do")
        return 0
    live = _live_process_paths()
    now = time.time()
    count = 0
    total_bytes = 0
    action = "would remove" if dry_run else "removed"
    for entry in sorted(scratch.iterdir()):
        if not entry.name.startswith(PREFIXES) or entry.is_symlink() or not entry.is_dir():
            continue
        if _is_live(entry, live):
            print(f"runner-scratch-sweep: skip (in use) {entry}")
            continue
        age = _age_minutes(entry, now)
        if age < min_age_minutes:
            print(f"runner-scratch-sweep: skip (age {age:.0f}m < {min_age_minutes:.0f}m) {entry}")
            continue
        size = _size_bytes(entry)
        if not dry_run:
            try:
                shutil.rmtree(entry)
            except OSError as error:
                print(f"runner-scratch-sweep: FAILED to remove {entry}: {error}")
                continue
        count += 1
        total_bytes += size
        print(f"runner-scratch-sweep: {action} {entry} ({size / 1e9:.1f} GB, age {age:.0f}m)")
    runner = os.environ.get("RUNNER_NAME", "?")
    verb = "would free" if dry_run else "freed"
    noun = "directory" if count == 1 else "directories"
    print(f"runner-scratch-sweep: {verb} {total_bytes / 1e9:.1f} GB in {count} {noun} on {runner}")
    return 0 if dry_run else count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--scratch", default="/tmp", help="the lane's scratch directory (default /tmp)")
    parser.add_argument(
        "--min-age-minutes",
        type=float,
        default=DEFAULT_MIN_AGE_MINUTES,
        help=f"skip directories newer than this (default {DEFAULT_MIN_AGE_MINUTES})",
    )
    parser.add_argument("--dry-run", action="store_true", help="report what would be removed; remove nothing")
    parser.add_argument("--df", action="store_true", help="print df of the scratch directory's filesystem after the sweep")
    args = parser.parse_args(argv)
    removed = sweep(Path(args.scratch), args.min_age_minutes, args.dry_run)
    if args.df:
        subprocess.run(["df", "-h", args.scratch], check=False)
    # A failed removal is reported on its own line; the exit code stays 0 so
    # the job's own result is never masked by a cleanup problem.
    return 0 if removed >= 0 else 1


if __name__ == "__main__":
    sys.exit(main())

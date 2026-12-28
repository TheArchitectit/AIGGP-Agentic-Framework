#!/usr/bin/env python3
"""Print parent and partition boards using the installed DevGate tools."""
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = ("slice_ledger.py", "slice_partitions.py", "slice_bridge.py",
         "slice_routing.py", "slice_partition_store.py", "slice_partition_replay.py",
         "collaboration_view.py", "slice_sessions.py", "slice_session_state.py")
source = Path(__file__).resolve().parent
try:
    if not all((source / name).is_file() for name in TOOLS):
        raise RuntimeError("run this installed DevGate helper from a consumer checkout")
    subprocess.run(["git", "fetch", "--quiet", "origin"], check=True)
    with tempfile.TemporaryDirectory(prefix="slice-status-") as directory:
        for name in TOOLS:
            (Path(directory) / name).write_bytes((source / name).read_bytes())
        result = subprocess.run(
            ["git", "show", "origin/main:openspec/slices/partitions.jsonl"],
            capture_output=True, text=True)
        if result.returncode == 0:
            result = subprocess.run([
                sys.executable, "-B", str(Path(directory, "slice_partitions.py")), "board"])
            if result.returncode:
                sys.exit(result.returncode)
        result = subprocess.run([
            sys.executable, "-B", str(Path(directory, "slice_ledger.py")), "board"])
        sys.exit(result.returncode)
except (subprocess.CalledProcessError, RuntimeError) as exc:
    print("slice-status: cannot read current repository and installed tools: %s" % exc,
          file=sys.stderr)
    sys.exit(1)

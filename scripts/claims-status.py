#!/usr/bin/env python3
"""claims-status.py: prints the shared claim-ledger board (tool read from origin/main)."""
import subprocess, sys

subprocess.run(["git", "fetch", "--quiet", "origin"], check=True)
tool = subprocess.run(["git", "show", "origin/main:scripts/slice_ledger.py"],
                      check=True, capture_output=True, text=True).stdout
sys.exit(subprocess.run([sys.executable, "-", "board"] + sys.argv[1:], input=tool, text=True).returncode)

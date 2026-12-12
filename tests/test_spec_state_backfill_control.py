#!/usr/bin/env python3
# spec: spec-state-08
"""Migration honesty controls for `scripts/spec_state_backfill.py`
(spec-state-08).

A backfilled row is accepted only where the cited implementation path
exists at HEAD and a file carrying `spec: <id>` changed inside a resolvable
commit window. When a spec cites a commit that belonged to another
repository, the sweep must record the requirement UNPROVEN with the failing
citation named — never fabricate provenance — and the sweep never writes
the ledger (design section 9: the report comes first).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SWEEP = REPO / "scripts" / "spec_state_backfill.py"

GIT_ENV = {**os.environ,
           "GIT_AUTHOR_NAME": "control", "GIT_AUTHOR_EMAIL": "c@c",
           "GIT_COMMITTER_NAME": "control", "GIT_COMMITTER_EMAIL": "c@c",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
           "GIT_TERMINAL_PROMPT": "0"}

SPEC = """# demo Specification

## Purpose
The demo capability.

## Requirements

### Requirement: Demo requirement
<!-- id: demo-req-01 -->
The demo requirement SHALL work.

#### Scenario: the demo runs
- **WHEN** the demo runs
- **THEN** the demo result is recorded

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `demo-req-01` (Demo requirement) | **EXERCISED** | `scripts/demo.py` | `scripts/demo.py` |
"""

SOURCE = "# // spec: demo-req-01\n\"\"\"The demo implementation.\"\"\"\nvalue = {v}\n"


def _git(tmp: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(tmp), env=GIT_ENV,
                       capture_output=True, text=True)
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout.strip()


def _write(tmp: Path, rel: str, text: str) -> None:
    p = tmp / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _commit(tmp: Path, msg: str) -> str:
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", msg)
    return _git(tmp, "rev-parse", "HEAD")


def _repo(tmp: Path, spec_text: str) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    _git(tmp, "init", "-q")
    _git(tmp, "config", "commit.gpgsign", "false")
    _write(tmp, "openspec/specs/demo/spec.md", spec_text)
    _write(tmp, "scripts/demo.py", SOURCE.format(v=1))
    _commit(tmp, "base")
    # The work lands at the declared location (a new commit on the marked file).
    _write(tmp, "scripts/demo.py", SOURCE.format(v=2))
    _commit(tmp, "the demo work lands")


def _sweep(tmp: Path) -> dict:
    out = tmp / "report.json"
    r = subprocess.run([sys.executable, str(SWEEP), "--repo", str(tmp),
                        "--json", str(out)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(out.read_text(encoding="utf-8"))


def test_a_cited_commit_from_another_history_is_unproven(tmp_path):
    """spec-state-08 scenario: history merged from another repository."""
    tmp = tmp_path / "fork-citation"
    _repo(tmp, SPEC + "\nLanded in a1b2c3d4 (merged from the fork).\n")
    report = _sweep(tmp)
    cand = report["candidates"][0]
    assert cand["req"] == "demo-req-01", cand
    assert cand["verdict"] == "UNPROVEN", cand
    assert any("does not resolve" in reason for reason in cand["reasons"]), cand
    assert not (tmp / "openspec" / "state-ledger.jsonl").exists(), (
        "the migration sweep must never write the ledger")


def test_a_resolvable_marked_window_is_accepted(tmp_path):
    tmp = tmp_path / "clean"
    _repo(tmp, SPEC)
    report = _sweep(tmp)
    cand = report["candidates"][0]
    assert cand["verdict"] == "ACCEPTED", cand
    window = cand["window"]
    assert window is not None, cand
    for rev in (window["opened_commit"], window["landed_commit"]):
        _git(tmp, "cat-file", "-e", rev + "^{commit}")
    assert report["summary"]["accepted"] == 1, report["summary"]


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

"""Structural contract tests for the GPU-hybrid change package.

These checks prove only that the proposed contract is internally wired:
requirement ids agree between the delta and operator procedure, the closure
states do not claim end-to-end exercise, and required boundaries remain in the
delta. They do not prove GPU behavior or consumer adoption.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "gpu-hybrid-workflow.md"
SPEC = ROOT / "openspec" / "changes" / "gpu-hybrid-workflow" / "specs" / "gpu-hybrid-workflow" / "spec.md"
PROPOSAL = ROOT / "openspec" / "changes" / "gpu-hybrid-workflow" / "proposal.md"

EXPECTED = {
    "gpu-hybrid-loop-01": "WIRED",
    "gpu-hybrid-record-02": "WIRED",
    "gpu-hybrid-gates-03": "WIRED",
    "gpu-hybrid-structure-04": "WIRED",
    "gpu-hybrid-second-host-05": "NOT_RUN",
}


def closure_rows(spec):
    rows = {}
    in_table = False
    for line in spec.splitlines():
        if line.strip() == "## Requirement Closure":
            in_table = True
            continue
        if in_table and line.startswith("## "):
            break
        if not in_table or not line.startswith("|") or line.startswith("| ---") or "Requirement | Status" in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 4:
            continue
        match = re.search(r"`(gpu-hybrid-[a-z0-9-]+)`", cells[0])
        if match:
            rows[match.group(1)] = (cells[1].strip("*"), cells[2], cells[3])
    return rows


def test_spec_and_procedure_name_the_same_five_requirements():
    spec = SPEC.read_text(encoding="utf-8")
    doc = DOC.read_text(encoding="utf-8")
    spec_ids = set(re.findall(r"<!-- id: (gpu-hybrid-[a-z0-9-]+) -->", spec))
    doc_ids = set(re.findall(r"gpu-hybrid-[a-z0-9-]+", doc))
    assert spec_ids == set(EXPECTED)
    assert doc_ids - {"gpu-hybrid-workflow"} == spec_ids


def test_closure_states_are_honest_and_have_distinct_artifacts():
    spec = SPEC.read_text(encoding="utf-8")
    proposal = PROPOSAL.read_text(encoding="utf-8")
    assert "## Requirement Closure" not in spec
    assert "## Current closure assessment (pre-archive)" in proposal
    for reqid, expected in EXPECTED.items():
        match = re.search(rf"`{reqid}`\s*\|\s*{expected}\s*\|", proposal)
        assert match, reqid
    second = proposal.split("`gpu-hybrid-second-host-05`", 1)[1].splitlines()[0]
    assert "two-host" in second.lower()
    assert "owner `@solo-author`" in proposal
    assert "review by 2027-01-08" in proposal


def test_contract_bounds_stay_explicit_in_the_delta():
    spec = SPEC.read_text(encoding="utf-8").lower()
    required = (
        "exactly one gpu host",
        "committed and pushed",
        "parallel",
        "every pushed step",
        "second gpu host",
        "at that exact revision",
        "not_run",
    )
    for phrase in required:
        assert phrase in spec, phrase

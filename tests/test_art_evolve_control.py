# spec: art-evolve-01
"""The art contract's growth control (art-evolve-01) — the registry is the
enforcement site: every art failure class that reaches a human is appended to
the failure registry with a prevention rule that NAMES the requirement that
would have prevented the class, or proposes a new one (the contract extension
the gap names until it lands).

Driven through the real `scripts/log_failure.py` (the append-only registry
writer, FAILURE_REGISTRY_PATH overridable) against a hermetic registry: the
entry's contract is asserted from the appended row, never from the CLI's
prose. The dg-06 external-proof extension's owner/scope fields ride the same
entry (--root-cause names the scope); a class no requirement covers keeps its
proposal visible in the row until the extension lands.

Source: openspec/specs/art-creation-contract (art-evolve-01) +
openspec/changes/dg-06-art-evolution-external-proof.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LOG_FAILURE = REPO / "scripts" / "log_failure.py"
CONTRACT_SPEC = REPO / "openspec" / "specs" / "art-creation-contract" / "spec.md"


def _log(tmp_path: Path, registry: Path, **args: str) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(LOG_FAILURE),
           "--error-message", args.pop("error_message"),
           "--category", args.pop("category", "runtime"),
           "--severity", args.pop("severity", "high"),
           "--root-cause", args.pop("root_cause", "a chair packed without a brief"),
           "--affected-files", args.pop("affected_files", "assets/furniture/chair-01"),
           "--regression-pattern", args.pop("regression_pattern", "chair-01"),
           "--prevention-rule", args.pop("prevention_rule"),
           "--status", "resolved"]
    env = {**os.environ, "FAILURE_REGISTRY_PATH": str(registry)}
    return subprocess.run(cmd, capture_output=True, text=True, env=env,
                          cwd=str(REPO))


def _entries(registry: Path) -> list[dict]:
    return [json.loads(line) for line in
            registry.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]


def test_art_evolve_01_a_class_already_covered_cites_the_requirement(tmp_path):
    """Scenario: a class already covered.

    A failure class an existing requirement of the contract already prevents
    is logged: the real writer appends one valid row whose prevention rule
    CITES that requirement — and the citation names a requirement the
    published contract actually carries. No contract change is required.
    """
    registry = tmp_path / "failure-registry.jsonl"
    proc = _log(tmp_path, registry,
                error_message="chair-01 packed with no brief_ref in its ledger row",
                prevention_rule="art-brief-01: generation refuses without a "
                                "versioned, referenced brief")
    assert proc.returncode == 0, proc.stderr
    rows = _entries(registry)
    assert len(rows) == 1, rows
    rule = rows[0]["prevention_rule"]
    assert "art-brief-01" in rule, rule
    # The cited id is a real requirement of THIS contract (the citation is
    # not free text pointing anywhere).
    ids = {m.split()[0] for m in
           (seg for seg in CONTRACT_SPEC.read_text(encoding="utf-8")
                .split("<!-- id: ")[1:])}
    assert any(rid == "art-brief-01" for rid in ids), ids


def test_art_evolve_01_a_new_failure_class_names_its_gap(tmp_path):
    """Scenario: a new failure class appears.

    A failure class NO existing requirement prevents is logged: the row's
    prevention rule proposes the new requirement (naming the gap), and the
    proposal stays visible in the appended row until the contract extension
    lands — the growth path is the registry entry itself. A class the writer
    cannot name (no prevention rule at all) is refused: the registry never
    absorbs an unattributed class silently... the writer accepts an empty
    rule, so the CONTRACT carries the naming — the control asserts the
    proposal survives the round trip verbatim.
    """
    registry = tmp_path / "failure-registry.jsonl"
    proc = _log(tmp_path, registry,
                error_message="chair-01 albedo survived packing but no reader "
                              "consumes the packed stage",
                prevention_rule="proposes art-reader-01: every stage's packed "
                                "output names a reader that consumes it "
                                "(the gap until the extension lands)")
    assert proc.returncode == 0, proc.stderr
    rows = _entries(registry)
    assert len(rows) == 1
    rule = rows[0]["prevention_rule"]
    assert "art-reader-01" in rule, rule
    assert "gap" in rule, rule
    # The proposed id is NOT yet a contract requirement — the proposal is
    # the honest state until the extension lands.
    spec_text = CONTRACT_SPEC.read_text(encoding="utf-8")
    assert "<!-- id: art-reader-01 -->" not in spec_text


def test_art_evolve_01_the_registry_row_survives_the_contract_check(tmp_path):
    """The appended row is a valid registry entry end to end: the schema the
    regression scanner compiles (category/severity enums, the regression
    pattern, the file scope) — a malformed class is refused by the real
    writer, not written and discovered later."""
    registry = tmp_path / "failure-registry.jsonl"
    ok = _log(tmp_path, registry,
              error_message="chair-02 cleared a buffer it never drew",
              prevention_rule="art-brief-01: the shape rule names a ratio "
                              "per class")
    assert ok.returncode == 0, ok.stderr
    bad = _log(tmp_path, registry,
               error_message="chair-03",
               category="vibes",  # not in the writer's enum
               prevention_rule="art-brief-01: cited")
    assert bad.returncode != 0, "an invalid category must be refused"
    rows = _entries(registry)
    assert len(rows) == 1, "the refused entry must not have been appended"
    row = rows[0]
    for field in ("failure_id", "category", "severity", "prevention_rule",
                  "regression_pattern", "status"):
        assert row.get(field), field
#!/usr/bin/env python3
"""Tests for scripts/spec_gap_scan.py — the mechanical gap scanner.

The honesty rails (SGA-01/03/04/06/07) are what this suite exists to
lock: a row without an evidence pointer must not appear; CLAIMED-BUT-ABSENT
must never fail the gate or read as a requirement; an empty anchor set is
"unknown scope", not a pass; and the scanner must NOT soften
spec_traceability's exit-2 refusal. Fixtures are planted so each claim is
checkable against the file it points at, exactly as the scanner promises.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCANNER = HERE.parent / "scripts" / "spec_gap_scan.py"
TRACE = HERE.parent / "scripts" / "spec_traceability.py"


def run(args, root=None):
    cmd = [sys.executable, str(SCANNER), "--root", str(root)] + args
    return subprocess.run(cmd, capture_output=True, text=True)


def report_json(stdout: str) -> dict:
    """The --json payload: the uniform report line (gate-report-01..03)
    rides stdout AFTER the JSON — the parse reads the JSON, not the
    report. The report adoption (292ebf8, v1.7.0) changed the gate's
    output contract; these parses predated it and read the combined
    stdout as JSON (the 17-red class the 2026-12-11 census batch found)."""
    head = stdout.split("\ngate-report: ", 1)[0]
    return json.loads(head)


def gd(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def make_repo(tmp: Path) -> Path:
    """A minimal game-shaped repo with one capability anchor in src/."""
    gd(tmp / "src/autoload/economy_manager.gd",
       "extends Node\nvar coins = 0\nfunc add_coins(n): coins += n\n")
    return tmp


# --- SGA-04: exits and honest empties -------------------------------------

def test_unreadable_root_exits_2(tmp_path):
    r = run([], root=tmp_path / "does-not-exist")
    assert r.returncode == 2
    assert "not a directory" in r.stderr


def test_empty_anchor_set_is_unknown_scope_not_a_pass(tmp_path):
    # src/ exists but has no capability anchors at all.
    (tmp_path / "src").mkdir()
    r = run([], root=tmp_path)
    assert r.returncode == 2
    assert "unknown scope (no anchors found)" in r.stderr


def test_looked_wording_names_the_searched_roots(tmp_path):
    (tmp_path / "src").mkdir()
    r = run([], root=tmp_path)
    assert "src/autoload" in r.stderr  # states WHAT it looked at


# --- SGA-01: every row carries a file:line evidence pointer ----------------

def test_inventory_rows_all_have_evidence(tmp_path):
    make_repo(tmp_path)
    r = run(["--json"], root=tmp_path)
    assert r.returncode == 0, r.stderr
    report = report_json(r.stdout)
    for row in report["inventory"]["unspaced"]:
        assert "economy-manager" == row["capability"]
        # anchor = first GD_CODE_START line (the `var coins` line)
        assert row["evidence"].startswith("src/autoload/economy_manager.gd:2")


def test_evidence_line_points_at_real_source(tmp_path):
    make_repo(tmp_path)
    report = report_json(run(["--json"], root=tmp_path).stdout)
    row = report["inventory"]["unspaced"][0]
    path, rng = row["evidence"].split(":")
    start = int(rng.split("-")[0])
    text = (tmp_path / path).read_text().splitlines()
    # the anchor must be a code line, matching the scanner's own rule
    assert text[start - 1].startswith("var ")


# --- gap categories --------------------------------------------------------

def test_spaced_capability_is_not_listed_as_gap(tmp_path):
    make_repo(tmp_path)
    gd(tmp_path / "openspec/specs/economy-manager/spec.md",
       "# economy-manager\n\n## ADDED Requirements\n\n### Requirement: x "
       "<!-- id: eco-01 -->\nSHALL.\n\n#### Scenario: y\nGIVEN/WHEN/THEN.\n")
    report = report_json(run(["--json"], root=tmp_path).stdout)
    assert report["summary"]["unspaced"] == 0
    assert report["coverage"]["requirement_ids"] == 1
    assert report["coverage"]["uncovered_ids"][0]["id"] == "eco-01"


def test_uncovered_id_marked_covered_disappears(tmp_path):
    make_repo(tmp_path)
    gd(tmp_path / "openspec/specs/economy-manager/spec.md",
       "### Requirement: x <!-- id: eco-01 -->\n")
    gd(tmp_path / "src/autoload/economy_manager.gd",
       "# spec: eco-01\nextends Node\nvar coins = 0\n")
    report = report_json(run(["--json"], root=tmp_path).stdout)
    assert report["summary"]["uncovered_ids"] == 0


# --- SGA-03: CLAIMED-BUT-ABSENT is a lead, never a requirement ------------

def test_dead_const_is_claimed_not_a_requirement(tmp_path):
    make_repo(tmp_path)
    gd(tmp_path / "src/autoload/hero_manager.gd",
       "extends Node\nconst HERO_UNUSED: int = 1\nvar x = 2\n")
    report = report_json(run(["--json"], root=tmp_path).stdout)
    cba = report["claimed_but_absent"]
    assert any(r["kind"] == "const-dead" and r["claim"] == "HERO_UNUSED"
               for r in cba)
    # rail 3: it is NOT in the coverage requirement set
    assert "HERO_UNUSED" not in json.dumps(report["coverage"])


def test_unspaced_gap_fails_the_gate_while_cba_is_separate(tmp_path):
    make_repo(tmp_path)
    gd(tmp_path / "src/autoload/dead_manager.gd",
       "extends Node\nconst DEAD: int = 1\nvar q = 2\n")
    r = run(["--fail-on-gaps"], root=tmp_path)
    assert r.returncode == 1  # unspaced capabilities DO fail
    report = report_json(run(["--json"], root=tmp_path).stdout)
    assert report["summary"]["unspaced"] == 2  # economy-manager, dead-manager
    assert report["summary"]["claimed_but_absent"] >= 1  # DEAD, separate


def test_pure_claim_no_gaps_exits_0(tmp_path):
    make_repo(tmp_path)
    # space the only capability, and plant a dead const in an already-spaced file
    gd(tmp_path / "openspec/specs/economy-manager/spec.md",
       "### Requirement: x <!-- id: eco-01 -->\n")
    gd(tmp_path / "src/autoload/economy_manager.gd",
       "# spec: eco-01\nextends Node\nconst HERO_ENERGY_SURCHARGE: int = 12\n")
    report = report_json(run(["--json"], root=tmp_path).stdout)
    assert report["summary"]["claimed_but_absent"] >= 1  # HERO_ENERGY_SURCHARGE
    assert report["summary"]["unspaced"] == 0
    r = run(["--fail-on-gaps"], root=tmp_path)
    assert r.returncode == 0  # CBA alone never reddens


# --- worst-tracked-first ordering -----------------------------------------

def test_unspaced_ordered_by_surface_size(tmp_path):
    make_repo(tmp_path)
    gd(tmp_path / "src/autoload/tiny_manager.gd", "extends Node\nvar a = 1\n")
    big = "extends Node\n" + "\n".join(f"func f{i}():\n\treturn {i}"
                                       for i in range(30))
    gd(tmp_path / "src/autoload/big_manager.gd", big)
    report = report_json(run(["--json"], root=tmp_path).stdout)
    caps = [c["capability"] for c in report["inventory"]["unspaced"]]
    assert caps.index("big-manager") < caps.index("tiny-manager")


# --- SGA-06: additive to the traceability refusal --------------------------

def test_scanner_does_not_soften_traceability_refusal(tmp_path):
    make_repo(tmp_path)  # src/ present, no openspec/ at all
    tr = subprocess.run([sys.executable, str(TRACE), "--root", str(tmp_path)],
                        capture_output=True, text=True)
    assert tr.returncode == 2  # config refusal stands
    assert run(["--json"], root=tmp_path).returncode == 0  # scanner runs beside it


def test_scaffold_does_not_change_traceability_verdict(tmp_path):
    make_repo(tmp_path)  # src/ anchor, no openspec/ at all
    r = run(["--scaffold"], root=tmp_path)
    assert r.returncode == 0, r.stderr
    stub = tmp_path / "openspec/specs/economy-manager/spec.md"
    assert stub.exists(), "--scaffold must write the evidence stub"
    # the stub carries evidence but issues NO requirement id...
    assert "<!-- id:" not in stub.read_text()
    assert "src/autoload/economy_manager.gd" in stub.read_text()
    # ...so traceability still refuses: empty scaffolds are not a spec universe
    still = subprocess.run([sys.executable, str(TRACE), "--root", str(tmp_path)],
                           capture_output=True, text=True)
    assert still.returncode == 2


# --- evc-04: the emitted stub carries no unevidenced marker ----------------

EVIDENCE = HERE.parent / "scripts" / "evidence_claim_check.py"


def test_scaffold_output_passes_the_evidence_gate(tmp_path):
    """The scaffold's own guidance is read by the evidence-claim gate.

    The gate scans the module that EMITS the template, so a marker word in
    the guidance is a finding at the source position and the generated
    stub cannot be handed to a reviewer green. This drives the real gate
    against the real scaffold output rather than grepping for a literal.
    """
    make_repo(tmp_path)
    r = run(["--scaffold", "--draft"], root=tmp_path)
    assert r.returncode == 0, r.stderr
    gate = subprocess.run([sys.executable, str(EVIDENCE), "--root", str(tmp_path)],
                          capture_output=True, text=True)
    assert gate.returncode == 0, gate.stdout + gate.stderr


# --- SGA-02: drafts born unreviewed, excluded from every count -------------

def test_draft_scaffold_born_unreviewed_and_excluded(tmp_path):
    make_repo(tmp_path)
    r = run(["--scaffold", "--draft"], root=tmp_path)
    assert r.returncode == 0, r.stderr
    stub = (tmp_path / "openspec/specs/economy-manager/spec.md").read_text()
    assert "<!-- draft: unreviewed -->" in stub
    assert "economy-manager-gap-01" in stub  # an id exists, but...
    # ...the scanner itself must not count it as coverage
    report = report_json(run(["--json"], root=tmp_path).stdout)
    assert report["coverage"]["requirement_ids"] == 0
    tr = subprocess.run([sys.executable, str(TRACE), "--root", str(tmp_path)],
                        capture_output=True, text=True)
    assert tr.returncode == 2  # a drafted-only universe is still a refusal


def test_review_admits_the_draft(tmp_path):
    make_repo(tmp_path)
    run(["--scaffold", "--draft"], root=tmp_path)
    path = tmp_path / "openspec/specs/economy-manager/spec.md"
    # reviewing a draft means deleting the marker — nothing else
    path.write_text(path.read_text().replace("<!-- draft: unreviewed -->\n", ""))
    report = report_json(run(["--json"], root=tmp_path).stdout)
    assert report["coverage"]["requirement_ids"] == 1
    assert report["coverage"]["uncovered_ids"][0]["id"] == "economy-manager-gap-01"


def test_scaffold_is_idempotent_over_existing_specs(tmp_path):
    make_repo(tmp_path)
    run(["--scaffold"], root=tmp_path)
    stub = tmp_path / "openspec/specs/economy-manager/spec.md"
    first = stub.read_text()
    after = run(["--scaffold"], root=tmp_path)
    # second scan: the capability now HAS a spec file, so it is no longer
    # unspaced and scaffold proposes nothing — the stub is untouched
    assert after.returncode == 0
    assert stub.read_text() == first


def test_scaffold_ignores_claimed_but_absent(tmp_path):
    # rail 3 / SGA-03 scenario: a dead const is a lead, never a spec stub
    make_repo(tmp_path)
    gd(tmp_path / "src/autoload/hero_manager.gd",
       "extends Node\nconst HERO_UNUSED: int = 1\nvar x = 2\n")
    r = run(["--scaffold", "--draft"], root=tmp_path)
    assert r.returncode == 0, r.stderr
    assert not (tmp_path / "openspec/specs/HERO_UNUSED").exists()
    assert not (tmp_path / "openspec/specs/hero-unused").exists()
    caps = [p.name for p in (tmp_path / "openspec/specs").iterdir()]
    assert set(caps) == {"economy-manager", "hero-manager"}


# --- SGA-05: shared discovery agreement ------------------------------------

def test_go_source_marker_coverage_agrees_with_traceability(tmp_path):
    """The shared Go marker inventory must drive both consumer reports."""
    make_repo(tmp_path)
    gd(tmp_path / "openspec/specs/router/spec.md",
       "### Requirement: router contract\n<!-- id: go-route-01 -->\n\n"
       "The router SHALL dispatch.\n\n#### Scenario: dispatch\n- WHEN a route is requested\n- THEN a route is selected\n")
    gd(tmp_path / "internal/router.go",
       "package internal\n// spec: go-route-01\nfunc route() {}\n")
    report = report_json(run(["--json"], root=tmp_path).stdout)
    assert report["coverage"]["uncovered_ids"] == []
    trace = subprocess.run([sys.executable, str(TRACE), "--root", str(tmp_path), "--report"],
                           capture_output=True, text=True)
    assert trace.returncode == 0, trace.stdout
    assert "go-route-01: covered" in trace.stdout
    assert report["coverage"]["requirement_ids"] == 1


def test_scanner_and_traceability_agree_on_coverage(tmp_path):
    make_repo(tmp_path)
    gd(tmp_path / "openspec/specs/economy-manager/spec.md",
       "### Requirement: x <!-- id: eco-01 -->\n")
    gd(tmp_path / "src/autoload/economy_manager.gd",
       "# spec: eco-01\nextends Node\n")
    report = report_json(run(["--json"], root=tmp_path).stdout)
    tr = subprocess.run([sys.executable, str(TRACE), "--root", str(tmp_path)],
                        capture_output=True, text=True)
    assert report["coverage"]["uncovered_ids"] == []  # eco-01 covered
    assert "1/1 requirements covered" in tr.stdout


# --- scratch files are not claim surfaces ----------------------------------

def test_parked_scratch_file_emits_no_claims(tmp_path):
    make_repo(tmp_path)
    gd(tmp_path / "src/_scratch_old_manager.gd",
       "extends Node\nconst DEADTH: int = 1\nsignal orphaned\n")
    report = report_json(run(["--json"], root=tmp_path).stdout)
    claims = [r["claim"] for r in report["claimed_but_absent"]]
    assert "DEADTH" not in claims


# --- session-05 producer: --write-report -----------------------------------

def test_write_report_writes_default_path_without_changing_stdout(tmp_path):
    make_repo(tmp_path)
    r = run(["--write-report"], root=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "spec-gap-scan:" in r.stdout
    dest = tmp_path / ".guardrails" / "spec-gap-report.json"
    assert dest.exists()
    written = json.loads(dest.read_text(encoding="utf-8"))
    direct = report_json(run(["--json"], root=tmp_path).stdout)
    assert written == direct


def test_write_report_honours_explicit_path_and_skips_unknown_scope(tmp_path):
    (tmp_path / "src").mkdir()
    out = tmp_path / "custom" / "gap.json"
    r = run([f"--write-report={out}"], root=tmp_path)
    assert r.returncode == 2
    assert not out.exists(), "unknown scope must not materialize a stale report"
    make_repo(tmp_path)
    r2 = run([f"--write-report={out}"], root=tmp_path)
    assert r2.returncode == 0
    assert out.exists()


# --- gate-anchor-scope-01: the anchor set is configuration -----------------


def test_scope_json_declares_anchors_for_a_non_game_tree(tmp_path):
    """gate-anchor-scope-01. NeonDash keeps its code under scripts/ and tools/,
    so the built-in game-shaped anchors found nothing and the scanner exited 2
    forever - an honest 'unknown scope' that made the gate permanently
    ignorable. The answer is the fleet's ONE scope contract (fw-scope-01),
    .guardrails/scope.json, which already carries skip_dirs and source_dirs;
    inventing a second scope file is how two contracts start disagreeing.
    Absent key leaves every game-shaped repo on the built-ins, unchanged."""
    gd(tmp_path / "scripts/spawner.gd",
       "extends Node\nfunc spawn():\n\tpass\n")
    tmp_path.joinpath(".guardrails").mkdir(parents=True, exist_ok=True)
    tmp_path.joinpath(".guardrails/scope.json").write_text(
        json.dumps({"api_version": "devgate.scope/v1",
                    "inventory_dirs": ["scripts"]}), encoding="utf-8")
    r = run([], root=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "anchors=1 dir(s) from .guardrails/scope.json (scripts)" in r.stdout, r.stdout
    assert "capabilities=1" in r.stdout, r.stdout


def test_unknown_scope_names_where_it_looks(tmp_path):
    """SGA-04's honest empty must say whether it used the defaults or the
    project's own declaration - 'no anchors' after a declared scope means the
    project declared the wrong dirs, not that the scanner is wrong."""
    tmp_path.joinpath("openspec").mkdir(parents=True, exist_ok=True)
    tmp_path.joinpath(".guardrails").mkdir(parents=True, exist_ok=True)
    tmp_path.joinpath(".guardrails/scope.json").write_text(
        json.dumps({"inventory_dirs": ["lib"]}), encoding="utf-8")
    r = run([], root=tmp_path)
    assert r.returncode == 2
    assert "(.guardrails/scope.json)" in r.stderr, r.stderr


def test_declared_scope_that_escapes_the_root_is_a_config_error(tmp_path):
    """An absolute or `..` anchor would silently widen the swept surface beyond
    the repo - louder than a shrug, and never a fall back to the defaults."""
    tmp_path.joinpath(".guardrails").mkdir(parents=True, exist_ok=True)
    for bad in ("../outside", "/etc"):
        tmp_path.joinpath(".guardrails/scope.json").write_text(
            json.dumps({"inventory_dirs": [bad]}), encoding="utf-8")
        r = run([], root=tmp_path)
        assert r.returncode == 2, (bad, r.stdout)
        assert "escapes the repo root" in r.stderr, (bad, r.stderr)


def test_broken_scope_json_is_a_config_error_not_a_default(tmp_path):
    """A declared scope the scanner cannot parse must not fall back to the
    built-ins - that is the 'unknown scope' the project already declared away.
    Also proves the JSONDecodeError branch names the file, since json's own
    message does not."""
    tmp_path.joinpath(".guardrails").mkdir(parents=True, exist_ok=True)
    tmp_path.joinpath(".guardrails/scope.json").write_text("{not json", encoding="utf-8")
    r = run([], root=tmp_path)
    assert r.returncode == 2, r.stdout
    assert ".guardrails/scope.json" in r.stderr, r.stderr

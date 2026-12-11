# // spec: art-brief-01, art-accept-02, art-done-01, art-rights-01
"""The art-creation contract's behavioral controls (art-brief-01, art-accept-02,
art-done-01, art-rights-01) — the real check functions against synthetic
titles: the refusal of generation without a brief, the measurement that never
gates, done-vs-written, and the blank rights field.

The checks are the implementation (scripts/art_checks.py +
scripts/art_check_outcome.py — the entry point owns the exit-code contract;
the checks own the verdicts). Each control drives the real function and
asserts the finding the contract demands — the requirement id is named in the
finding's `req`, which is the contract's own naming, not a words match.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from art_checks import check_brief, check_ledger, check_rights  # noqa: E402
from art_check_outcome import check_acceptance, check_draw, check_quantity

BRIEF_SECTIONS = ("Readability brief: the asset reads at a distance.\n"
                  "Art direction pillars: three pillars, named.\n"
                  "Palette and value structure: the ramp is fixed.\n"
                  "Shape language: a rule per class.\n"
                  "Footprint and scale grid: the grid is the contract.\n"
                  "Material families: one family per class.\n"
                  "Camera and lens statement: the lens is fixed.\n")


def _brief(tmp: Path) -> Path:
    p = tmp / "brief.md"
    p.write_text(BRIEF_SECTIONS, encoding="utf-8")
    return p


def _row(aid="asset-1", **overrides):
    row = {
        "id": aid, "class": "furniture", "stage": "packed",
        "brief_ref": "brief.md@3", "prompt": "a chair", "seed": 7,
        "digests": {s: "sha256:" + "ab" * 32 for s in
                    ("concept", "raw", "prepared", "albedo", "packed")},
        "prep_stages": [],
        "fidelity": {"verdict": "accept", "rule": "the-3-4-ratio"},
        "measurement": {"name": "retention", "value": 0.93, "threshold": 0.9},
        "rights": "unknown",
    }
    row.update(overrides)
    return row


def _cfg(tmp: Path, **overrides):
    cfg = {"brief": "brief.md", "brief_version": "3",
           "shape_rules": {"furniture": "the-3-4-ratio"},
           "ledger": "ledger.json", "stages": [
               {"name": "packed", "input": "prepared", "output": "packed.bin",
                "consumer": "renderer.py", "determinism": "seeded"}],
           "artifact_dirs": [], "targets": [], "captures": {}}
    cfg.update(overrides)
    return cfg


def _reqs(out: list) -> list:
    return [f.req for f in out]


# --- art-brief-01: generation with no brief is refused -----------------------

def test_art_brief_01_no_brief_refuses_generation(tmp_path):
    """art-brief-01 scenario: generation with no brief.

    No brief declared, a brief that is not on disk, a brief with no version,
    a row with no brief_ref, and a brief_ref naming a different version —
    each refuses (the scan fails and no asset record proceeds). The positive
    control: the versioned, referenced, section-complete brief passes.
    """
    _brief(tmp_path)
    row = _row()

    out = []
    check_brief({}, tmp_path, [row], out)
    assert any(f.req == "art-brief-01" and "no brief declared" in f.msg
               for f in out), out

    out = []
    check_brief(_cfg(tmp_path, brief="absent.md"), tmp_path, [row], out)
    assert any(f.req == "art-brief-01" and "brief not found" in f.msg
               for f in out), out

    (tmp_path / "brief.md").write_text(BRIEF_SECTIONS, encoding="utf-8")
    out = []
    check_brief(_cfg(tmp_path, brief_version="  "), tmp_path, [row], out)
    assert any(f.req == "art-brief-01" and "unversioned" in f.msg
               for f in out), out

    out = []
    check_brief(_cfg(tmp_path), tmp_path, [_row(brief_ref="")], out)
    assert any(f.req == "art-brief-01" and "no brief_ref" in f.msg
               for f in out), out

    out = []
    check_brief(_cfg(tmp_path), tmp_path, [_row(brief_ref="brief.md@4")], out)
    assert any(f.req == "art-brief-01" and "does not name version 3" in f.msg
               for f in out), out

    # The positive control: nothing refuses.
    out = []
    check_brief(_cfg(tmp_path), tmp_path, [row], out)
    assert "art-brief-01" not in _reqs(out), out


def test_art_brief_01_sections_are_required(tmp_path):
    """art-brief-01's brief carries the seven required sections.

    A brief missing a section (the camera statement, here) is incomplete —
    the check names the missing section rather than accepting a partial brief.
    """
    (tmp_path / "brief.md").write_text(
        "Readability brief.\nArt direction pillars.\nPalette and value "
        "structure.\nShape language.\nFootprint.\nMaterial families.\n",
        encoding="utf-8")
    out = []
    check_brief(_cfg(tmp_path), tmp_path, [_row()], out)
    assert any(f.req == "art-brief-01" and "missing a required section: camera"
               in f.msg for f in out), out


# --- art-accept-02: the measurement never gates ------------------------------

def test_art_accept_02_measurement_without_threshold_is_labelled():
    """art-accept-02 scenario: a measurement with no threshold.

    The retention measurement carries no stated threshold — it is labelled as
    a measurement (the finding names art-accept-02) and no pass or fail is
    derived from it. An empty measurement and a nameless one carry no meaning
    at minimum; the positive control records name + value + threshold beside
    the verdict.
    """
    stage_enum = ["prepared", "packed"]

    out = []
    check_acceptance({"shape_rules": {"furniture": "the-3-4-ratio"}},
                     [_row(measurement={"name": "retention", "value": 0.93})],
                     stage_enum, out)
    assert any(f.req == "art-accept-02" and "no threshold field" in f.msg
               for f in out), out

    out = []
    check_acceptance({}, [_row(measurement={})], stage_enum, out)
    assert any(f.req == "art-accept-02" and "no measurement recorded" in f.msg
               for f in out), out

    out = []
    check_acceptance({}, [_row(measurement={"value": 0.5, "threshold": 0.9})],
                     stage_enum, out)
    assert any(f.req == "art-accept-02" and "no name" in f.msg
               for f in out), out

    out = []
    check_acceptance({"shape_rules": {"furniture": "the-3-4-ratio"}},
                     [_row()], stage_enum, out)
    assert "art-accept-02" not in _reqs(out), out


# --- art-done-01: written / counted is not done ------------------------------

def test_art_done_01_a_file_or_counter_is_not_done():
    """art-done-01 scenarios: file written is not done; a counter is not done.

    An accepted asset NOT at the terminal stage is not done (a file on disk
    or a counter increment is not a shipped build loading it), a blank stage
    is not a claim (the ledger guard the done check depends on), a target
    with no rendered-frame capture draws nothing, and a DCC preview wearing
    a name is not the title's own renderer. The quantity floor fails even
    with every fidelity verdict green — the counter alone never greens it.
    """
    stage_enum = ["prepared", "packed"]

    out = []
    check_acceptance({"shape_rules": {"furniture": "the-3-4-ratio"}},
                     [_row(stage="prepared")], stage_enum, out)
    assert any(f.req == "art-done-01" and "not at the terminal stage" in f.msg
               for f in out), out

    out = []
    check_acceptance({"shape_rules": {"furniture": "the-3-4-ratio"}},
                     [_row(stage="")], stage_enum, out)
    assert any(f.req == "art-done-01" for f in out), \
        "a blank stage is not the terminal one"

    # The draw side: a target that draws nothing; a DCC preview.
    out = []
    check_draw({"targets": ["pc", "console"]}, out)
    assert sum(1 for f in out if f.req == "art-draw-01"
               and "no rendered-frame capture" in f.msg) == 2, out

    out = []
    check_draw({"targets": ["pc"], "captures": {"pc": {
        "renderer": "blender-preview", "contains_game_geometry": True,
        "frame_sha256": "sha256:" + "cd" * 32}}}, out)
    assert any(f.req == "art-draw-01" and "title's own" in f.msg
               for f in out), out

    # The counter side: the floor shortfall fails with every verdict green.
    out = []
    check_quantity([_row("a"), _row("b"), {"library_floor": 5}], out)
    assert any(f.req == "art-qty-01" and "shortfall=2" in f.msg
               for f in out), out

    # The positive control: accepted at the terminal stage, every target
    # draws from its own renderer — done.
    out = []
    check_acceptance({"shape_rules": {"furniture": "the-3-4-ratio"}},
                     [_row()], stage_enum, out)
    assert "art-done-01" not in _reqs(out), out
    out = []
    check_draw({"targets": ["pc"], "captures": {"pc": {
        "renderer": "title-own", "contains_game_geometry": True,
        "frame_sha256": "sha256:" + "cd" * 32}}}, out)
    assert "art-draw-01" not in _reqs(out), out


def test_art_done_01_blank_stage_is_not_a_claim(tmp_path):
    """art-done-01's ledger guard: a blank stage is not a stage claim.

    The done check short-circuits on a falsy stage — the ledger names the
    blank stage so the bypass is a finding, never a green run (the centrepiece
    regression: done going green on an asset with no stage at all).
    """
    row = _row()
    row["stage"] = "   "
    (tmp_path / "ledger.json").write_text(
        '{"assets": [%s]}' % json.dumps(row), encoding="utf-8")
    out = []
    check_ledger(_cfg(tmp_path), tmp_path, out)
    assert any(f.req == "art-ledger-01" and "stage is blank" in f.msg
               for f in out), out


# --- art-rights-01: the blank rights field -----------------------------------

def test_art_rights_01_blank_rights_is_invalid():
    """art-rights-01 scenario: blank rights field.

    A ledger row whose rights field is absent or blank (including whitespace —
    `"   "` is not a classification) is invalid: `unknown` must be written
    explicitly. The recorded values (`unknown`, a license) pass.
    """
    out = []
    row = _row()
    del row["rights"]
    check_rights([row], out)
    assert any(f.req == "art-rights-01" and "rights field absent" in f.msg
               for f in out), out

    out = []
    check_rights([_row(rights="")], out)
    assert any(f.req == "art-rights-01" and "blank" in f.msg
               for f in out), out

    out = []
    check_rights([_row(rights="   ")], out)
    assert any(f.req == "art-rights-01" and "blank" in f.msg
               for f in out), out

    # The positive controls: unknown is a RECORDED value, not an absence.
    out = []
    check_rights([_row(rights="unknown"), _row("asset-2", rights="cc-by-4.0")],
                 out)
    assert "art-rights-01" not in _reqs(out), out
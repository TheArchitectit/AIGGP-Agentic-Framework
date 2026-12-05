# // spec: gate-tscn-01, gate-rstest-01, gate-size-01
"""Qualification controls for the scanner parsers (DG02-U-102..104).

The sealed rows' only qualification conjunct is "The cited historical range
lacks a sealed requirement-specific test receipt" — the receipt is the lead's
acceptance ceremony. These controls bind every remaining scenario clause to a
citable node so the sealed bundle has something real to bind to:

  * gate-tscn-01: `.tscn` is parsed as Godot's TEXT scene format (not XML),
    connections match buttons by normalized node name, and an orphan is
    reported BY NAME with exit 1;
  * gate-rstest-01: `#[cfg(test)]` modules are exempt whether the module opens
    on the attribute line or the following line, production lines around them
    stay gated, and reported line numbers stay accurate;
  * gate-size-01: every naming form the requirement lists — `test_*.py`,
    `*_test.py`, `_test.go`, `*.test.*`, `*.spec.*`, `*_test.rs` — is judged
    against TEST_HARD (600), not SRC_HARD (500), while a non-test file at the
    same size is flagged at SRC_HARD.

Real components: the real scene parser, the real guardrails scanner (node
subprocess), the real size classifier. No mocks.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import scene_inventory as si  # noqa: E402
from regression_sizes import check_file_sizes  # noqa: E402

SCANNER = REPO / "scripts" / "guardrails-scan.mjs"


# --- gate-tscn-01 -----------------------------------------------------------

GODOT_TEXT_SCENE = """[gd_scene load_steps=2 format=3]

[node name="Root" type="Control"]

[node name="Label" type="Label" parent="."]
text = "score < 10 & rank > 3 (not XML: raw < and & must survive)"

[node name="Panel" type="Panel" parent="."]

[node name="PlayButton" type="Button" parent="Panel"]
text = "Play"

[connection signal="pressed" from="Panel/PlayButton" to="." method="_on_play_pressed"]
"""

ORPHAN_SCENE = """[gd_scene format=3]

[node name="Root" type="Control"]

[node name="QuitButton" type="Button" parent="."]
"""


def test_a_scene_is_parsed_as_godot_text_not_xml(tmp_path):
    """'SHALL parse .tscn as Godot's text scene format (not XML)': the scene
    carries raw XML-hostile bytes (`<`, `&`) and several top-level sections —
    no XML parser can read it, yet the button and its connection are found."""
    scene = tmp_path / "HUD.tscn"
    scene.write_text(GODOT_TEXT_SCENE, encoding="utf-8")
    buttons, connections, orphaned = si.parse_tscn_buttons(scene)
    assert buttons == ["PlayButton"], buttons
    assert [c["from"] for c in connections] == ["Panel/PlayButton"], connections
    assert orphaned == [], f"a connected button must not read orphaned: {orphaned}"


def test_an_orphan_is_reported_by_name_and_the_gate_exits_one(tmp_path, capsys):
    """Scenario 'genuine orphan': the gate reports the orphan by NAME and
    exits 1."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Menu.tscn").write_text(ORPHAN_SCENE, encoding="utf-8")
    rc = si.scan_project(tmp_path)
    out = capsys.readouterr().out
    assert rc == 1, out
    assert "QuitButton" in out, f"the orphan must be reported by name: {out}"


# --- gate-rstest-01 ---------------------------------------------------------


def _scan_rs(tmp_path, src: str):
    """Run the REAL guardrails scanner on one Rust fixture file.

    The scanner is copied into the fixture's `.devgate/` the way
    tests/test_guardrails_scan.mjs's makeProject does: the scanner resolves
    its project root from its own location (root-anchor-01), so a fixture run
    must place the real scanner inside the fixture tree — a copied scanner is
    still the real code, and this is the suite's own proven harness.
    """
    project = tmp_path / "proj"
    (project / "api").mkdir(parents=True)
    (project / "api" / "h.rs").write_text(src, encoding="utf-8")
    (project / ".devgate" / "scripts" / "lib").mkdir(parents=True)
    (project / ".devgate" / ".guardrails" / "prevention-rules").mkdir(parents=True)
    shutil.copy(SCANNER, project / ".devgate" / "scripts" / "guardrails-scan.mjs")
    shutil.copy(REPO / ".guardrails" / "scope.json",
                project / ".devgate" / ".guardrails" / "scope.json")
    for lib in (REPO / "scripts" / "lib").glob("*.mjs"):
        shutil.copy(lib, project / ".devgate" / "scripts" / "lib")
    rules = project / ".devgate" / ".guardrails" / "prevention-rules" / "pattern-rules.json"
    rules.write_text(json.dumps({"rules": [{
        "rule_id": "PREVENT-RS-UNWRAP", "enabled": True,
        "pattern": r"\.(unwrap|expect)\s*\(", "severity": "error",
        "file_glob": ["**/*.rs"], "message": "unwrap", "suggestion": "?"}]}),
        encoding="utf-8")
    proc = subprocess.run(
        ["node", str(project / ".devgate" / "scripts" / "guardrails-scan.mjs"),
         "--root", str(project), "--rules", str(rules)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO))
    return proc.returncode, proc.stderr + proc.stdout


def test_a_single_line_cfg_test_opener_blanks_only_its_module(tmp_path):
    """Scenario 'single-line module opener': `#[cfg(test)] mod tests {` on
    one line — the module's line is silent and the production lines around it
    are reported with their REAL line numbers."""
    src = (
        "fn prod1() { let a = x.unwrap(); }\n"          # line 1: violation
        "#[cfg(test)] mod tests {\n"                    # line 2: single-line opener
        "\tfn t() { let z = v.unwrap(); }\n"            # line 3: inside — silent
        "}\n"                                           # line 4
        "fn prod2() { let b = y.unwrap(); }\n"          # line 5: violation
    )
    code, out = _scan_rs(tmp_path, src)
    assert code == 1, out
    assert "api/h.rs:1" in out, f"production line 1 must be reported: {out}"
    assert "api/h.rs:5" in out, \
        f"production line 5 — AFTER the module — must stay gated: {out}"
    assert "api/h.rs:3" not in out, f"the test module must stay silent: {out}"


def test_the_following_line_opener_blanks_only_its_module(tmp_path):
    """The requirement's other opener form: the module opens on the line
    following the attribute."""
    src = (
        "fn prod1() { let a = x.unwrap(); }\n"          # line 1
        "#[cfg(test)]\n"                                # line 2
        "mod tests {\n"                                 # line 3
        "\tfn t() { let z = v.unwrap(); }\n"            # line 4: inside — silent
        "}\n"                                           # line 5
        "fn prod2() { let b = y.unwrap(); }\n"          # line 6
    )
    code, out = _scan_rs(tmp_path, src)
    assert code == 1, out
    assert "api/h.rs:1" in out, out
    assert "api/h.rs:6" in out, f"production after the module must stay gated: {out}"
    assert "api/h.rs:4" not in out, f"the test module must stay silent: {out}"


def test_an_out_of_line_cfg_test_declaration_does_not_blank_production(tmp_path):
    """`#[cfg(test)] mod tests;` has no body — production code after the
    declaration is outside the module and must stay gated."""
    src = (
        "fn prod1() { let a = x.unwrap(); }\n"          # line 1
        "#[cfg(test)]\n"                                # line 2
        "mod tests;\n"                                  # line 3
        "fn prod2() { let b = y.unwrap(); }\n"          # line 4
    )
    code, out = _scan_rs(tmp_path, src)
    assert code == 1, out
    assert "api/h.rs:1" in out, out
    assert "api/h.rs:4" in out, \
        f"a declaration without a body must not blank production: {out}"


# --- gate-size-01 -----------------------------------------------------------


def _write_lines(path: Path, lines: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"x{i} = {i}\n" for i in range(lines)), encoding="utf-8")


def test_every_requirement_naming_form_is_judged_at_test_hard(tmp_path):
    """The requirement's exact naming list — `test_*.py`, `*_test.py`,
    `_test.go`, `*.test.*`, `*.spec.*`, `*_test.rs` — at 550 lines is under
    TEST_HARD (600) and must NOT be flagged, while a non-test file of the
    same size is flagged at SRC_HARD (500). Scenario 'pytest file over source
    limit' generalised to the whole list."""
    tests = tmp_path / "tests"
    names = ["test_big.py", "thing_test.py", "thing_test.go",
             "thing.test.go", "thing.spec.go", "thing_test.rs"]
    for name in names:
        _write_lines(tests / name, 550)
    _write_lines(tests / "helper.py", 550)

    issues = check_file_sizes(tmp_path, ["tests"])
    flagged = {i["file"]: i for i in issues if "lines" in i}
    assert set(flagged) == {"tests/helper.py"}, \
        f"only the non-test file may be flagged: {flagged}"
    assert flagged["tests/helper.py"]["hard"] == 500, flagged


def test_a_test_naming_form_in_a_test_directory_stays_under_test_hard_at_550(tmp_path):
    """Scenario 'pytest file over source limit' verbatim: tests/test_big.py
    has 550 lines — evaluated against TEST_HARD (600), not SRC_HARD (500)."""
    _write_lines(tmp_path / "tests" / "test_big.py", 550)
    _write_lines(tmp_path / "test" / "thing_test.rs", 550)
    issues = check_file_sizes(tmp_path, ["tests", "test"])
    assert issues == [], f"550 lines is under TEST_HARD: {issues}"


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

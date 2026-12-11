"""Behavioral controls for requirement identity inventory validation."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/spec_id_inventory.py"
spec = importlib.util.spec_from_file_location("spec_id_inventory", SCRIPT)
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)


def write_spec(root: Path, blocks: str) -> None:
    path = root / "openspec/specs/demo/spec.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# demo\n## Requirements\n" + blocks, encoding="utf-8")


def check(root: Path, cli_names: list[str]) -> list[str]:
    local, _local_ids, errors = inventory.canonical_inventory(root)
    return inventory.validate(local, {"demo": cli_names}, errors)


def test_cli_identity_prefers_the_name_key():
    assert inventory.cli_identity({"name": "first", "text": "x"}) == "first"


def test_cli_identity_falls_back_to_the_text_id_marker():
    # The hub's CLI shape (openspec 1.13+): requirements carry text +
    # scenarios, no name — the text starts at the id marker the convention
    # pins directly under the heading (the old req["name"] KeyError'd the
    # whole gate on this shape, G8).
    assert inventory.cli_identity(
        {"text": "<!-- id: demo-01 -->\nThe requirement text."}) == "demo-01"


def test_cli_identity_is_none_when_neither_carries_one():
    assert inventory.cli_identity({"text": "prose with no marker"}) is None
    assert inventory.cli_identity({}) is None


def test_cli_axis_separates_ids_from_headings():
    assert inventory.cli_axis({"demo": ["demo-01", "demo-02"]}) == "id"
    assert inventory.cli_axis({"demo": ["first SHALL run"]}) == "name"
    assert inventory.cli_axis({}) == "id"  # vacuous: nothing to contradict


def test_validate_ids_reports_the_capability_and_both_lists():
    errors = inventory.validate_ids({"demo": ["demo-01"]},
                                    {"demo": ["demo-02"]}, ["err"])
    assert any("demo: CLI requirement ids" in e and "demo-02" in e for e in errors)
    assert "err" in errors
    assert inventory.validate_ids({"demo": ["demo-01"]},
                                  {"demo": ["demo-01"]}, []) == []


def test_inventory_matches_cli_and_has_unique_ids(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n\n"
               "### Requirement: second\n<!-- id: demo-02 -->\n")
    assert check(tmp_path, ["first", "second"]) == []


def test_missing_id_fails_with_heading(tmp_path):
    write_spec(tmp_path, "### Requirement: first\nNo ID\n")
    errors = check(tmp_path, ["first"])
    assert any("demo: first" in error and "missing ID marker" in error for error in errors)


def test_malformed_placeholder_fails_with_heading(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: ... -->\n")
    errors = check(tmp_path, ["first"])
    assert any("demo: first" in error and "malformed" in error for error in errors)


def test_duplicate_id_fails_with_both_headings(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n\n"
               "### Requirement: second\n<!-- id: demo-01 -->\n")
    errors = check(tmp_path, ["first", "second"])
    assert any("duplicate ID 'demo-01'" in error and "demo: first" in error for error in errors)


def test_extra_id_fails_with_inventory_mismatch(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n\n<!-- id: stray-01 -->\n")
    errors = check(tmp_path, ["first"])
    assert any(error == "demo: extra ID marker outside a requirement heading" for error in errors)


def test_second_marker_is_reported_as_extra(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n<!-- id: stray-01 -->\n")
    errors = check(tmp_path, ["first"])
    assert any("extra ID marker outside a requirement heading" in error for error in errors)


def test_misplaced_marker_does_not_satisfy_heading(tmp_path):
    write_spec(tmp_path, "### Requirement: first\nProse before the marker.\n<!-- id: demo-01 -->\n")
    errors = check(tmp_path, ["first"])
    assert any("immediately below" in error for error in errors)
    assert any("extra ID marker" in error for error in errors)


def test_fenced_literal_id_example_is_ignored(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n\n"
               "```markdown\n<!-- id: ... -->\n```\n")
    assert check(tmp_path, ["first"]) == []


def test_fenced_marker_is_prose_to_both_parsers(tmp_path):
    # The code-span mask (spec_discovery._mask_code_spans, the game-daily-04
    # phantom class) treats a marker quoted in a fenced block as prose: the
    # shared parser and the fence-aware heading parser AGREE, so no false
    # disagreement is reported. Pre-mask the shared parser read the fenced
    # marker and this control pinned the disagreement.
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n\n"
               "```markdown\n<!-- id: example-01 -->\n```\n")
    errors = check(tmp_path, ["first"])
    assert not any("shared parser IDs" in error for error in errors)


def test_unclosed_marker_is_reported_as_malformed(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01\n")
    errors = check(tmp_path, ["first"])
    assert any("unclosed ID marker" in error for error in errors)


def test_unclosed_standalone_marker_outside_requirement_fails(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n\n<!-- id: stray-01\n")
    errors = check(tmp_path, ["first"])
    assert any("unclosed extra ID marker" in error for error in errors)


def test_draft_requirement_is_excluded_from_shared_comparison(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n"
               "<!-- draft: unreviewed -->\nDraft text.\n")
    assert check(tmp_path, ["first"]) == []


def test_cli_heading_mismatch_fails_with_capability(tmp_path):
    write_spec(tmp_path, "### Requirement: first\n<!-- id: demo-01 -->\n")
    errors = check(tmp_path, ["different"])
    assert any("demo: CLI headings" in error for error in errors)

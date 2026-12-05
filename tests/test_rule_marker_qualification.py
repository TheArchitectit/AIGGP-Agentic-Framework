# // spec: rule-marker-01
"""Qualification controls for language-aware spec markers and scaffolding.

DG02-U-097 (batch 009) recorded the gap: "Language-specific scaffold syntax
and the historical accepted receipt need proof." The existing traceability
tests prove gate recognition for several languages and blocking mode; these
controls bind the requirement's two clauses per language:

  * the gate recognizes the marker in each scanned language's comment syntax
    (`//`, `#`, `--`) and counts the requirement covered in BLOCKING mode —
    for every one of the three syntaxes, not just one;
  * the generated scaffolding instructs implementers in the TARGET FILE's own
    syntax: a finding whose affected file is a `.py` file is instructed with
    `# spec: <id>` for that file — never `// spec: <id>` — while a `.rs` file
    is instructed with `// spec: <id>`, and a `.sql` file with `-- spec: <id>`.

Real components: the real spec_traceability gate (subprocess) and the real
findings_to_spec renderer.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

from findings_to_spec import render_requirement  # noqa: E402

GATE = REPO / "scripts" / "spec_traceability.py"

SPEC = """\
## ADDED Requirements
### Requirement: Router resolves config
<!-- id: router-req-01 -->
The router shall load config at startup.

#### Scenario: cold start
- **WHEN** the router starts with a valid config file
- **THEN** it binds the configured port
"""


def _run(root: Path, *args):
    return subprocess.run(
        [sys.executable, str(GATE), "--root", str(root), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# --- gate recognition, one control per comment syntax ----------------------


def _gate_case(tmp_path, source_rel, marker_line):
    root = tmp_path
    _write(root / "openspec/specs/router/spec.md", SPEC)
    _write(root / "openspec/gate-config.json",
           json.dumps({"default_mode": "blocking", "specs": {}}))
    _write(root / source_rel, (marker_line + "\n") if marker_line else "pass\n")
    return _run(root)


def test_a_python_hash_marker_counts_in_blocking_mode(tmp_path):
    """Scenario 'Python marker', verbatim."""
    covered = _gate_case(tmp_path, "router/src/loader.py", "# spec: router-req-01")
    assert covered.returncode == 0, covered.stdout
    assert "1/1 requirements covered" in covered.stdout, covered.stdout
    missing = _gate_case(tmp_path, "router/src/loader.py", None)
    assert missing.returncode == 1, missing.stdout


def test_a_js_slash_marker_counts_in_blocking_mode(tmp_path):
    covered = _gate_case(tmp_path, "router/src/app.js", "// spec: router-req-01")
    assert covered.returncode == 0, covered.stdout
    assert "1/1 requirements covered" in covered.stdout, covered.stdout
    missing = _gate_case(tmp_path, "router/src/app.js", None)
    assert missing.returncode == 1, missing.stdout


def test_a_sql_dash_marker_counts_in_blocking_mode(tmp_path):
    covered = _gate_case(tmp_path, "router/db/schema.sql", "-- spec: router-req-01")
    assert covered.returncode == 0, covered.stdout
    assert "1/1 requirements covered" in covered.stdout, covered.stdout
    missing = _gate_case(tmp_path, "router/db/schema.sql", None)
    assert missing.returncode == 1, missing.stdout


# --- scaffolding in the target file's own syntax ---------------------------


def _finding(files):
    return {"origin": "scan", "source_id": "PREVENT-X-1", "category": "scan",
            "severity": "error", "title": "a known bug", "root_cause": "",
            "prevention": "", "status": "active", "files": files,
            "lines": [1]}


def _lines_naming(text: str, path: str):
    return [ln for ln in text.splitlines() if path in ln]


def _assert_own_syntax(text: str, path: str, comment: str, req_id: str):
    own_prefix = f"{comment} spec:"
    own = f"{own_prefix} {req_id}"
    own_lines = [ln for ln in _lines_naming(text, path) if own in ln]
    assert own_lines, (
        f"the scaffold must instruct {path} in its own syntax ({own!r}):"
        f"\n{text}")
    for other in ("// spec:", "# spec:", "-- spec:"):
        if other == own_prefix:
            continue
        for ln in _lines_naming(text, path):
            assert other not in ln, (
                f"the instruction for {path} must not present {other!r} as its"
                f" marker: {ln}")


def test_a_python_file_is_instructed_in_python_syntax(tmp_path):
    text = render_requirement(_finding(["src/x.py"]), "lang-req-01")
    _assert_own_syntax(text, "src/x.py", "#", "lang-req-01")


def test_a_rust_file_is_instructed_in_slash_syntax(tmp_path):
    text = render_requirement(_finding(["src/x.rs"]), "lang-req-01")
    _assert_own_syntax(text, "src/x.rs", "//", "lang-req-01")


def test_a_sql_file_is_instructed_in_dash_syntax(tmp_path):
    text = render_requirement(_finding(["db/x.sql"]), "lang-req-01")
    _assert_own_syntax(text, "db/x.sql", "--", "lang-req-01")


def test_a_shell_file_is_instructed_in_hash_syntax(tmp_path):
    text = render_requirement(_finding(["scripts/x.sh"]), "lang-req-01")
    _assert_own_syntax(text, "scripts/x.sh", "#", "lang-req-01")


def test_each_affected_file_is_instructed_in_its_own_syntax(tmp_path):
    """A finding spanning languages: every affected file gets ITS syntax."""
    text = render_requirement(_finding(["src/x.py", "src/y.rs", "db/z.sql"]),
                              "lang-req-01")
    _assert_own_syntax(text, "src/x.py", "#", "lang-req-01")
    _assert_own_syntax(text, "src/y.rs", "//", "lang-req-01")
    _assert_own_syntax(text, "db/z.sql", "--", "lang-req-01")
    # The requirement id is present exactly as the marker to add.
    assert "lang-req-01" in text


def test_the_scaffold_never_leaves_the_marker_id_empty(tmp_path):
    text = render_requirement(_finding(["src/x.py"]), "lang-req-01")
    assert re.search(r"[#] spec: lang-req-01", text), text
    assert "spec:  " not in text and "spec:`" not in text, text


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

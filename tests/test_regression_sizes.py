#!/usr/bin/env python3
# spec: gate-size-01
"""Fixture-based tests for the file-size gate's scope + classification.

Satisfies the prevention_rule recorded in FAIL-f6228dda: "scope lists and
matchers need a self-test that feeds them a file they MUST flag". A size gate
that evaluates no test file reports '0 over hard limit' — green that inspected
nothing. These tests call check_file_sizes' own API with known-oversize
fixtures and assert what the gate evaluates, at which limit, and under which
classification.

Runnable two ways (DevGate's run-tests.mjs discovers test_*.py via pytest, and
this file also works standalone with plain asserts):

    python3 tests/test_regression_sizes.py     # standalone
    pytest tests/test_regression_sizes.py      # via run-tests.mjs
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from regression_sizes import (  # noqa: E402
    SRC_HARD,
    TEST_HARD,
    check_file_sizes,
    check_scope_coverage,
    print_file_size_report,
)


def _write_fixture(root: Path, rel_path: str, line_count: int) -> Path:
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(f"value_{i} = {i}" for i in range(line_count)) + "\n",
                    encoding="utf-8")
    return path


def _write_sh_fixture(root: Path, rel_path: str, line_count: int) -> Path:
    """A shell fixture. The gate counts lines and does not read the language,
    but a fixture that claims to be a shell script should be one — a reader
    who checks 'does this really exercise .sh?' should get a yes."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"true  # line {i}" for i in range(line_count - 1))
    path.write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
    return path


def _write_zig_fixture(root: Path, rel_path: str, line_count: int) -> Path:
    """A Zig fixture. The gate counts lines and never reads the language, but a
    fixture that claims to be Zig should be Zig — a reader checking "does this
    really exercise .zig?" should get a yes."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"const value_{i}: u32 = {i};" for i in range(line_count - 1))
    path.write_text(f'const std = @import("std");\n{body}\n', encoding="utf-8")
    return path


def _write_html_fixture(root: Path, rel_path: str, line_count: int) -> Path:
    """An HTML fixture. The gate counts lines and never parses the language, but
    a fixture claiming to be HTML should be HTML -- a reader checking "does this
    really exercise .html?" should get a yes."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"  <p>line {i}</p>" for i in range(line_count - 3))
    path.write_text(f"<!DOCTYPE html>\n<html>\n{body}\n</html>\n", encoding="utf-8")
    return path


def _write_mjs_fixture(root: Path, rel_path: str, line_count: int) -> Path:
    """An ES-module fixture. The gate counts lines and never parses the
    language, but a fixture claiming to be `.mjs` should be one -- a reader
    checking "does this really exercise .mjs?" should get a yes."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"const value{i} = {i};" for i in range(line_count - 2))
    path.write_text(f"import fs from 'node:fs';\n{body}\nexport default {{}};\n",
                    encoding="utf-8")
    return path


def _write_css_fixture(root: Path, rel_path: str, line_count: int) -> Path:
    """A stylesheet fixture -- same reasoning as the HTML one."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f".rule-{i} {{ color: #000; }}" for i in range(line_count))
    path.write_text(body + "\n", encoding="utf-8")
    return path


def _write_scope(root: Path, scope: dict) -> Path:
    """<root>/.devgate/.guardrails/scope.json -- a submodule layout, built.

    The scope-list checks below used to assert against SOURCE_DIRS resolved
    from the LIVE checkout. That measures the checkout, not the contract: run
    vendored as <host>/.devgate with a consumer's `source_dirs: ["."]` overlay,
    SOURCE_DIRS is correctly `["."]` and every one of those checks is red --
    in exactly the layout every consumer runs. This helper builds the tree the
    test means to describe, so the candidate list and the walk are pinned
    whatever the surrounding checkout looks like. Same shape as
    tests/test_gate_common.py:_scope_layout.
    """
    dg = root / ".devgate"
    (dg / ".guardrails").mkdir(parents=True, exist_ok=True)
    (dg / ".guardrails" / "scope.json").write_text(json.dumps(scope), encoding="utf-8")
    return dg


def test_oversize_test_file_is_flagged_at_test_hard():
    """MUST-flag: a TEST_HARD+1-line pytest file is a blocking violation."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_fixture(root, "tests/test_giant.py", TEST_HARD + 1)
        issues = check_file_sizes(root, ["tests"])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert len(hard) == 1, f"oversize test file not flagged: {issues}"
        v = hard[0]
        assert v["file"] == "tests/test_giant.py", v
        assert v["lines"] == TEST_HARD + 1, v
        assert v["hard"] == TEST_HARD, (
            f"evaluated at hard={v['hard']}, not TEST_HARD — test classification is broken"
        )
        assert v["severity"] == "error", v


def test_gate_really_evaluates_the_directory():
    """The scan above must come from evaluating the fixture, not an empty pass."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_fixture(root, "tests/test_giant.py", TEST_HARD + 1)
        flagged = check_file_sizes(root, ["tests"])
        (root / "tests" / "test_giant.py").unlink()
        clean = check_file_sizes(root, ["tests"])
        assert flagged, "gate reported nothing for a known-oversize fixture"
        assert clean == [], f"unrelated finding leaked: {clean}"


def test_pytest_file_over_source_limit_stays_under_test_hard():
    """gate-size-01 scenario: 550-line tests/test_big.py -> TEST_HARD, not SRC_HARD."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_fixture(root, "tests/test_big.py", 550)
        issues = check_file_sizes(root, ["tests"])
        assert issues == [], (
            f"550-line test file flagged at {issues} — misclassified against SRC_HARD"
        )


def test_non_test_file_at_same_size_is_flagged_at_src_hard():
    """Matcher contrast: classification, not size, separates the two fixtures."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_fixture(root, "tests/test_501.py", SRC_HARD + 1)
        _write_fixture(root, "scripts/helper.py", SRC_HARD + 1)
        issues = check_file_sizes(root, ["tests", "scripts"])
        by_file = {i["file"]: i for i in issues}
        assert "tests/test_501.py" not in by_file, (
            f"pytest file evaluated at source limits: {by_file}"
        )
        assert "scripts/helper.py" in by_file, f"oversize source not flagged: {issues}"
        assert by_file["scripts/helper.py"]["hard"] == SRC_HARD, by_file


def test_oversize_shell_script_is_flagged_at_src_hard():
    """MUST-flag, and the reason this gate's shell scope exists (FAIL-8f9249ca):
    SOURCE_EXTENSIONS named
    sixteen languages and none of them was the one this repository's
    fleet-side scripts are written in. `scripts/` was walked, the `.sh` files
    inside it were not sized, and `scripts/runner-enroll.sh` reached 589 lines
    against a 500-line limit with the gate reporting nothing — the same shape
    as FAIL-f6228dda, where the scope list silently excluded a directory."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_sh_fixture(root, "scripts/giant.sh", SRC_HARD + 1)
        issues = check_file_sizes(root, ["scripts"])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert len(hard) == 1, f"oversize shell script not flagged: {issues}"
        v = hard[0]
        assert v["file"] == "scripts/giant.sh", v
        assert v["lines"] == SRC_HARD + 1, v
        assert v["hard"] == SRC_HARD, (
            f"evaluated at hard={v['hard']}, not SRC_HARD: {v}")
        assert v["severity"] == "error", v


def test_a_shell_test_file_is_judged_at_the_test_limit():
    """The `test_*` prefix convention is not a Python fact — it is how a test
    file is named. Adding `.sh` to the scope without it would judge a shell
    test at SRC_HARD while its Python sibling gets TEST_HARD, which is the
    inconsistency this extension is the one moment to avoid introducing."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_sh_fixture(root, "tests/test_big.sh", 550)
        issues = check_file_sizes(root, ["tests"])
        assert issues == [], (
            f"550-line shell test flagged at {issues} — misclassified against SRC_HARD"
        )
        _write_sh_fixture(root, "tests/test_giant.sh", TEST_HARD + 1)
        issues = check_file_sizes(root, ["tests"])
        assert [i["file"] for i in issues] == ["tests/test_giant.sh"], (
            f"the shell-test fixtures produced other findings: {issues}")
        assert issues[0]["hard"] == TEST_HARD, issues[0]


def test_oversize_zig_file_is_flagged_at_src_hard():
    """MUST-flag. `.zig` was absent from SOURCE_EXTENSIONS entirely, so a Zig
    project's whole source tree went unsized while this gate reported a clean
    "0 over hard limit" — green that inspected nothing, the gate-vacuous-01
    shape. This is the MUST-flag arm of that fix: a file the gate is now
    responsible for, asserted at the limit it must be judged against."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_zig_fixture(root, "src/giant.zig", SRC_HARD + 1)
        issues = check_file_sizes(root, ["src"])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert len(hard) == 1, f"oversize zig file not flagged: {issues}"
        v = hard[0]
        assert v["file"] == "src/giant.zig", v
        assert v["lines"] == SRC_HARD + 1, v
        assert v["hard"] == SRC_HARD, (
            f"evaluated at hard={v['hard']}, not SRC_HARD: {v}")
        assert v["severity"] == "error", v


def test_a_zig_test_file_is_judged_at_the_test_limit():
    """Adding `.zig` to the scope WITHOUT the naming convention would judge a Zig
    test file at SRC_HARD while a Go test file at the same size got TEST_HARD --
    the FAIL-8f9249ca inconsistency, one language later.

    Two conventions, both already established for other languages: the `_test`
    infix (as in `_test.go`, `_test.py`) and the `test_` prefix (as in
    `test_*.py`, `test_*.sh`). Both are asserted, because a convention that is
    not asserted is a convention that silently stops holding."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # 550 lines: over SRC_HARD, under TEST_HARD. Must be SILENT.
        _write_zig_fixture(root, "src/big_test.zig", 550)
        issues = check_file_sizes(root, ["src"])
        assert issues == [], (
            f"550-line zig test flagged at {issues} -- misclassified against SRC_HARD"
        )
        # Over TEST_HARD: flagged, and flagged AT TEST_HARD.
        _write_zig_fixture(root, "src/giant_test.zig", TEST_HARD + 1)
        issues = check_file_sizes(root, ["src"])
        assert [i["file"] for i in issues] == ["src/giant_test.zig"], (
            f"the zig-test fixtures produced other findings: {issues}")
        assert issues[0]["hard"] == TEST_HARD, issues[0]
        # The prefix convention must agree with the infix one.
        _write_zig_fixture(root, "src/test_prefix.zig", 550)
        issues = check_file_sizes(root, ["src"])
        assert [i["file"] for i in issues] == ["src/giant_test.zig"], (
            f"test_*.zig judged as source, not as a test: {issues}")


def test_oversize_html_file_is_flagged_at_src_hard():
    """MUST-flag. `.html` was absent from SOURCE_EXTENSIONS, so a single-file
    HTML game -- the whole artifact, in one file -- was never sized while this
    gate reported "0 over hard limit". Same shape as the `.zig` and `.sh` gaps
    (FAIL-8f9249ca, gate-vacuous-01): the scope list omitted the one extension
    the project was actually written in, and a clean report meant nothing.

    Found 2026-09-27 onboarding TheArchitectit/zombie-hero-match, whose entire
    game is one 1683-line index.html.

    NOTE the boundary this does NOT cover: this gate walks SOURCE_DIRS, built
    from a fixed candidate list that does not include the repo ROOT. A game at
    <root>/index.html is therefore still unsized even with `.html` in scope.
    The fixture sits in `src/` because that is what the extension change
    governs; widening the walk to the root is a separate change with its own
    blast radius."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_html_fixture(root, "src/giant.html", SRC_HARD + 1)
        issues = check_file_sizes(root, ["src"])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert len(hard) == 1, f"oversize html file not flagged: {issues}"
        v = hard[0]
        assert v["file"] == "src/giant.html", v
        assert v["lines"] == SRC_HARD + 1, v
        assert v["hard"] == SRC_HARD, (
            f"evaluated at hard={v['hard']}, not SRC_HARD: {v}")
        assert v["severity"] == "error", v


def test_a_small_html_file_is_not_flagged():
    """The other arm. Adding an extension must not make ordinary files noisy --
    a 200-line HTML page is well under SRC_HARD and must stay silent, or the
    rule trains people to ignore it."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_html_fixture(root, "src/page.html", 200)
        issues = check_file_sizes(root, ["src"])
        assert issues == [], f"under-limit html flagged: {issues}"


def test_oversize_es_module_is_flagged_at_src_hard():
    """MUST-flag. `.mjs` was absent from SOURCE_EXTENSIONS, so every `.mjs` gate
    entry point in this repository -- and seven of their tests -- went unsized
    while the gate printed "0 over hard limit". Same shape as the `.sh`, `.zig`
    and `.html` gaps: the scope list omitted the extension the tooling is
    actually written in, so a clean report measured nothing.

    Measured 2026-11-10: 18 tracked `.mjs`/`.cjs`/`.css` files, including
    `scripts/semantic-scan.mjs` (454 lines, under the limit) and
    `scripts/guardrails-scan.mjs` (359)."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_mjs_fixture(root, "scripts/giant.mjs", SRC_HARD + 1)
        issues = check_file_sizes(root, ["scripts"])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert len(hard) == 1, f"oversize ES module not flagged: {issues}"
        v = hard[0]
        assert v["file"] == "scripts/giant.mjs", v
        assert v["lines"] == SRC_HARD + 1, v
        assert v["hard"] == SRC_HARD, (
            f"evaluated at hard={v['hard']}, not SRC_HARD: {v}")
        assert v["severity"] == "error", v


def test_oversize_stylesheet_is_flagged_at_src_hard():
    """MUST-flag. `.css` was absent from SOURCE_EXTENSIONS with `.mjs`/`.cjs`.
    A stylesheet is source the project ships; the gate counts lines and does not
    read the language."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_css_fixture(root, "src/giant.css", SRC_HARD + 1)
        issues = check_file_sizes(root, ["src"])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert len(hard) == 1, f"oversize stylesheet not flagged: {issues}"
        assert hard[0]["hard"] == SRC_HARD, hard[0]


def test_an_es_module_test_file_is_judged_at_the_test_limit():
    """The half that must land with the extension: `.mjs` in scope without
    `.mjs` in TEST_PREFIX_EXTENSIONS judges `tests/test_x.mjs` at SRC_HARD while
    `tests/test_x.py` at the same size gets TEST_HARD -- exactly the
    FAIL-8f9249ca inconsistency, one language later. This repository has three
    such files over SRC_HARD (577, 517 and 463 lines), so the misclassification
    would have fired on the first run."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_mjs_fixture(root, "tests/test_big.mjs", 550)
        issues = check_file_sizes(root, ["tests"])
        assert issues == [], (
            f"550-line ES-module test flagged at {issues} -- misclassified against SRC_HARD"
        )
        _write_mjs_fixture(root, "tests/test_giant.mjs", TEST_HARD + 1)
        issues = check_file_sizes(root, ["tests"])
        assert [i["file"] for i in issues] == ["tests/test_giant.mjs"], (
            f"the ES-module-test fixtures produced other findings: {issues}")
        assert issues[0]["hard"] == TEST_HARD, issues[0]


def test_a_dot_test_es_module_is_judged_at_the_test_limit():
    """The suffix arm: `*.test.mjs` / `*.spec.mjs` are tests by the same
    convention as `*.test.ts`, and endswith() is where that is expressed."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_mjs_fixture(root, "src/thing.spec.mjs", TEST_HARD + 1)
        issues = check_file_sizes(root, ["src"])
        assert len(issues) == 1, issues
        assert issues[0]["hard"] == TEST_HARD, issues[0]


def test_source_dirs_include_test_directories():
    """FAIL-f6228dda scope defect: tests/ must be a candidate, not just hub/scripts.

    Two halves, both layout-independent: the name is on the candidate list,
    and a project that HAS the directory gets it walked. The second half runs
    against a built tree -- a consumer that replaces `source_dirs` with
    `["."]` is using the documented explicit override, not tripping this.
    """
    from gate_common import DEFAULT_SOURCE_DIR_CANDIDATES, load_source_dirs
    for candidate in ("tests", "test"):
        assert candidate in DEFAULT_SOURCE_DIR_CANDIDATES, (
            f"{candidate}/ must be a size-gate candidate "
            f"({DEFAULT_SOURCE_DIR_CANDIDATES})"
        )
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        dg = _write_scope(root, {"skip_dirs": []})
        (root / "tests").mkdir()
        (root / "test").mkdir()
        dirs = load_source_dirs(dg)
        for candidate in ("tests", "test"):
            assert candidate in dirs, (
                f"{candidate}/ exists under the project root but the walk "
                f"skips it -- the size gate never walks test files ({dirs})"
            )


def test_source_dirs_include_the_directory_the_shell_scripts_live_in():
    """Found by the mutation battery, not by a RED: `.sh` in SOURCE_EXTENSIONS
    is inert unless the walk enters scripts/, and nothing asserted that it
    does. `test_source_dirs_include_test_directories` pins tests/ only, so
    dropping "scripts" from the candidate list was uncaught while every shell
    script in this repository — the language this file's scope extension was
    written for — silently stopped being sized. FAIL-f6228dda was a scope list
    drifting from its intent; the scope list needs its own MUST-flag test.

    The tree is built, not demanded of the checkout: "this repository has a
    scripts/ directory" is a fact about whichever repo the framework happens
    to be vendored into, and a consumer without one was reading it as a
    fixture-assumption failure rather than as the contract holding."""
    from gate_common import DEFAULT_SOURCE_DIR_CANDIDATES, load_source_dirs
    assert "scripts" in DEFAULT_SOURCE_DIR_CANDIDATES, (
        f"scripts/ must be a size-gate candidate ({DEFAULT_SOURCE_DIR_CANDIDATES})"
    )
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        dg = _write_scope(root, {"skip_dirs": []})
        (root / "scripts").mkdir()
        dirs = load_source_dirs(dg)
        assert "scripts" in dirs, (
            f"scripts/ exists under the project root but the walk skips it -- "
            f"no shell script in a tree like this is sized ({dirs})"
        )


def test_source_dirs_include_web_and_infra():
    """2026-10-11 gap: `web`/`infra` were absent from the candidate list, so
    web/render3d.js (1470) and web/index.html (685) sat past SRC_HARD while the
    walk never entered web/ — the FAIL-f6228dda shape, one directory short.
    Frontend and infra roots must be candidates even when this repository
    happens not to have them, or the next consumer's game host is invisible.

    The candidate half is unconditional (that is the 2026-10-11 fix). The walk
    half runs against a built tree that has both directories, so it is pinned
    in a standalone clone and in a vendored `.devgate` alike."""
    from gate_common import DEFAULT_SOURCE_DIR_CANDIDATES, load_source_dirs
    for candidate in ("web", "infra"):
        assert candidate in DEFAULT_SOURCE_DIR_CANDIDATES, (
            f"{candidate}/ must be a size-gate candidate "
            f"({DEFAULT_SOURCE_DIR_CANDIDATES})"
        )
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        dg = _write_scope(root, {"skip_dirs": []})
        (root / "web").mkdir()
        (root / "infra").mkdir()
        dirs = load_source_dirs(dg)
        for candidate in ("web", "infra"):
            assert candidate in dirs, (
                f"{candidate}/ exists but the walk skips it ({dirs})"
            )


def test_scope_coverage_flags_uncovered_source_dir():
    """MUST-flag: a top-level dir holding source files but sitting outside the
    walk is reported. This is the class fix — a new source root must not hide
    just because nobody added it to the candidate list. Severity is ERROR
    (2026-11-15): a gap means the walk never entered part of the tree, so a
    green size verdict from a scoped-out tree is unearned — that blind spot
    already reddened main once."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_fixture(root, "src/ok.py", 10)
        _write_fixture(root, "web/engine.js", 10)
        gaps = check_scope_coverage(root, ["src"])
        assert [g["file"] for g in gaps] == ["web/"], gaps
        assert gaps[0]["kind"] == "scope-gap", gaps[0]
        assert gaps[0]["severity"] == "error", gaps[0]
        # Covered, skipped, and submodule dirs are not gaps.
        assert check_scope_coverage(root, ["src", "web"]) == []
        (root / "node_modules").mkdir()
        _write_fixture(root, "node_modules/dep.js", 5)
        assert check_scope_coverage(root, ["src", "web"]) == []
        (root / "vendorish").mkdir()
        (root / "vendorish" / ".git").write_text("gitdir: ../.git/modules/x\n")
        _write_fixture(root, "vendorish/mod.js", 5)
        assert check_scope_coverage(root, ["src", "web"]) == []


def test_size_overrides_raise_the_limit_and_stay_visible():
    """A reasoned override widens hard for one file, never silently. The
    finding keeps the reason so an auditor sees why."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_html_fixture(root, "web/app.html", SRC_HARD + 100)
        overrides = {"web/app.html": {
            "hard": SRC_HARD + 200,
            "reason": "single-file game host; split queued",
        }}
        issues = check_file_sizes(root, ["web"], overrides=overrides)
        assert all(i["kind"] != "hard" for i in issues), issues
        over = [i for i in issues if i["kind"] == "overridden"]
        assert len(over) == 1, issues
        assert over[0]["hard"] == SRC_HARD + 200, over[0]
        assert "split queued" in over[0]["reason"], over[0]
        # Over the raised limit is still a hard error.
        _write_html_fixture(root, "web/toobig.html", SRC_HARD + 300)
        overrides["web/toobig.html"] = {
            "hard": SRC_HARD + 200, "reason": "still not enough"}
        issues = check_file_sizes(root, ["web"], overrides=overrides)
        assert any(i["kind"] == "hard" and i["file"] == "web/toobig.html"
                   for i in issues), issues


def test_scope_empty_report_is_inventory_not_a_blocks_commit_claim():
    """gate-vacuous-01 report arm: on a run whose diff scope evaluated zero
    files, the size summary must not claim "N over hard limit (blocks commit)"
    and oversize files must not be labeled "pre-existing; not touched by this
    diff" — no diff exists to classify them against. This exact green-sounding
    summary on an empty staged set is what let oversize files land."""
    import io
    from contextlib import redirect_stdout
    issues = [
        {"file": "src/big.py", "lines": 700, "hard": 500, "soft": 300,
         "kind": "hard-untouched", "severity": "warning", "reason": None},
        {"file": "src/soft.py", "lines": 400, "hard": 500, "soft": 300,
         "kind": "soft", "severity": "warning", "reason": None},
    ]
    buf = io.StringIO()
    with redirect_stdout(buf):
        print_file_size_report(issues, scope_empty=True)
    out = buf.getvalue()
    assert "blocks commit" not in out, f"vacuous run claimed a commit verdict: {out}"
    assert "pre-existing; not touched by this diff" not in out, (
        f"vacuous run classified files against a nonexistent diff: {out}")
    assert "INVENTORY" in out, f"scope-empty report missing inventory marker: {out}"
    assert "scope empty" in out, f"scope-empty summary missing: {out}"
    # Non-empty scope keeps the honest touched/untouched verdict intact.
    buf2 = io.StringIO()
    with redirect_stdout(buf2):
        print_file_size_report(issues, scope_empty=False)
    out2 = buf2.getvalue()
    assert "0 over hard limit (blocks commit)" in out2, out2
    assert "pre-existing; not touched by this diff" in out2, out2


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ok   {name}")
        except AssertionError as exc:
            failed += 1
            print(f"  FAIL {name}: {exc}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"  ERROR {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())


def test_root_level_source_files_are_sized_even_when_the_walk_is_scoped():
    """FAIL-3619d624: the walk covers SOURCE_DIRS, never the repo ROOT.

    A single-file game at <root>/index.html was invisible while the gate
    reported "0 over hard limit" — the same vacuous-green class as the
    extension gaps (gate-vacuous-01). Directories outside the walk were
    already scope-gap errors; root-level FILES were the remaining blind spot
    (the class fix named in the .html test's NOTE)."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_html_fixture(root, "src/ok.html", 10)
        _write_html_fixture(root, "index.html", SRC_HARD + 1)
        issues = check_file_sizes(root, ["src"])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert [h["file"] for h in hard] == ["index.html"], issues
        assert hard[0]["lines"] == SRC_HARD + 1
        assert hard[0]["severity"] == "error"


def test_root_level_files_are_not_double_counted_when_the_walk_is_root():
    """With source_dirs ['.'] the root is already walked: exactly one finding."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_html_fixture(root, "index.html", SRC_HARD + 1)
        issues = check_file_sizes(root, ["."])
        hard = [i for i in issues if i["kind"] == "hard"]
        assert [h["file"] for h in hard] == ["index.html"], issues

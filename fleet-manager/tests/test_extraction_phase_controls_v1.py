# spec: repo-005-01, repo-005-02
"""Extraction phase A/B controls (REPO-005, DG-02 rows DG02-U-145/146).

Each control runs the real rehearsal against a disposable source tree — no
mocks, no patched scanners:

- Phase A positive: the extracted workspace holds the boundary package and
  exactly the declared build inputs, and the extracted suite passes there.
- Phase A negative: a hidden repository-relative import fails Phase A and the
  output names the import that could not be satisfied.
- Phase A negative: a file the workspace gained beyond the declared build
  inputs fails Phase A naming that file.
- Phase B negative: a core suite that collects nothing is a failure, never a
  green rehearsal (repo-005-02: "A collection that yields no tests SHALL be a
  failure, not a pass").
- Phase B negative: a core module that starts depending on the boundary fails
  collection and names the offending file in the boundary-absent workspace.
- Phase B negative: the boundary cannot leak in through the runner's ambient
  PYTHONPATH (FAIL-91c481cd); the phase pins its search path to its workspace.

The harness mirrors the fixture in test_contracts_v1.py and is deliberately
self-contained so the module survives extraction with the package (REPO-005).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG_ROOT.parent
sys.path.insert(0, str(PKG_ROOT / "scripts"))

import extraction_rehearsal  # noqa: E402

# This suite keeps its own floor instead of joining tests/expected-counts.json:
# that file is generated from the open-core tests/ tree, and this package has to
# survive being extracted (REPO-005) with its tests intact. Bump deliberately.
EXPECTED_TEST_COUNT = 7

# Tool artifacts, never open-core files: the rehearsal's purity check runs
# before the extracted suite, so these caches exist only in the kept workspace.
TOOL_DIRS = {"__pycache__", ".pytest_cache", ".venv", "node_modules", ".mypy_cache"}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fixture_source(root: Path) -> Path:
    """A minimal tree the rehearsal accepts, with a green scan stub."""
    src = root / "src"
    _write(src / "fleet-manager" / "manifest.json", '{"paths": []}\n')
    _write(src / "fleet-manager" / "tests" / "test_fixture.py",
           "def test_extracted_boundary_fixture():\n    assert True\n")
    for rel in extraction_rehearsal.DECLARED_BUILD_INPUTS:
        _write(src / rel, "\n")
    _write(src / "tests" / "test_core_fixture.py",
           "def test_core_fixture_collects():\n    assert True\n")
    _write(src / "scripts" / "guardrails-scan.mjs", "process.exit(0);\n")
    return src


def _run_cli(src: Path, keep: bool = False, extra_env: dict | None = None):
    """Run the public rehearsal CLI on a fixture source; real subprocess.

    The ambient PYTHONPATH is stripped so no boundary copy can leak in from the
    test runner's own environment (REPO-005 is about hidden imports); controls
    that deliberately offer one pass it through ``extra_env``.
    """
    cmd = [sys.executable,
           str(PKG_ROOT / "scripts" / "extraction_rehearsal.py"),
           "--source", str(src)]
    if keep:
        cmd.append("--keep")
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.update(extra_env or {})
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True,
                          text=True, timeout=300, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def _kept_workspace(output: str) -> Path:
    match = re.search(r"workspaces kept at (.+)", output)
    assert match, f"no kept-workspace line in output:\n{output}"
    return Path(match.group(1).strip())


class TestPhaseAStandsAlone(unittest.TestCase):
    """repo-005-01: declared inputs only; hidden imports fail naming them."""

    @unittest.skipUnless(shutil.which("node"),
                         "the positive control needs the required scan")
    def test_the_extracted_workspace_holds_only_the_declared_build_inputs(self):
        root = Path(tempfile.mkdtemp(prefix="phase-controls-"))
        try:
            src = _fixture_source(root)
            rc, output = _run_cli(src, keep=True)
            self.assertEqual(rc, 0, output)
            self.assertIn("[rehearsal] OK", output)
            workspace = _kept_workspace(output) / "a"
            outside = sorted(
                path.relative_to(workspace).as_posix()
                for path in workspace.rglob("*")
                if path.is_file()
                and not path.relative_to(workspace).as_posix().startswith(
                    "fleet-manager/")
                and not TOOL_DIRS.intersection(path.parts)
                and path.suffix != ".pyc"
            )
            self.assertEqual(
                outside, sorted(extraction_rehearsal.DECLARED_BUILD_INPUTS),
                "the extracted workspace gained open-core files beyond the "
                "declared build inputs")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_a_hidden_repository_relative_import_fails_phase_a_naming_it(self):
        root = Path(tempfile.mkdtemp(prefix="phase-controls-"))
        try:
            src = _fixture_source(root)
            # Works in the full tree; the file is not a declared build input,
            # so the extracted copy cannot satisfy the import.
            _write(src / "hub" / "undeclared_helper.py", "VALUE = 1\n")
            _write(src / "fleet-manager" / "tests" / "test_hidden.py",
                   "import hub.undeclared_helper\n"
                   "\n"
                   "def test_hidden():\n"
                   "    assert hub.undeclared_helper.VALUE\n")
            rc, output = _run_cli(src)
            self.assertEqual(rc, 1, output)
            self.assertNotIn("[rehearsal] OK", output)
            self.assertIn("hub.undeclared_helper", output)
            self.assertIn("phase A", output)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_a_file_the_workspace_gained_fails_phase_a_naming_it(self):
        root = Path(tempfile.mkdtemp(prefix="phase-controls-"))
        try:
            src = _fixture_source(root)
            workspace = root / "a"
            _write(workspace / "hub" / "ghost.py", "x = 1\n")
            failures = extraction_rehearsal.phase_a(src, workspace)
            joined = "\n".join(failures)
            self.assertIn("hub/ghost.py", joined)
            self.assertIn("phase A", joined)
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TestPhaseBStandsWithoutTheBoundary(unittest.TestCase):
    """repo-005-02: empty collection fails; boundary-needing core fails."""

    def test_a_core_suite_that_collects_nothing_is_a_failure(self):
        root = Path(tempfile.mkdtemp(prefix="phase-controls-"))
        try:
            src = _fixture_source(root)
            (src / "tests" / "test_core_fixture.py").unlink()
            rc, output = _run_cli(src)
            self.assertEqual(rc, 1, output)
            self.assertNotIn("[rehearsal] OK", output)
            # The empty collection is its own diagnosis, never reported as a
            # boundary dependency failure.
            self.assertIn("collection reported no tests", output)
            self.assertNotIn("cannot be collected without the boundary", output)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_a_core_module_that_needs_the_boundary_fails_naming_the_file(self):
        root = Path(tempfile.mkdtemp(prefix="phase-controls-"))
        try:
            src = _fixture_source(root)
            _write(src / "tests" / "test_needs_boundary.py",
                   "import fleet_manager\n"
                   "\n"
                   "def test_needs_boundary():\n"
                   "    assert fleet_manager is not None\n")
            rc, output = _run_cli(src)
            self.assertEqual(rc, 1, output)
            self.assertNotIn("[rehearsal] OK", output)
            self.assertIn("tests/test_needs_boundary.py", output)
            self.assertIn("cannot be collected without the boundary in ",
                          output)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_the_boundary_cannot_leak_into_phase_b_through_the_environment(self):
        """A core module must not reach the boundary via the runner's env.

        Before this control, Phase B inherited PYTHONPATH wholesale, so an
        outside ``fleet_manager`` package made the boundary-absent proof pass
        green while a core module was importing the boundary (DG-02 row
        DG02-U-146; failure registry FAIL-611db273's family). The rehearsal
        pins the search path to its workspace; this control keeps it honest.
        """
        root = Path(tempfile.mkdtemp(prefix="phase-controls-"))
        try:
            src = _fixture_source(root)
            _write(src / "tests" / "test_needs_boundary.py",
                   "import fleet_manager\n"
                   "\n"
                   "def test_needs_boundary():\n"
                   "    assert fleet_manager is not None\n")
            outside = root / "outside"
            _write(outside / "fleet_manager" / "__init__.py", "")
            rc, output = _run_cli(src, extra_env={"PYTHONPATH": str(outside)})
            self.assertEqual(rc, 1, output)
            self.assertNotIn("[rehearsal] OK", output)
            self.assertIn("tests/test_needs_boundary.py", output)
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TestSuiteFloor(unittest.TestCase):
    def test_this_suite_runs_all_of_its_tests(self) -> None:
        discovered = unittest.defaultTestLoader.loadTestsFromModule(
            sys.modules[__name__]
        )
        self.assertEqual(EXPECTED_TEST_COUNT, discovered.countTestCases())


if __name__ == "__main__":
    unittest.main()

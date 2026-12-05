# spec: repo-003-01, repo-004-01, repo-004-04
"""Measured rejections of the changes the contract suite must refuse.

Each control copies the boundary package plus its declared build inputs into a
throwaway workspace (the extraction shape, REPO-005), applies ONE change, and
runs the real contract suite there. The claim being measured is never "the
suite is unhappy" but "the suite fails for the intended reason": the output
must name the offending path, reason code, import, or frozen file.

These are the DG-02 batch-012 fixture sensitivities, made permanent:

- a consumer-required path the producer cannot satisfy fails the suite
  (repo-004-01, "the core side's minimum changes");
- a consumer-required REASON CODE outside the producer's closed enum fails the
  suite (repo-004-01). Before the outstanding check landed in
  ``test_contracts_v1.py``, this mutation left every test passing — the defect
  DG-02 batch 012 measured and the qualification campaign exists to close;
- an added undeclared open-core import fails the suite and names the new
  import (repo-004-04, "a second core module is imported");
- an in-place v1 shape change fails the suite and names the frozen file
  (repo-003-01, "contracts/v1/ is not edited in place").

No mocks: real copies, real subprocesses, real suite.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG_ROOT.parent
sys.path.insert(0, str(PKG_ROOT / "scripts"))   # extraction_rehearsal (build inputs)

from extraction_rehearsal import DECLARED_BUILD_INPUTS, IGNORE  # noqa: E402

SUITE = "fleet-manager/tests/test_contracts_v1.py"
FIXTURE_REL = "fleet-manager/contracts/v1/fixtures/core-consumer-expectations.json"
SCHEMA_REL = "fleet-manager/contracts/v1/capacity-decision.schema.json"
PROBE_MODULE = "hub.coherence.probe_module"


class ExtractedSuiteControl(unittest.TestCase):
    """One measured mutation per test, each in its own extracted workspace."""

    def setUp(self):
        self.workspace = Path(tempfile.mkdtemp(prefix="contracts-control-"))
        copied = self.workspace / "fleet-manager"
        shutil.copytree(PKG_ROOT, copied, ignore=IGNORE)
        for rel in DECLARED_BUILD_INPUTS:
            target = self.workspace / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / rel, target)

    def tearDown(self):
        shutil.rmtree(self.workspace, ignore_errors=True)

    def run_suite(self):
        run = subprocess.run(
            [sys.executable, "-I", str(self.workspace / SUITE)],
            cwd=str(self.workspace), capture_output=True, text=True, timeout=600)
        count = re.search(r"^Ran (\d+) tests? in ", run.stderr, re.MULTILINE)
        self.assertIsNotNone(
            count, f"the suite never ran its tests:\n{run.stderr}")
        return run.returncode, int(count[1]), run.stdout + run.stderr

    def producer_reason_codes(self):
        schema = json.loads(
            (self.workspace / SCHEMA_REL).read_text(encoding="utf-8"))
        return set(schema["properties"]["reason"]["properties"]["code"]["enum"])

    # -- the measured rejections -------------------------------------------

    def test_the_unmutated_extracted_suite_passes(self):
        rc, tests, output = self.run_suite()
        self.assertEqual(rc, 0, output)
        self.assertGreaterEqual(tests, 30, output)

    def test_a_consumer_required_path_the_producer_cannot_satisfy_fails_the_suite(self):
        fixture = self.workspace / FIXTURE_REL
        doc = json.loads(fixture.read_text(encoding="utf-8"))
        doc["decision"]["required_paths"].append("batch_probe_field")
        fixture.write_text(json.dumps(doc), encoding="utf-8")

        rc, tests, output = self.run_suite()
        self.assertNotEqual(rc, 0, "a producer document that does not satisfy "
                             "the core consumer's new required path passed the "
                             f"suite (ran {tests} tests)")
        self.assertIn("batch_probe_field", output)

    def test_a_consumer_reason_code_outside_the_producer_enum_fails_the_suite(self):
        code = "batch_probe_reason"
        self.assertNotIn(code, self.producer_reason_codes(),
                         "the probe must stay outside the producer's enum")
        fixture = self.workspace / FIXTURE_REL
        doc = json.loads(fixture.read_text(encoding="utf-8"))
        doc["decision"]["required_reason_codes"].append(code)
        fixture.write_text(json.dumps(doc), encoding="utf-8")

        rc, tests, output = self.run_suite()
        self.assertNotEqual(rc, 0, "a producer document that cannot satisfy "
                             "the core consumer's new required reason code "
                             f"'{code}' passed the suite (ran {tests} tests)")
        self.assertIn(code, output)

    def test_an_added_undeclared_core_import_fails_the_suite_naming_the_import(self):
        probe = self.workspace / "hub" / "coherence" / "probe_module.py"
        probe.write_text('"""An open-core module outside the pinned set."""\n',
                         encoding="utf-8")
        module = self.workspace / "fleet-manager" / "fleet_manager" / "documents.py"
        module.write_text(
            module.read_text(encoding="utf-8")
            + "\nfrom hub.coherence import probe_module\n",
            encoding="utf-8")

        rc, tests, output = self.run_suite()
        self.assertNotEqual(rc, 0, "boundary code importing an open-core "
                             f"module outside the pinned set ({PROBE_MODULE}) "
                             f"passed the suite (ran {tests} tests)")
        self.assertIn(PROBE_MODULE, output)

    def test_an_in_place_v1_shape_change_fails_the_suite_naming_the_frozen_file(self):
        schema_path = self.workspace / SCHEMA_REL
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        schema["properties"]["probe_shape_change"] = {"type": "string"}
        schema_path.write_text(json.dumps(schema), encoding="utf-8")

        rc, tests, output = self.run_suite()
        self.assertNotEqual(rc, 0, "a v1 schema edited in place passed the "
                             f"suite (ran {tests} tests) — a shape change must "
                             "land as contracts/v2/, not in v1")
        self.assertIn("capacity-decision.schema.json", output)


if __name__ == "__main__":
    unittest.main()

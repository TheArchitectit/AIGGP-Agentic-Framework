# spec: repo-003-01, repo-003-02, repo-004-01, repo-004-02, repo-004-03, repo-004-04
"""The v1 contracts are tested in both directions (REPO-004).

Direction 1 — **core producer, Fleet Manager consumer**: the fixture
``fixtures/core-capacity-request.json`` is what core would emit; the Fleet
Manager consumer must accept it, and must refuse every mutation of it with a
named path instead of a crash.

Direction 2 — **Fleet Manager producer, core consumer**: the Fleet Manager
builders must emit documents that satisfy the core side's declared minimum
(``fixtures/core-consumer-expectations.json``) and the schema itself.

Not tested here, and deliberately: the "previous supported contract version"
leg of REPO-004. v1 is the first version, so there is no previous one; the leg
re-opens when ``contracts/v2/`` exists. A test that pretended to cover it today
would be testing a version that does not exist.

No network, no clock coupling, no core test tree: these run from the boundary
package alone (which is also what the extraction rehearsal in 1.3 needs).
"""
import copy
import hashlib
import json
import os
import re
import shutil
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG_ROOT.parent
sys.path.insert(0, str(REPO_ROOT))   # hub.coherence.schemacheck (open core)
sys.path.insert(0, str(PKG_ROOT))    # fleet_manager (this package)

from fleet_manager import contracts  # noqa: E402

FIXTURES = PKG_ROOT / "contracts" / "v1" / "fixtures"

# This suite keeps its own floor instead of joining tests/expected-counts.json:
# that file is generated from the open-core tests/ tree, and this package has to
# survive being extracted (REPO-005) with its tests intact. Bump deliberately.
EXPECTED_TEST_COUNT = 30


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _assignment() -> dict:
    return {
        "assignment_id": "as-2026-10-24-0001",
        "pool": "devgate-linux",
        "host": "ci-host-a",
        "runner_image": "ghcr.io/owner/repo/devgate@sha256:" + "a" * 64,
    }


def _evidence() -> dict:
    return {"digest": "sha256:" + "b" * 64, "location": "docs/qa/receipts/1.json"}


def _refusal(code: str = "capacity") -> dict:
    return {"code": code, "detail": "no warm runner available in the pool"}


def _request() -> dict:
    return contracts.parse("capacity_request",
                           _fixture("core-capacity-request.json"))


def _set(*path, value):
    """Return a mutator that assigns through a path."""
    def mutate(doc):
        node = doc
        for part in path[:-1]:
            node = node[part]
        node[path[-1]] = value
    return mutate


def _drop(*path):
    """Return a mutator that deletes through a path."""
    def mutate(doc):
        node = doc
        for part in path[:-1]:
            node = node[part]
        del node[path[-1]]
    return mutate


def _missing_paths(doc, dotted_paths):
    """Return the dotted paths that do not resolve in ``doc``."""
    missing = []
    for path in dotted_paths:
        node = doc
        for part in path.split("."):
            if not isinstance(node, dict) or part not in node:
                missing.append(path)
                break
            node = node[part]
    return missing


class TestVersionDispatch(unittest.TestCase):
    def test_v1_is_accepted(self):
        doc = _fixture("core-capacity-request.json")
        self.assertEqual(contracts.check_version(doc), 1)
        self.assertEqual(contracts.parse("capacity_request", doc), doc)

    def test_a_future_major_is_refused_and_named(self):
        doc = _fixture("core-capacity-request.json")
        doc["contract_version"] = 2
        with self.assertRaises(contracts.ContractUnsupportedVersion) as ctx:
            contracts.check_version(doc)
        message = str(ctx.exception)
        self.assertIn("2", message)
        self.assertIn("1", message)

    def test_a_missing_version_is_refused_not_crashed(self):
        doc = _fixture("core-capacity-request.json")
        del doc["contract_version"]
        with self.assertRaises(contracts.ContractUnsupportedVersion) as ctx:
            contracts.check_version(doc)
        self.assertIn("missing contract_version", str(ctx.exception))

    def test_a_string_version_is_not_coerced(self):
        doc = _fixture("core-capacity-request.json")
        doc["contract_version"] = "1"
        with self.assertRaises(contracts.ContractUnsupportedVersion):
            contracts.check_version(doc)

    def test_a_v2_document_is_refused_as_a_version_problem_only(self):
        # Not a pile of shape errors from a schema never meant to describe it.
        doc = _fixture("core-capacity-request.json")
        doc["contract_version"] = 2
        doc["future_only_field"] = {"anything": True}
        errors = contracts.validate("capacity_request", doc)
        self.assertEqual(len(errors), 1)
        self.assertIn("contract_version", errors[0])

    def test_a_non_document_is_refused_not_crashed(self):
        for hostile in (None, "not-a-document", ["a", "list"], 7):
            with self.subTest(hostile=hostile):
                errors = contracts.validate("capacity_request", hostile)
                self.assertTrue(errors)
                self.assertIn("contract_version", errors[0])


class TestCoreProducerAgainstFleetConsumer(unittest.TestCase):
    """Direction 1: the fixture core would emit is acceptable here."""

    def test_the_core_producer_fixture_parses(self):
        doc = _fixture("core-capacity-request.json")
        self.assertEqual(contracts.validate("capacity_request", doc), [])

    def test_the_consumer_keys_off_the_request_id_it_was_given(self):
        request = _request()
        decision = contracts.build_capacity_decision(
            request, "assigned", assignment=_assignment())
        self.assertEqual(decision["request_id"], request["request_id"])

    def test_every_recorded_mutation_is_refused_with_a_named_path(self):
        cases = [
            ("missing request_id", _drop("request_id"), "request_id"),
            ("wrong type for concurrency",
             _set("demand", "concurrency", value="1"), "concurrency"),
            ("empty labels", _set("runner", "labels", value=[]),
             "runner.labels"),
            ("trust class outside the enum",
             _set("runner", "trust_class", value="commercial"),
             "trust_class"),
            ("unparseable timestamp",
             _set("created_at", value="yesterday"), "created_at"),
            ("repository without an owner",
             _set("repository", value="REPO"), "repository"),
            ("persistent runner demand",
             _set("demand", "ephemeral", value=False), "ephemeral"),
            ("nested required field missing",
             _drop("workflow", "event"),
             "missing required property 'event'"),
            ("undeclared top-level field",
             _set("priority", value="high"), "unexpected property 'priority'"),
        ]
        for label, mutate, expected in cases:
            with self.subTest(label):
                doc = copy.deepcopy(_fixture("core-capacity-request.json"))
                mutate(doc)
                with self.assertRaises(contracts.ContractInvalid) as ctx:
                    contracts.parse("capacity_request", doc)
                self.assertIn(expected, str(ctx.exception))
                # And the refusal is typed: no KeyError/TypeError leaked out.
                self.assertIsInstance(ctx.exception, contracts.ContractError)


class TestFleetProducerAgainstCoreConsumer(unittest.TestCase):
    """Direction 2: what this package emits satisfies the core side's needs."""

    def setUp(self):
        self.expectations = _fixture("core-consumer-expectations.json")

    def test_assigned_decision_meets_the_core_minimum(self):
        decision = contracts.build_capacity_decision(
            _request(), "assigned", assignment=_assignment())
        self.assertEqual(_missing_paths(
            decision, self.expectations["decision"]["required_paths"]), [])
        self.assertIn(decision["outcome"],
                      self.expectations["decision"]["allowed_outcomes"])
        self.assertEqual(self.expectations["decision"]
                         ["job_path_requires_outcome"], "assigned")

    def test_every_outcome_builds_and_validates(self):
        request = _request()
        self.assertTrue(contracts.build_capacity_decision(
            request, "assigned", assignment=_assignment()))
        for outcome in ("queued", "refused"):
            with self.subTest(outcome=outcome):
                self.assertTrue(contracts.build_capacity_decision(
                    request, outcome, reason=_refusal()))

    def test_unavailable_is_an_explicit_document_not_an_absence(self):
        decision = contracts.build_capacity_decision(
            _request(), "unavailable",
            reason=_refusal("fleet_unavailable"))
        self.assertEqual(decision["outcome"], "unavailable")
        self.assertEqual(decision["reason"]["code"], "fleet_unavailable")
        self.assertIn(decision["reason"]["code"],
                      self.expectations["decision"]["required_reason_codes"])
        # The core side's rule for an absent decision is "unavailable", so the
        # degradation path and the explicit document mean the same thing.
        self.assertEqual(self.expectations["decision"]
                         ["absent_decision_means"], "unavailable")

    def test_every_consumer_required_reason_code_is_satisfiable_by_the_producer(self):
        # The consumer declares, as data, the reason codes the core side
        # branches on. A code the producer cannot emit is a minimum the
        # boundary cannot satisfy — and before this control the suite read
        # green with one (DG-02 batch 012: adding `batch_probe_reason` to the
        # fixture left all tests passing). This is the outstanding check the
        # contracts README names: every required reason, built for real.
        for code in self.expectations["decision"]["required_reason_codes"]:
            with self.subTest(code=code):
                try:
                    decision = contracts.build_capacity_decision(
                        _request(), "refused", reason=_refusal(code))
                except contracts.ContractError as exc:
                    self.fail(
                        f"the core consumer requires reason code {code!r}, "
                        f"which the producer cannot emit: {exc}")
                self.assertEqual(decision["outcome"], "refused")
                self.assertEqual(decision["reason"]["code"], code)

    def test_a_grant_and_an_excuse_in_one_document_is_refused(self):
        with self.assertRaises(contracts.ContractInvalid) as ctx:
            contracts.build_capacity_decision(
                _request(), "assigned",
                assignment=_assignment(), reason=_refusal())
        self.assertIn("$.reason: not allowed", str(ctx.exception))

    def test_a_refusal_without_a_reason_is_refused(self):
        with self.assertRaises(contracts.ContractInvalid) as ctx:
            contracts.build_capacity_decision(_request(), "refused")
        self.assertIn("$.reason: required", str(ctx.exception))

    def test_an_assignment_without_the_assigned_outcome_is_refused(self):
        with self.assertRaises(contracts.ContractInvalid) as ctx:
            contracts.build_capacity_decision(
                _request(), "queued", assignment=_assignment(),
                reason=_refusal())
        self.assertIn("$.assignment: not allowed", str(ctx.exception))

    def test_the_producer_refuses_a_request_it_could_not_have_been_given(self):
        bad = copy.deepcopy(_fixture("core-capacity-request.json"))
        bad["demand"]["ephemeral"] = False
        with self.assertRaises(contracts.ContractInvalid):
            contracts.build_capacity_decision(
                bad, "assigned", assignment=_assignment())

    def test_completed_receipt_meets_the_core_minimum(self):
        receipt = contracts.build_receipt(
            receipt_id="rc-2026-10-24-0001",
            subject={"kind": "runner", "id": "ci-host-a-devgate"},
            operation="enroll",
            outcome="completed",
            actor={"kind": "operator", "id": "owner"},
            evidence=_evidence())
        self.assertEqual(_missing_paths(
            receipt, self.expectations["receipt"]["required_paths"]), [])
        self.assertTrue(self.expectations["receipt"]
                        ["completed_requires_evidence"])

    def test_a_completion_without_evidence_is_not_a_receipt(self):
        with self.assertRaises(contracts.ContractInvalid) as ctx:
            contracts.build_receipt(
                receipt_id="rc-2026-10-24-0002",
                subject={"kind": "runner", "id": "ci-host-a-devgate"},
                operation="enroll",
                outcome="completed",
                actor={"kind": "operator", "id": "owner"})
        self.assertIn("$.evidence: required", str(ctx.exception))

    def test_a_rejected_receipt_needs_no_evidence(self):
        receipt = contracts.build_receipt(
            receipt_id="rc-2026-10-24-0003",
            subject={"kind": "runner", "id": "ci-host-a-devgate"},
            operation="enroll",
            outcome="rejected",
            actor={"kind": "system", "id": "fleet-manager"},
            detail="signature verification failed")
        self.assertNotIn("evidence", receipt)

    def test_a_receipt_digest_that_is_not_sha256_is_refused(self):
        with self.assertRaises(contracts.ContractInvalid) as ctx:
            contracts.build_receipt(
                receipt_id="rc-2026-10-24-0004",
                subject={"kind": "runner", "id": "ci-host-a-devgate"},
                operation="enroll",
                outcome="completed",
                actor={"kind": "operator", "id": "owner"},
                evidence={"digest": "md5:whatever", "location": "x"})
        self.assertIn("digest", str(ctx.exception))


class TestEntitlementIsolation(unittest.TestCase):
    """OD-001: no commercial split in Phase 1 — so a tier is not expressible."""

    FORBIDDEN_KEYS = ("tier", "entitlement", "entitlements", "license",
                      "paid", "plan", "subscription")

    def _walk_keys(self, node, found):
        if isinstance(node, dict):
            for key, value in node.items():
                found.add(key)
                self._walk_keys(value, found)
        elif isinstance(node, list):
            for item in node:
                self._walk_keys(item, found)

    def test_no_v1_schema_declares_a_tier_or_entitlement_field(self):
        keys = set()
        for path in sorted((PKG_ROOT / "contracts" / "v1").glob("*.schema.json")):
            self._walk_keys(json.loads(path.read_text(encoding="utf-8")), keys)
        offending = sorted(keys.intersection(self.FORBIDDEN_KEYS) |
                           {k for k in keys
                            if k.lower() in self.FORBIDDEN_KEYS})
        self.assertEqual(offending, [],
                         "a paid-tier field appeared in a v1 contract: under "
                         "OD-001 the boundary must not be able to express one")

    def test_the_schemas_are_closed_so_an_undeclared_field_cannot_cross(self):
        for kind, name in contracts.SCHEMAS.items():
            with self.subTest(kind):
                schema = json.loads(
                    (PKG_ROOT / "contracts" / "v1" / name).read_text(
                        encoding="utf-8"))
                self.assertIs(schema.get("additionalProperties"), False)


class TestRehearsalDeclaresTheSameBuildInputs(unittest.TestCase):
    """The rehearsal copies exactly what this suite pins as the import surface.

    Two places now say "the package may import these open-core files": the pin
    above, and the extraction rehearsal's build-input list. If they drift, the
    rehearsal would pass by copying a module the package never declared — which
    is the hidden dependency REPO-005 exists to find.
    """

    def test_the_declared_build_inputs_are_the_pinned_import_surface(self):
        sys.path.insert(0, str(PKG_ROOT / "scripts"))
        import extraction_rehearsal  # noqa: E402

        modules = set()
        for rel in extraction_rehearsal.DECLARED_BUILD_INPUTS:
            self.assertTrue((REPO_ROOT / rel).is_file(),
                            f"declared build input {rel} does not exist")
            if rel.endswith(".py"):
                modules.add(rel[:-3].replace("/", "."))
        imported = {m for m in modules if not m.endswith(".__init__")}
        self.assertEqual(imported, TestCoreImportSurfacePinned.ALLOWED)

    def _run_rehearsal_fixture(self, node_exit=None):
        root = Path(tempfile.mkdtemp(prefix="rehearsal-contract-"))
        try:
            (root / "fleet-manager" / "tests").mkdir(parents=True)
            (root / "fleet-manager" / "manifest.json").write_text(
                '{"paths": []}\n', encoding="utf-8")
            (root / "fleet-manager" / "tests" / "test_fixture.py").write_text(
                "def test_extracted_boundary_fixture():\n    assert True\n",
                encoding="utf-8")
            (root / "hub" / "coherence").mkdir(parents=True)
            for rel in ("hub/__init__.py", "hub/coherence/__init__.py",
                        "hub/coherence/schemacheck.py"):
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "test_core_fixture.py").write_text(
                "def test_core_fixture_collects():\n    assert True\n",
                encoding="utf-8")
            (root / "scripts").mkdir()
            scan_exit = 0 if node_exit is None else node_exit
            (root / "scripts" / "guardrails-scan.mjs").write_text(
                f"process.exit({scan_exit});\n", encoding="utf-8")

            bin_dir = root / "bin"
            bin_dir.mkdir()

            env = dict(os.environ)
            if node_exit is None:
                env["PATH"] = str(bin_dir)
            else:
                node = shutil.which("node")
                self.assertIsNotNone(node, "Node is required for scan controls")
                env["PATH"] = str(Path(node).parent)
            proc = subprocess.run(
                [sys.executable, str(PKG_ROOT / "scripts" /
                                     "extraction_rehearsal.py"),
                 "--source", str(root)],
                cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
            return proc.returncode, proc.stdout + proc.stderr
        finally:
            shutil.rmtree(root, ignore_errors=True)

    @unittest.skipUnless(shutil.which("node"),
                         "requires Node for the positive scanner control")
    def test_rehearsal_cli_succeeds_with_nonempty_phase_b_collection(self):
        rc, output = self._run_rehearsal_fixture(node_exit=0)
        self.assertEqual(rc, 0, output)
        self.assertIn("phase B: 1 core tests collect", output)
        self.assertIn("phase B: guardrails scan -> exit 0", output)
        self.assertIn("[rehearsal] OK", output)

    def test_rehearsal_cli_fails_when_node_is_missing(self):
        rc, output = self._run_rehearsal_fixture(node_exit=None)
        self.assertEqual(rc, 1, output)
        self.assertIn("phase B: 1 core tests collect", output)
        self.assertIn("node is unavailable", output)
        self.assertIn("[rehearsal] FAIL", output)

    @unittest.skipUnless(shutil.which("node"),
                         "requires Node for the nonzero scanner control")
    def test_rehearsal_cli_fails_when_scanner_returns_nonzero(self):
        rc, output = self._run_rehearsal_fixture(node_exit=7)
        self.assertEqual(rc, 1, output)
        self.assertIn("phase B: 1 core tests collect", output)
        self.assertIn("guardrails scan -> exit 7", output)
        self.assertIn("[rehearsal] FAIL", output)


class TestV1SurfaceIsFrozen(unittest.TestCase):
    """repo-003-01: a shape change lands in `contracts/v2/`, never in place.

    The schemas are closed, so even an "optional" added field is a shape
    change that v1 consumers must refuse — which means the only compliant
    shape change is a new version directory. Nothing in the schema language
    enforces "v1 is not edited in place"; this pin does. The mutation control
    in ``test_contracts_consumer_controls_v1.py`` measures the rejection on an
    extracted copy, so the pin is demonstrated to fail for its own reason.
    """

    FROZEN_SCHEMA_DIGESTS = {
        "capacity-decision.schema.json":
            "sha256:447a5f22a6256091bce94bc65a93e436dc9c854bd27fa7581e702454f60b2368",
        "capacity-request.schema.json":
            "sha256:76ab249d2a7a4c7a468eae4e4a0eb7942d0d2784f392304b8ed1a10d7f5c70f6",
        "operation-receipt.schema.json":
            "sha256:7ade662067d983dde1fddc96093510aa6cc0d95765f602ccb3f2146c6944e313",
    }

    def test_the_v1_schemas_are_frozen_at_their_published_bytes(self):
        changed = []
        for name, expected in sorted(self.FROZEN_SCHEMA_DIGESTS.items()):
            path = PKG_ROOT / "contracts" / "v1" / name
            actual = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != expected:
                changed.append(f"{name} is {actual}, expected {expected}")
        self.assertEqual(
            changed, [],
            "a v1 schema changed in place — a shape change lands as a new "
            "contracts/v2/ directory with its own fixtures and tests, and "
            f"contracts/v1/ stays unchanged: {changed}")


class TestCoreImportSurfacePinned(unittest.TestCase):
    """Extraction needs a bounded dependency, not a discovered one (REPO-005)."""

    ALLOWED = {"hub.coherence.schemacheck"}

    def test_the_only_core_import_is_the_schema_checker(self):
        imports = set()
        for path in sorted((PKG_ROOT / "fleet_manager").glob("*.py")):
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                from_match = re.match(
                    r"from\s+(hub[\w.]*)\s+import\s+(.+)", stripped)
                if from_match:
                    module, names = from_match.groups()
                    for name in names.split(","):
                        name = name.split(" as ")[0].strip()
                        if name:
                            imports.add(f"{module}.{name}")
                elif re.match(r"import\s+hub", stripped):
                    imports.add(stripped.split()[1].split(" as ")[0])
        self.assertEqual(imports, self.ALLOWED,
                         "the package's open-core import surface changed — "
                         "extraction (REPO-005) has to carry exactly this; "
                         "added or removed imports: "
                         f"{sorted(imports ^ self.ALLOWED)}")


class TestSuiteFloor(unittest.TestCase):
    def test_the_suite_still_has_its_expected_tests(self):
        # Count this module, not the directory: a floor on the directory could
        # pass on a neighbour's tests while this file had shrunk.
        discovered = unittest.defaultTestLoader.loadTestsFromModule(
            sys.modules[__name__]
        )
        count = discovered.countTestCases()
        self.assertGreaterEqual(
            count, EXPECTED_TEST_COUNT, f"suite shrank: {count} < {EXPECTED_TEST_COUNT}"
        )


if __name__ == "__main__":
    unittest.main()

# // spec: coh-3d-01, coh-3d-02, coh-3d-03, coh-3d-04
"""DG-02 qualification controls for the 3D subject and consumer contracts.

Rows DG02-U-112..115 (batch 010) left four named gaps: composite part
mutation/digest results bound to evidence (coh-3d-01), repair invalidation and
exact-subject promotion through the actual downstream promotion consumer
(coh-3d-02), one consumer decision path and the applicable advisory policy end
to end (coh-3d-03), and pinned capture-configuration identity with no evaluator
rendering or simulation (coh-3d-04).

Everything here drives the REAL pipeline: real world bundles and code subjects
built on disk, the real `python -m hub.coherence --request` CLI, the real
canonical profile, and `hub.coherence.attest` — the exact entry the downstream
delivery consumer calls for promotion (`promotion_rehearsal.evaluate` calls
`attest.verify_promotion`). No adapter, evaluator or consumer is mocked. The
consumer decision path under test is one module-level function applied
unchanged to code and 3D results.

The consumer *policy* qualification (coh-int-03/04: central advisory policy,
changed-candidate invalidation, signed-but-unevaluated rejection) is
`qualify-dg02-hub-integration-gaps` task 3.2 and is not duplicated here.
"""
import ast
import inspect
import json
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

from hub.coherence import (  # noqa: E402
    attest,
    canon,
    manifest,
    result,
    schemacheck,
)
from scripts import world_slice_tool as wst  # noqa: E402
from tests.fixtures.coherence import fixtures as fx  # noqa: E402
from tests.test_hub_coherence_3d_slice import (  # noqa: E402
    _build_world_request,
    _run_cli,
)

SIGNER_DOC = fx.signer_set("a" * 64)


def _consumer_advance(result_doc: dict) -> tuple:
    """The one consumer decision path, over the common result contract only.

    Nothing here reads a subject kind, because the result contract carries
    none: subject-kind differences live in the subject manifest. The same
    function object decides code and 3D results.
    """

    decision = result_doc["decision"]
    if decision == "PASS":
        return ("advance", result_doc["subject_digest"])
    if decision == "ADVISORY":
        return ("hold-for-review", None)
    return ("halt", None)


class TestCompositePartIdentity(unittest.TestCase):
    """coh-3d-01: parts individually digestible; identity over the parts."""

    def _bundle(self, tdp: Path) -> tuple:
        subj = tdp / "world"
        wst.build_world_bundle(subj)
        return subj, manifest.build(str(subj), "world-bundle")

    def test_the_composite_digest_is_the_canonical_digest_over_the_part_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            _, built = self._bundle(Path(td))
            kinds = {p["kind"] for p in built["parts"]}
            self.assertEqual(set(manifest.PART_KINDS), kinds)
            for part in built["parts"]:
                with self.subTest(part=part["part_id"]):
                    self.assertRegex(part["digest"], r"^sha256:[0-9a-f]{64}$")
            recomputed = dict(built)
            claimed = recomputed.pop("subject_digest")
            self.assertEqual(
                claimed,
                canon.digest_obj("subject-manifest/v1", recomputed),
                "the composite digest must be the canonical digest over the "
                "manifest including its part list",
            )

    def test_a_part_mutation_changes_identity_and_unbinds_the_prior_result(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            subj, built = self._bundle(tdp)
            prior_request, prior_out, _ = _build_world_request(
                tdp / "prior_run", subj, stage=2)
            prior_code, prior_result = _run_cli(prior_request, prior_out)
            self.assertEqual(result.EXIT_PASS, prior_code)
            self.assertEqual("PASS", prior_result["decision"])
            self.assertEqual(built["subject_digest"],
                             prior_result["subject_digest"])
            # The prior attestation is VALID — it binds D1 and only D1.
            self.assertEqual(
                (True, "ok"), attest.verify_run(str(prior_out), SIGNER_DOC))

            scene = subj / "scenes" / "room.tscn"
            scene.write_bytes(scene.read_bytes() + b"\n")
            rebuilt = manifest.build(str(subj), "world-bundle")
            self.assertNotEqual(built["subject_digest"],
                                rebuilt["subject_digest"])
            self.assertEqual("scenes/room.tscn",
                             manifest.first_mutation(built, str(subj)))

            ok, reason = attest.verify_promotion(
                str(prior_out), SIGNER_DOC, rebuilt["subject_digest"])
            self.assertFalse(ok)
            self.assertEqual("candidate-digest-mismatch", reason)


class TestExactSubjectPromotion(unittest.TestCase):
    """coh-3d-02: repair invalidation through the downstream promotion seam."""

    def test_the_promotion_consumer_refuses_the_old_attestation_and_promotes_only_the_exact_subject(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            d1 = tdp / "d1_subject"
            wst.build_world_bundle(d1, doorway_clear_width_mm=550,
                                   doorway_blocked=True)
            d1_req, d1_out, d1_manifest = _build_world_request(
                tdp / "d1_run", d1, stage=2)
            d1_code, _ = _run_cli(d1_req, d1_out)
            self.assertEqual(result.EXIT_FAIL, d1_code)

            d2 = tdp / "d2_subject"
            wst.apply_bounded_repair(
                d1, d2, repaired_clear_width_mm=1800,
                prior_eval_digest=d1_manifest["subject_digest"],
                run_godot_probe=True,
            )
            d2_req, d2_out, d2_manifest = _build_world_request(
                tdp / "d2_run", d2, stage=2)
            self.assertNotEqual(d1_manifest["subject_digest"],
                                d2_manifest["subject_digest"])
            d2_code, d2_result = _run_cli(d2_req, d2_out)
            self.assertEqual(result.EXIT_PASS, d2_code)
            self.assertEqual("PASS", d2_result["decision"])

            # The pre-repair attestation is a valid signed record of D1's
            # failure; it can never advance the repaired subject.
            ok_d1, reason_d1 = attest.verify_promotion(
                str(d1_out), SIGNER_DOC, d2_manifest["subject_digest"])
            self.assertFalse(ok_d1)
            self.assertEqual("candidate-digest-mismatch", reason_d1)

            # Only the exact subject digest advances; a third digest and the
            # pre-repair digest are both refused by the same seam.
            ok_d2, reason_d2 = attest.verify_promotion(
                str(d2_out), SIGNER_DOC, d2_manifest["subject_digest"])
            self.assertTrue(ok_d2, reason_d2)
            for wrong in (d1_manifest["subject_digest"], "sha256:" + "c" * 64):
                with self.subTest(candidate=wrong[:19]):
                    ok, reason = attest.verify_promotion(
                        str(d2_out), SIGNER_DOC, wrong)
                    self.assertFalse(ok)
                    self.assertEqual("candidate-digest-mismatch", reason)
            self.assertEqual(d2_manifest["subject_digest"],
                             d2_result["subject_digest"])


class TestOneConsumerDecisionPath(unittest.TestCase):
    """coh-3d-03: one schema, one decision path, stage-aware advisory."""

    def _run_code(self, tdp: Path, name: str, stage: int):
        request, out = fx.build_root(
            tdp / f"code_{name}", declared_name="widget-n",
            approved_name="widget", stage=stage)
        return _run_cli(request, out)

    def _run_world(self, tdp: Path, name: str, stage: int, **bundle_kwargs):
        subj = tdp / f"world_{name}"
        wst.build_world_bundle(subj, **bundle_kwargs)
        request, out, _ = _build_world_request(tdp / f"world_run_{name}",
                                               subj, stage=stage)
        return _run_cli(request, out)

    def test_one_decision_path_advances_a_code_pass_and_a_3d_pass(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            code_request, code_out = fx.build_root(tdp / "code_pass", stage=2)
            code_code, code_result = _run_cli(code_request, code_out)
            subj = tdp / "world_pass"
            wst.build_world_bundle(subj)
            world_request, world_out, world_manifest = _build_world_request(
                tdp / "world_run_pass", subj, stage=2)
            world_code, world_result = _run_cli(world_request, world_out)

            self.assertEqual(result.EXIT_PASS, code_code)
            self.assertEqual(result.EXIT_PASS, world_code)
            schema = schemacheck.load("result.schema.json")
            for res in (code_result, world_result):
                self.assertEqual([], schemacheck.validate(res, schema))
            self.assertEqual(set(code_result), set(world_result))
            # The result contract carries no subject kind: the differences
            # live in the subject manifest, not here.
            for res in (code_result, world_result):
                for key in res:
                    self.assertNotIn("kind", key)
            signature = inspect.signature(result.decide)
            self.assertNotIn("kind", signature.parameters)

            self.assertEqual(("advance", code_result["subject_digest"]),
                             _consumer_advance(code_result))
            self.assertEqual(("advance", world_result["subject_digest"]),
                             _consumer_advance(world_result))
            self.assertEqual(world_manifest["subject_digest"],
                             world_result["subject_digest"])

    def test_advisory_acceptance_is_stage_aware_and_kind_blind(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            cases = {}
            cases[("code", 1)] = self._run_code(tdp, "s1", 1)
            cases[("code", 2)] = self._run_code(tdp, "s2", 2)
            cases[("world", 1)] = self._run_world(tdp, "s1", 1,
                                                  doorway_clear_width_mm=550,
                                                  doorway_blocked=True)
            cases[("world", 2)] = self._run_world(tdp, "s2", 2,
                                                  doorway_clear_width_mm=550,
                                                  doorway_blocked=True)
            vision_facts = {
                "vision.north-gate": {
                    "verdict": "blocked-looking-shadow",
                    "observation": "stochastic VLM flagged shadow near arch",
                    "reproducible": False,
                }
            }
            subj = tdp / "world_vision"
            wst.build_world_bundle(subj)
            assertions = wst.room_assertions(include_vision=True,
                                             vision_pinned=False)
            request, out, _ = _build_world_request(
                tdp / "world_run_vision", subj, assertions=assertions,
                stage=4, captured_facts=vision_facts)
            cases[("world", 4)] = _run_cli(request, out)

            expected = {
                ("code", 1): ("ADVISORY", result.EXIT_ADVISORY),
                ("code", 2): ("FAIL", result.EXIT_FAIL),
                ("world", 1): ("ADVISORY", result.EXIT_ADVISORY),
                ("world", 2): ("FAIL", result.EXIT_FAIL),
                ("world", 4): ("ADVISORY", result.EXIT_ADVISORY),
            }
            for key, (code, res) in sorted(cases.items()):
                with self.subTest(kind=key[0], stage=key[1]):
                    self.assertEqual(expected[key], (res["decision"], code))

            # Stage-aware acceptance, applied by ONE consumer path: a
            # violation is advisory (held, never advanced) below the blocking
            # stages and a halt at them, identically for both subject kinds.
            for kind in ("code", "world"):
                self.assertEqual(
                    ("hold-for-review", None),
                    _consumer_advance(cases[(kind, 1)][1]),
                    f"{kind} at stage 1 must be held as advisory",
                )
                self.assertEqual(
                    ("halt", None), _consumer_advance(cases[(kind, 2)][1]))
            # Unpinned advisory at stage 4 never advances and never halts.
            self.assertEqual(("hold-for-review", None),
                             _consumer_advance(cases[("world", 4)][1]))


class TestCaptureIdentity(unittest.TestCase):
    """coh-3d-04: pinned capture identity in results; evaluators never render."""

    def test_the_result_records_which_capture_identity_it_evaluated(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            subj = tdp / "world"
            cfg = wst.default_capture_config(camera_preset="iso-north-v1",
                                             resolution=[1280, 720], seed=1)
            doc = wst.build_world_bundle(subj, doorway_clear_width_mm=550,
                                         doorway_blocked=True, capture_config=cfg)
            built = manifest.build(str(subj), "world-bundle")
            cap_part = next(p for p in built["parts"] if p["kind"] == "capture")
            cap_declared = next(p for p in doc["parts"] if p["kind"] == "capture")
            capture_record = json.loads(
                (subj / cap_declared["path"]).read_text(encoding="utf-8"))
            self.assertEqual(cap_part["capture_config_digest"],
                             capture_record["capture_config_digest"])

            request, out, _ = _build_world_request(tdp / "run", subj, stage=2)
            code, res = _run_cli(request, out)
            self.assertEqual(result.EXIT_FAIL, code)
            self.assertEqual(built["subject_digest"], res["subject_digest"])
            recorded = json.dumps(res["findings"])
            self.assertIn(cap_part["capture_config_digest"], recorded)

    def test_no_evaluator_module_imports_a_renderer_or_a_simulator(self) -> None:
        forbidden = {
            "subprocess", "socket", "os", "pty", "ctypes",
            "opengl", "moderngl", "pygame", "bpy", "godot", "pyrender",
            "panda3d", "vtk", "trimesh",
        }
        for rel in ("hub/coherence/evaluators.py",):
            source = (REPO / rel).read_text(encoding="utf-8")
            tree = ast.parse(source)
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.level == 0 and node.module:
                        imported.add(node.module.split(".")[0])
            with self.subTest(module=rel):
                self.assertEqual(set(), imported & forbidden)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        name = getattr(node.func, "attr", None) \
                            or getattr(node.func, "id", None)
                        self.assertNotIn(
                            name, {"system", "popen", "run", "call",
                                   "check_output", "Popen"},
                            f"{rel}: evaluator calls {name}()")


if __name__ == "__main__":
    unittest.main()

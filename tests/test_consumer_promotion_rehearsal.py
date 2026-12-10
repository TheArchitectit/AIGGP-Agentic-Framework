"""Behavioral controls for the fixture-only consumer promotion rehearsal."""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from hub.coherence import attest, ed25519_vetted, manifest
from tests.fixtures.coherence import fixtures as fx


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (ROOT / "openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/lab"
               / "promotion_rehearsal.py")
spec = importlib.util.spec_from_file_location("promotion_rehearsal", MODULE_PATH)
promotion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(promotion)


class PromotionRehearsalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_temp = tempfile.TemporaryDirectory(prefix="aiggp-sealed-promotion-")
        cls.run_root = Path(cls.run_temp.name)
        cls.files = promotion.artifact_files()
        cls.artifact = promotion.artifact_bytes()
        cls.recovery = promotion.RECOVERY_FIXTURE.read_bytes()
        cls.subject_digest = promotion._subject_digest(cls.files)
        hmac_key = "a" * 64  # separate synthetic key for the repo's real attestation
        cls.signers = fx.signer_set(hmac_key)
        approved = [{"key_id": attest.key_id_for(bytes.fromhex(hmac_key)),
                     "identity": "pilot-signer"}]
        request_path, cls.sealed_run_dir = fx.build_root(
            cls.run_root, stage=2, approved_signers=approved,
            subject_files={name: data.decode("utf-8") for name, data in cls.files.items()})
        subject_root = cls.run_root / "subject"
        for name, data in cls.files.items():
            (subject_root / name).write_bytes(data)
        req = json.loads(request_path.read_text(encoding="utf-8"))
        cls.subject_digest = manifest.build(str(subject_root))["subject_digest"]
        req["subject"]["expected_digest"] = cls.subject_digest
        request_path.write_text(json.dumps(req), encoding="utf-8")
        env = {k: v for k, v in os.environ.items()
               if k not in (attest.SIGNER_KEY_ENV, attest.SIGNER_KEY_ID_ENV,
                            attest.SIGNER_IDENTITY_ENV)}
        env.update(fx.cli_env())
        run = subprocess.run([sys.executable, "-m", "hub.coherence", "--request",
                              str(request_path)], cwd=ROOT, env=env, text=True,
                             capture_output=True, timeout=120, check=False)
        if run.returncode != 0:
            raise AssertionError(f"real coherence fixture failed ({run.returncode}): "
                                 f"{run.stdout}\n{run.stderr}")
        cls.public = ed25519_vetted.public_key(bytes(range(32)))

    @classmethod
    def tearDownClass(cls):
        cls.run_temp.cleanup()

    def setUp(self):
        self.seed = bytes(range(32))  # disposable test-only Ed25519 key material
        self.public = self.__class__.public
        self.now = "2026-12-01T12:00:00Z"
        self.artifact = self.__class__.artifact
        self.recovery = self.__class__.recovery
        self.readback_temp = tempfile.TemporaryDirectory(prefix="aiggp-readback-")
        self.readback_root = Path(self.readback_temp.name)
        (self.readback_root / "consumer-artifact.zip").write_bytes(self.artifact)
        self.temp_receipts = []
        self.candidate = {
            "source_repo": promotion.REPO,
            "source_pr": promotion.PR,
            "source_sha": promotion.HEAD,
            "subject_digest": self.__class__.subject_digest,
            "artifact_sha256": promotion.sha256(self.artifact),
            "recovery_ref": "fixture:recovery-state-v1",
            "recovery_sha256": promotion.sha256(self.recovery),
            "destination": promotion.DESTINATION,
            # Deliberately untrusted; result checks must come from receipt evidence.
            "checks": [{"name": "forged", "result": "success"}],
        }
        self.approval = self.make_approval()
        self.readback = {"destination": promotion.DESTINATION,
                         "artifact_path": "consumer-artifact.zip",
                         "subject_digest": self.__class__.subject_digest}

    def tearDown(self):
        self.readback_temp.cleanup()
        for path in self.temp_receipts:
            path.unlink(missing_ok=True)

    def make_approval(self, **changes):
        approval = {
            "schema": "aiggp.fixture-approval/v1",
            "authority": "test-only-fixture-approver",
            "scope": promotion.REPO,
            "source_sha": promotion.HEAD,
            "subject_digest": self.__class__.subject_digest,
            "artifact_sha256": promotion.sha256(self.artifact),
            "recovery_ref": "fixture:recovery-state-v1",
            "recovery_sha256": promotion.sha256(self.recovery),
            "destination": promotion.DESTINATION,
            "issued_at": "2026-12-01T11:59:30Z",
            "expires_at": "2026-12-01T12:04:30Z",
        }
        approval.update(changes)
        approval["signature_hex"] = ed25519_vetted.sign(
            self.seed, promotion.canonical(approval)).hex()
        return approval

    def evaluate(self, *, candidate=None, approval=None, readback=None,
                 receipt_path=promotion.HOSTED_RECEIPTS,
                 recovery_path=promotion.RECOVERY_FIXTURE, now=None):
        return promotion.evaluate(
            self.candidate if candidate is None else candidate,
            self.approval if approval is None else approval, self.public,
            self.readback if readback is None else readback,
            now=self.now if now is None else now,
            sealed_run_dir=self.__class__.sealed_run_dir,
            readback_root=self.readback_root,
            signer_set=self.__class__.signers, receipt_path=receipt_path,
            recovery_path=recovery_path)

    def test_positive_fixture_is_explicitly_non_authorizing(self):
        result = self.evaluate()
        self.assertEqual(result["verdict"], "FIXTURE_PASS")
        self.assertTrue(result["fixture_only"])
        self.assertFalse(result["production_authorizing"])
        self.assertEqual(result["acceptance"], "OPEN")
        self.assertEqual({r["name"] for r in result["checks"]}, promotion.CHECK_NAMES)
        self.assertNotEqual(result["checks"], self.candidate["checks"])
        self.assertEqual(result["artifact_sha256"], promotion.sha256(self.artifact))
        self.assertEqual(result["readback_sha256"], result["artifact_sha256"])
        self.assertEqual(result["subject_digest"], self.__class__.subject_digest)

    def test_artifact_package_bytes_are_portable_and_reproducible(self):
        package = promotion.artifact_bytes()
        self.assertEqual(promotion.sha256(package), promotion.ARTIFACT_PACKAGE_SHA256)
        self.assertEqual(package, promotion.artifact_bytes())
        with ZipFile(BytesIO(package)) as archive:
            infos = archive.infolist()
            self.assertEqual([item.filename for item in infos], ["README.md", "app.py"])
            self.assertTrue(all(item.create_system == 3
                                and item.date_time == (1980, 1, 1, 0, 0, 0)
                                for item in infos))
            self.assertEqual({item.filename: archive.read(item.filename) for item in infos},
                             promotion.artifact_files())

    def test_rejects_missing_source_receipt(self):
        with self.assertRaisesRegex(promotion.RehearsalRejected, "missing-or-duplicate"):
            with open(promotion.HOSTED_RECEIPTS, encoding="utf-8") as stream:
                data = json.load(stream)
            path = self._write_receipt([r for r in data if r.get("case") != "pass"])
            self.evaluate(receipt_path=path)

    def test_rejects_stale_failed_or_skipped_source_check(self):
        with open(promotion.HOSTED_RECEIPTS, encoding="utf-8") as stream:
            data = json.load(stream)
        for field, value, reason in (
            ("head_sha", "0" * 40, "stale-or-wrong-source"),
            ("app_result", "failure", "failed-or-wrong-source-check"),
            ("skipped", ["a required step"], "source-check-skipped"),
        ):
            changed = copy.deepcopy(data)
            next(r for r in changed if r.get("case") == "pass" and r.get("pr") == 65
                 and r.get("name") == "Synthetic source behavior")[field] = value
            with self.subTest(field=field):
                with self.assertRaisesRegex(promotion.RehearsalRejected, reason):
                    self.evaluate(receipt_path=self._write_receipt(changed))

    def test_rejects_untrusted_candidate_source_and_artifact_digest(self):
        for changes, reason in (
            ({"source_sha": "0" * 40}, "candidate-source-mismatch"),
            ({"subject_digest": "0" * 64}, "candidate-subject-digest-mismatch"),
            ({"artifact_sha256": "0" * 64}, "artifact-bytes-digest-mismatch"),
            ({"destination": "production"}, "candidate-destination-out-of-scope"),
            ({"recovery_sha256": "0" * 64}, "recovery-reference-or-digest-mismatch"),
        ):
            candidate = dict(self.candidate, **changes)
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(promotion.RehearsalRejected, reason):
                    self.evaluate(candidate=candidate)

    def test_repository_verifier_rejects_subject_substitution(self):
        self.assertEqual(attest.verify_promotion(
            str(self.__class__.sealed_run_dir), self.__class__.signers, "0" * 64),
            (False, "candidate-digest-mismatch"))

    def test_rejects_changed_recovery_fixture(self):
        path = self._write_bytes(self.recovery + b"tampered")
        with self.assertRaisesRegex(promotion.RehearsalRejected,
                                    "unapproved-recovery-fixture"):
            self.evaluate(recovery_path=path)

    def test_rejects_wrong_destination_and_wrong_readback_bytes(self):
        with self.assertRaisesRegex(promotion.RehearsalRejected, "readback-destination"):
            self.evaluate(readback={"destination": "fixture://other",
                                    "artifact_path": "consumer-artifact.zip",
                                    "subject_digest": self.__class__.subject_digest})
        (self.readback_root / "consumer-artifact.zip").write_bytes(self.artifact + b"tamper")
        with self.assertRaisesRegex(promotion.RehearsalRejected, "readback-digest"):
            self.evaluate(readback={"destination": promotion.DESTINATION,
                                    "artifact_path": "consumer-artifact.zip",
                                    "subject_digest": self.__class__.subject_digest})

    def test_rejects_unavailable_readback_file(self):
        (self.readback_root / "consumer-artifact.zip").unlink()
        with self.assertRaisesRegex(promotion.RehearsalRejected,
                                    "destination-readback-unavailable"):
            self.evaluate()

    def test_rejects_wrong_approval_scope_and_bad_signature(self):
        wrong_scope = self.make_approval(scope="other/repository")
        with self.assertRaisesRegex(promotion.RehearsalRejected, "approval-scope"):
            self.evaluate(approval=wrong_scope)
        corrupt = dict(self.approval, signature_hex="00" * 64)
        with self.assertRaisesRegex(promotion.RehearsalRejected, "approval-signature-invalid"):
            self.evaluate(approval=corrupt)

    def test_rejects_missing_or_expired_approval(self):
        with self.assertRaisesRegex(promotion.RehearsalRejected, "approval-malformed"):
            promotion.evaluate(self.candidate, None, self.public, self.readback,
                               now=self.now,
                               sealed_run_dir=self.__class__.sealed_run_dir,
                               readback_root=self.readback_root,
                               signer_set=self.__class__.signers)
        expired = self.make_approval(issued_at="2026-12-01T11:00:00Z",
                                     expires_at="2026-12-01T11:05:00Z")
        with self.assertRaisesRegex(promotion.RehearsalRejected, "approval-outside"):
            self.evaluate(approval=expired)
        too_long = self.make_approval(issued_at="2026-12-01T11:59:00Z",
                                      expires_at="2026-12-01T12:30:00Z")
        with self.assertRaisesRegex(promotion.RehearsalRejected, "approval-outside"):
            self.evaluate(approval=too_long)

    def _write_receipt(self, data):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False,
                                         encoding="utf-8") as stream:
            stream.write(json.dumps(data))
            path = Path(stream.name)
        self.temp_receipts.append(path)
        return path

    def _write_bytes(self, data):
        with tempfile.NamedTemporaryFile(mode="wb", suffix=".bin", delete=False) as stream:
            stream.write(data)
            path = Path(stream.name)
        self.temp_receipts.append(path)
        return path


if __name__ == "__main__":
    unittest.main()

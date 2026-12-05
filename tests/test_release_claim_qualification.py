# // spec: coh-assert-03
"""DG02-U-011 row-bound behavioral control for coh-assert-03 (release-claim
binding order).

The sealed disposition recorded "no requirement-specific behavioral test
reference discovered under tests/" and "generic evaluator tests do not close
this gap" — no test in the tree exercised `release_claim_consistency`. This
control drives the REAL binding seam end to end (real package resolution with
real digests, real planner, real evaluator runtime) over the requirement's own
clauses:

- the manifest binds the INNER build-payload digest first (scenario: "a
  manifest for a different build" is VIOLATED with BOTH mismatched digests
  recorded), and the outer subject is a SEPARATE digest (the two claims are
  checked independently);
- a manifest MUST NOT claim the digest of a bundle that contains the manifest
  itself (scenario: the self-referential release manifest is rejected as
  invalid input for the assertion and recorded VIOLATED — per the matrix,
  never SATISFIED).

All fixtures synthetic (R9). No mocks: every call is the shipped code path.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import canon, evaluate, package, plan

PAYLOAD = b"the real build payload bytes\n"
OTHER_BUILD = b"a different build's payload bytes\n"


def _build(td: Path, release_manifest, payload: bytes = PAYLOAD,
           manifest_in_subject: bool = False):
    """Real subject + package roots on disk; every digest is computed from
    the bytes that were actually written."""
    subj = td / "subject"
    (subj / "dist").mkdir(parents=True)
    (subj / "README.md").write_text("# release\n", encoding="utf-8")
    (subj / "dist" / "app.bin").write_bytes(payload)
    if manifest_in_subject:
        (subj / "release-manifest.json").write_text(
            json.dumps(release_manifest), encoding="utf-8")
    assertion = {
        "id": "release.claim", "version": 1,
        "requirement_refs": ["rel-claim-01"], "owner": "release-owner",
        "requirement": "the release manifest binds the build payload digest",
        "subjects": [{"kind": "file", "path": "dist/app.bin"}],
        "evaluator": {"id": "devgate.builtin.release-claim-consistency",
                      "digest": "sha256:" + "c" * 64},
        "parameters": {}, "severity": "high", "dependencies": [],
        "finding_key": ["assertion_id", "subject_location", "violation_class"],
        "evidence": {"retention_days": 1},
    }
    pkg = td / "openspec"
    (pkg / "specs").mkdir(parents=True)
    spec = pkg / "specs" / "release-claim.json"
    spec.write_text(json.dumps(assertion), encoding="utf-8")
    manifest = {
        "schema_version": "devgate.openspec.package/v1",
        "package_id": "com.test.release", "package_version": "2026.12.05",
        "normative_inventory": [{
            "path": "specs/release-claim.json", "kind": "normative",
            "digest": canon.digest_bytes("file/v1", spec.read_bytes())}],
        "imports": [],
    }
    if release_manifest is not None:
        manifest["release_manifest"] = release_manifest
    (pkg / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    return assertion, str(subj), str(pkg)


def _evaluate(assertion, subject_root, pkg_root):
    pkg = package.resolve(pkg_root)
    planned = plan.plan([assertion], [])
    return evaluate.run(planned, pkg, subject_root)


def _classes(out):
    return [f["violation_class"] for f in out["findings"]]


class TestReleaseClaimBindingOrder(unittest.TestCase):

    def _run(self, release_manifest, td, **kw):
        assertion, subject_root, pkg_root = _build(td, release_manifest, **kw)
        return _evaluate(assertion, subject_root, pkg_root)

    def test_a_manifest_for_a_different_build_is_violated_with_both_digests_recorded(self):
        # coh-assert-03 scenario: a valid release manifest whose bound inner
        # payload digest does not match the subject's build payload -> the
        # assertion is VIOLATED and the mismatched digests are recorded.
        claimed = canon.digest_bytes("file/v1", OTHER_BUILD)
        outer = canon.digest_bytes("subject-manifest/v1", b"an outer subject")
        with tempfile.TemporaryDirectory() as td:
            out = self._run({"payload_digest": claimed, "subject_digest": outer},
                            Path(td))
        self.assertEqual(out["ledger"][0]["outcome"], "VIOLATED")
        mismatches = [f for f in out["findings"]
                      if f["violation_class"] == "release-payload-mismatch"]
        self.assertTrue(mismatches,
                        "a manifest bound to another build's payload must be "
                        f"violated; findings: {out['findings']!r}")
        f = mismatches[0]
        self.assertEqual(f["expected"], claimed, "the claimed inner digest")
        self.assertEqual(f["observed"], canon.digest_bytes("file/v1", PAYLOAD),
                         "the subject's real build-payload digest")
        self.assertNotEqual(f["expected"], f["observed"])

    def test_a_manifest_bound_to_the_actual_build_payload_satisfies(self):
        # Negative control (the case that keeps the mismatch check honest):
        # an inner claim matching the real payload bytes and a distinct outer
        # claim is SATISFIED.
        claimed = canon.digest_bytes("file/v1", PAYLOAD)
        outer = canon.digest_bytes("subject-manifest/v1", b"an outer subject")
        with tempfile.TemporaryDirectory() as td:
            out = self._run({"payload_digest": claimed, "subject_digest": outer},
                            Path(td))
        self.assertEqual(out["ledger"][0]["outcome"], "SATISFIED")
        self.assertEqual(out["findings"], [])

    def test_a_self_referential_release_manifest_is_rejected_never_satisfied(self):
        # coh-assert-03 scenario: the manifest sits INSIDE the outer subject
        # ("the bundle containing that manifest") and claims one digest as
        # both its inner payload and that outer subject — the circular claim.
        # "rejected as invalid input for that assertion, recorded UNRESOLVED
        # or VIOLATED per the matrix, never SATISFIED."
        claimed = canon.digest_bytes("file/v1", PAYLOAD)
        with tempfile.TemporaryDirectory() as td:
            out = self._run({"payload_digest": claimed, "subject_digest": claimed},
                            Path(td), manifest_in_subject=True)
        self.assertNotEqual(out["ledger"][0]["outcome"], "SATISFIED",
                            "a circular claim must never read SATISFIED")
        self.assertIn("self-referential-release", _classes(out))

    def test_one_digest_claimed_for_inner_and_outer_is_rejected_anywhere(self):
        # The same circular claim shape is rejected even when the manifest
        # travels in the package rather than the subject: one digest cannot
        # serve as both the inner build payload and the outer subject.
        claimed = canon.digest_bytes("file/v1", PAYLOAD)
        with tempfile.TemporaryDirectory() as td:
            out = self._run({"payload_digest": claimed, "subject_digest": claimed},
                            Path(td))
        self.assertNotEqual(out["ledger"][0]["outcome"], "SATISFIED")
        self.assertIn("self-referential-release", _classes(out))

    def test_the_inner_and_outer_claims_are_checked_independently(self):
        # Binding order (coh-assert-03): the INNER build-payload binding is
        # checked first and on its own — a wrong inner claim is reported even
        # when the outer claim is fine — and the outer subject stays a
        # SEPARATE digest whose circular form is reported even when the inner
        # binding is correct.
        inner_ok = canon.digest_bytes("file/v1", PAYLOAD)
        inner_bad = canon.digest_bytes("file/v1", OTHER_BUILD)
        outer = canon.digest_bytes("subject-manifest/v1", b"an outer subject")
        with tempfile.TemporaryDirectory() as td1:
            out1 = self._run({"payload_digest": inner_bad, "subject_digest": outer},
                             Path(td1))
        self.assertIn("release-payload-mismatch", _classes(out1))
        self.assertNotIn("self-referential-release", _classes(out1))
        with tempfile.TemporaryDirectory() as td2:
            out2 = self._run({"payload_digest": inner_ok, "subject_digest": inner_ok},
                             Path(td2))
        self.assertIn("self-referential-release", _classes(out2))
        self.assertNotIn("release-payload-mismatch", _classes(out2))

    def test_a_missing_release_manifest_is_never_satisfied(self):
        # No manifest means the claim cannot be bound; the outcome is
        # recorded (class selector-empty), never SATISFIED.
        with tempfile.TemporaryDirectory() as td:
            out = self._run(None, Path(td))
        self.assertNotEqual(out["ledger"][0]["outcome"], "SATISFIED")
        self.assertIn("selector-empty", _classes(out))


if __name__ == "__main__":
    unittest.main()

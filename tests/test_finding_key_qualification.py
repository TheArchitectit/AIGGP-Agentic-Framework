# // spec: coh-assert-06
"""DG02-U-014 row-bound behavioral control for coh-assert-06 (finding key
stability).

The sealed disposition recorded "no requirement-specific behavioral test
reference discovered under tests/": the cited generic evaluator suites never
assert the finding-key contract itself. This control drives the REAL evaluator
runtime and the REAL adoption ladder over the requirement's clauses:

- the same assertion violated at the same subject location in two independent
  runs produces the IDENTICAL finding key;
- the key is derived only from deterministic content — assertion ID,
  normalized subject location, violation class (the exact composition is
  asserted, so a timestamp, address or ordering component cannot hide in it);
- distinct violations get distinct keys and identical violations get equal
  keys (the dedupe identity);
- the key is load-bearing for baseline fingerprinting: a finding matching a
  baseline fingerprint is named debt, the same violation class at another
  location is a regression and blocks.

All fixtures synthetic (R9). No mocks: every call is the shipped code path.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import adoption, canon, evaluate, package, plan
from tests.fixtures.coherence import fixtures as fx

OTHERBALL = "# product: otherball\n"


def _build(td: Path):
    """Real subject + package roots; the approved identity is "widget" while
    the subject declares "otherball" — one deterministic identity-mismatch."""
    subj = td / "subject"
    subj.mkdir(parents=True)
    (subj / "README.md").write_text(OTHERBALL, encoding="utf-8")
    assertion = {
        "id": "product.identity", "version": 1,
        "requirement_refs": ["prod-identity-01"], "owner": "portfolio-owner",
        "requirement": "the subject names the approved product",
        "subjects": [{"kind": "file", "path": "README.md"}],
        "evaluator": {"id": "devgate.builtin.identity-consistency",
                      "digest": "sha256:" + "a" * 64},
        "parameters": {"approved_value_ref": "package:product.identity.name"},
        "severity": "high", "dependencies": [],
        "finding_key": ["assertion_id", "subject_location", "violation_class"],
        "evidence": {"retention_days": 1},
    }
    pkg = td / "openspec"
    (pkg / "specs").mkdir(parents=True)
    spec = pkg / "specs" / "product.identity.json"
    spec.write_text(json.dumps(assertion), encoding="utf-8")
    manifest = {
        "schema_version": "devgate.openspec.package/v1",
        "package_id": "com.test.widget", "package_version": "2026.12.05",
        "product": {"identity": {"name": "widget"}},
        "normative_inventory": [{
            "path": "specs/product.identity.json", "kind": "normative",
            "digest": canon.digest_bytes("file/v1", spec.read_bytes())}],
        "imports": [],
    }
    (pkg / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    return assertion, str(subj), str(pkg)


def _run(td: Path):
    assertion, subject_root, pkg_root = _build(td)
    pkg = package.resolve(pkg_root)
    planned = plan.plan([assertion], [])
    return evaluate.run(planned, pkg, subject_root)


class TestFindingKeyStability(unittest.TestCase):

    def test_the_same_violation_across_two_runs_carries_the_identical_key(self):
        with tempfile.TemporaryDirectory() as t1, \
                tempfile.TemporaryDirectory() as t2:
            f1 = _run(Path(t1))["findings"]
            f2 = _run(Path(t2))["findings"]
        self.assertTrue(f1 and f2)
        self.assertEqual(f1[0]["finding_key"], f2[0]["finding_key"],
                         "the same violation at the same location in two runs "
                         "must carry the identical finding key")

    def test_the_key_is_derived_only_from_the_three_deterministic_components(self):
        with tempfile.TemporaryDirectory() as td:
            out = _run(Path(td))
        f = out["findings"][0]
        expected_key = "|".join([
            "product.identity",      # assertion ID
            "README.md",             # normalized subject location
            "identity-mismatch",     # violation class
        ])
        self.assertEqual(f["finding_key"], expected_key)
        self.assertEqual(len(f["finding_key"].split("|")), 3,
                         "a key carrying timestamps, addresses or extra "
                         "ordering content is not the three-component key")
        self.assertEqual(f["subject_locations"], ["README.md"])
        self.assertEqual(f["violation_class"], "identity-mismatch")

    def test_identical_violations_share_a_key_and_distinct_ones_do_not(self):
        # Dedupe identity: equal (assertion, location, class) -> equal keys;
        # any component differing -> distinct keys. Driven through the real
        # traceability evaluator, which emits two classes at two locations in
        # one run: unmarked-requirement at r2 and orphan-requirement at r3.
        a = {
            "id": "trace.coverage", "version": 1,
            "requirement_refs": ["r1"], "owner": "o", "requirement": "r",
            "subjects": [{"kind": "file", "path": "src/app.py"}],
            "evaluator": {"id": "devgate.builtin.traceability-completeness",
                          "digest": "sha256:" + "c" * 64},
            "parameters": {"marker_scan": True}, "severity": "medium",
            "dependencies": [],
            "finding_key": ["assertion_id", "subject_location",
                            "violation_class"],
            "evidence": {"retention_days": 1},
        }
        pkg = {"normative_requirements": {
            "r1": {"testable": True, "assertion_ids": ["trace.coverage"]},
            "r2": {"testable": True, "assertion_ids": ["trace.coverage"]},
            "r3": {"testable": True},
        }}

        def one_run():
            with tempfile.TemporaryDirectory() as td:
                subj = Path(td) / "subject"
                (subj / "src").mkdir(parents=True)
                # r1 and r3 are marked; r2 is the unmarked one. r3 is marked
                # but has no assertion -> the orphan class.
                (subj / "src" / "app.py").write_text("// spec: r1\n// spec: r3\n",
                                                     encoding="utf-8")
                return evaluate.run(plan.plan([a], []), dict(pkg), str(subj))

        out, out2 = one_run(), one_run()
        keys = [f["finding_key"] for f in out["findings"]]
        self.assertEqual(len(keys), 2, out["findings"])
        self.assertEqual(len(set(keys)), 2,
                         "distinct violations must not share a key")
        self.assertEqual(sorted(keys),
                         sorted(f["finding_key"] for f in out2["findings"]),
                         "two independent runs must produce the same keys")
        # Every key is exactly the three deterministic components joined.
        for f in out["findings"]:
            self.assertEqual(
                f["finding_key"],
                "|".join([f["assertion_id"], f["subject_locations"][0],
                          f["violation_class"]]))

    def test_the_finding_key_is_load_bearing_for_baseline_fingerprinting(self):
        # coh-assert-06: keys feed baseline fingerprinting. The real ladder:
        # a violation whose fingerprint is named debt is advisory at stage 2;
        # the same class at a DIFFERENT location (a different key) is a
        # regression and blocks.
        with tempfile.TemporaryDirectory() as td:
            out = _run(Path(td))
        finding = out["findings"][0]
        self.assertEqual(
            finding["finding_key"],
            "product.identity|README.md|identity-mismatch")
        baseline = [fx.baseline_entry("product.identity", 1, "README.md",
                                      "identity-mismatch")]
        planned = [{"id": "product.identity", "version": 1,
                    "evaluator": {"id": "devgate.builtin.identity-consistency"}}]
        # Named debt: the run-2 finding matches the fingerprint seeded from
        # the run-1 key composition -> ADVISORY, nothing blocks.
        res = adoption.evaluate(out["ledger"], [dict(finding)], planned,
                               baseline, [], 2, fx.FIXED_TIME)
        self.assertFalse(res["blocked"])
        self.assertEqual(res["findings"][0]["enforcement"], "ADVISORY")
        self.assertEqual(res["findings"][0]["fingerprint"],
                         adoption.fingerprint("product.identity", 1,
                                              "README.md", "identity-mismatch"))
        # Same class, other location -> a different key, no baseline match ->
        # a regression that blocks.
        other = dict(finding)
        other["subject_locations"] = ["docs/other.md"]
        res2 = adoption.evaluate(out["ledger"], [other], planned,
                                 baseline, [], 2, fx.FIXED_TIME)
        self.assertTrue(res2["blocked"])
        self.assertEqual(res2["findings"][0]["enforcement"], "BLOCK")


if __name__ == "__main__":
    unittest.main()

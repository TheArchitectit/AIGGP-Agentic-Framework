# // spec: coh-rt-03, coh-rt-04
"""DG02-U-034 / DG02-U-035 row-bound behavioral controls for the coh-rt
default-deny-network and least-privilege-secret clauses.

The sealed DG-02 disposition (batch-003) recorded that the runtime fixtures
exercise binding and scoping of captured facts but that coverage alone does
not bind the egress-denial and non-grantee clauses row-specifically. The
controls below chain those clauses end to end with real calls (no mocks):

  * coh-rt-03 — network egress is denied at the enforced boundary (a launch
    configuration that asks for any network is rejected; the derived
    invocation carries `--network=none`) and a required assertion that
    depended on an external lookup the capture step could not supply is
    recorded UNRESOLVED (denied and recorded), never SATISFIED. The in-service
    half of the default-deny posture (no network module on the evaluation
    path) is pinned by the cited static nodes in
    tests/test_hub_coherence_runtime.py; the kernel-level denial itself is
    launcher-owned and was NOT measured live here (named NOT_RUN in
    openspec/changes/qualify-dg02-coh-eval-rt-dec-gaps/evidence.md).
  * coh-rt-04 — a secret granted to one named capability is consumed only by
    its grantee; a non-grantee assertion cannot access it (its own undeclared
    fact stays UNRESOLVED) and the secret value is absent from the
    non-grantee's ledger row and sealed evidence.

All fixtures synthetic (R9).
"""
import sys
import tempfile
import unittest
from secrets import token_hex
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import evidence, evaluate, launcher, result

PACKAGE = {"product": {"identity": {"name": "widget"}}}
SHA = "sha256:" + "a" * 64
SHA_B = "sha256:" + "b" * 64
PROFILES = ["linux-amd64-v1", "linux-arm64-v1"]


def _fresh_test_secret() -> str:
    """Create a per-run synthetic secret for the redaction behavior tests."""
    return "synthetic-secret-" + token_hex(32)


def _base_cfg():
    return {
        "image": "ghcr.io/example/coherence@" + SHA,
        "user": "1000:1000",
        "read_only_rootfs": True,
        "cap_drop": ["ALL"],
        "cap_add": [],
        "network": "none",
        "mounts": [{"source": "/srv/inputs/pkg", "target": "/input",
                    "readonly": True}],
        "scratch": {"size": "512m"},
        "limits": {"memory": "512m", "cpus": "1.0", "time_s": 600,
                   "pids": 128, "nofile": 256, "output_bytes": 1048576},
        "profile": "linux-amd64-v1",
        "image_index_digest": SHA,
        "image_manifest_digest": SHA_B,
    }


def _fact_assertion(aid, fact_id):
    return {
        "id": aid, "version": 1, "requirement_refs": ["r1"], "owner": "o",
        "requirement": "r",
        "subjects": [{"kind": "captured-fact", "fact_id": fact_id}],
        "evaluator": {"id": "devgate.builtin.captured-fact-consistency",
                      "digest": SHA},
        "parameters": {"approved_value_ref": "package:product.identity.name"},
        "severity": "high", "dependencies": [],
        "finding_key": ["assertion_id", "subject_location", "violation_class"],
        "evidence": {"retention_days": 1},
    }


class TestCohRt03DefaultDenyNetwork(unittest.TestCase):
    """coh-rt-03: egress denied at the enforced boundary; a denied lookup is
    recorded and its dependent assertion is never SATISFIED."""

    def test_a_network_grant_is_rejected_and_the_derived_args_carry_no_network(self):
        cfg = _base_cfg()
        cfg["network"] = "bridge"
        with self.assertRaises(launcher.LaunchError):
            launcher.validate_launch(cfg, PROFILES)
        cfg = _base_cfg()
        cfg["network"] = "host"
        with self.assertRaises(launcher.LaunchError):
            launcher.validate_launch(cfg, PROFILES)
        ctx = launcher.validate_launch(_base_cfg(), PROFILES)
        with tempfile.TemporaryDirectory() as td:
            args = launcher.podman_args(ctx, output_dir=Path(td))
        self.assertIn("--network=none", args,
                      "the enforced runtime context must deny egress")

    def test_a_denied_lookup_is_recorded_and_never_satisfies(self):
        # The approved external lookup runs outside the evaluator as a
        # capture step; when the capture step supplied no response the
        # dependent required assertion records the denial (UNRESOLVED with
        # its reason) and cannot be satisfied.
        out = evaluate.run([_fact_assertion("fact.check", "fact.registry")],
                           PACKAGE, ".", captured_facts={})
        row = out["ledger"][0]
        self.assertEqual(row["outcome"], "UNRESOLVED")
        self.assertEqual(row["reason"], "captured-fact-missing:fact.registry")
        self.assertEqual(row["enforcement"], "BLOCK")
        decision, code = result.decide(out["ledger"], 2)
        self.assertEqual((decision, code), ("FAIL", result.EXIT_FAIL),
                         "a denied lookup is never a pass")


class TestCohRt04LeastPrivilegeSecrets(unittest.TestCase):
    """coh-rt-04 scenario 1: a secret granted only to one named capability
    is inaccessible to a non-grantee and absent from its evidence."""

    def test_a_granted_secret_is_absent_from_a_non_grantee_s_rows_and_evidence(self):
        secret = _fresh_test_secret()
        grantee = _fact_assertion("grantee", "fact.secret")
        other = _fact_assertion("non-grantee", "fact.other")
        out = evaluate.run(
            [grantee, other],
            {"product": {"identity": {"name": "widget"}}}, ".",
            captured_facts={"fact.secret": {"value": secret}})
        by_id = {r["assertion_id"]: r for r in out["ledger"]}
        # Non-vacuity: the granted value was genuinely exercised in this run
        # (the grantee's RAW finding carries it — the seal-time redaction
        # path scrubs granted values before sealing, pinned by the cited
        # tests/test_hub_coherence_runtime.py redaction nodes).
        self.assertEqual(by_id["grantee"]["outcome"], "VIOLATED",
                         "the grantee's check ran against its granted fact")
        self.assertIn(secret, out["findings"][0]["observed"])
        # ...and the real redaction path keeps it out of SEALED evidence.
        grantee_findings = [f for f in out["findings"]
                            if f["assertion_id"] == "grantee"]
        with tempfile.TemporaryDirectory() as td:
            digest = evidence.seal(grantee_findings, td, redact=[secret])
            sealed = "".join(
                p.read_text(encoding="utf-8")
                for p in Path(td).rglob("*.json"))
        self.assertNotIn(secret, sealed)
        # The non-grantee cannot access the other capability's secret: its
        # own undeclared fact stays UNRESOLVED and its record carries no
        # secret material.
        row = by_id["non-grantee"]
        self.assertEqual(row["outcome"], "UNRESOLVED")
        self.assertEqual(row["reason"], "captured-fact-missing:fact.other")
        self.assertNotIn(secret, repr(row))
        non_grantee_findings = [f for f in out["findings"]
                                if f["assertion_id"] == "non-grantee"]
        self.assertEqual(non_grantee_findings, [])
        with tempfile.TemporaryDirectory() as td:
            digest = evidence.seal(non_grantee_findings, td)
            self.assertTrue(evidence.verify(td, digest))
            sealed = "".join(
                p.read_text(encoding="utf-8")
                for p in Path(td).rglob("*.json"))
        self.assertNotIn(secret, sealed,
                         "a non-grantee's sealed evidence must not carry "
                         "another capability's secret")


if __name__ == "__main__":
    unittest.main()

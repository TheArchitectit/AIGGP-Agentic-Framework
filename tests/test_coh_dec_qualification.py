# // spec: coh-dec-01, coh-dec-02, coh-dec-03, coh-dec-04, coh-dec-05
"""DG02-U-039..043 row-bound behavioral controls for the coh-dec family.

The sealed DG-02 disposition (batch-004) recorded for these rows that
"module-level success is not an isolated row-specific behavioral receipt".
The controls below bind the clauses the cited suites leave unasserted, with
real calls only (no mocks):

  * coh-dec-01 — the decision matrix is single-valued and deterministic over
    its published states: each exit code maps to exactly one decision state
    and each (decision, error-class) state to exactly one exit code; ERROR
    outranks FAIL in the same run and never resolves toward a permissive
    code. (The frozen table keys the ERROR state's five documented error
    exits — 30/31/32/33/40 — by error class; that granularity is what
    "exactly one exit code" binds here.)
  * coh-dec-02 — an unsupported `api_version` exits 40 with an envelope that
    NAMES the supported versions and carries only null identities (no
    resolver ran; no invented digest).
  * coh-dec-03 — host and environment differences never change the canonical
    decision: two real runs over identical immutable inputs under different
    host environments produce byte-identical canonical results, and the
    canonical payload excludes timestamp/duration/hostname fields so run
    envelope data cannot enter the decision.
  * coh-dec-04 — an enforced-mode evaluation that exits 32 blocks promotion
    with a reason that cites the error class, never a violation count (the
    envelope carries a VIOLATED finding alongside the ERROR), and an
    inventory (Stage 0) run is never a coherence authorization.
  * coh-dec-05 — the findings sort (assertion ID, then subject location,
    then finding key) makes input order irrelevant: permuted finding orders
    produce byte-identical canonical results and byte-identical findings
    arrays across runs.

All fixtures synthetic (R9). Child processes run with the repository root
as their cwd and inherit the parent environment (incl. LD_LIBRARY_PATH).
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import attest, consumer_policy, result
from tests.fixtures.coherence import fixtures as fx

REPO = Path(__file__).resolve().parent.parent


def _run(req_path: Path, out_dir: Path, env=None):
    """Invoke the real CLI; return (exit_code, parsed result or None)."""
    r = subprocess.run([sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=str(REPO), env={**os.environ, **fx.cli_env(), **(env or {})})
    rp = out_dir / "result.json"
    parsed = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return r.returncode, parsed


def _finding(aid, loc, key):
    return {"assertion_id": aid, "finding_key": key,
            "subject_locations": [loc], "violation_class": "identity-mismatch",
            "outcome": "VIOLATED", "enforcement": "BLOCK", "severity": "high",
            "expected": "widget", "observed": "gadget", "evidence_refs": []}


def _identities():
    return {"subject_digest": "sha256:" + "1" * 64,
            "openspec_digest": "sha256:" + "2" * 64,
            "policy_digest": "sha256:" + "3" * 64,
            "context_digest": "sha256:" + "4" * 64,
            "evaluator_image_digest": "sha256:" + "5" * 64,
            "platform": {"manifest_digest": "sha256:" + "6" * 64}}


class TestCohDec01DecisionMatrix(unittest.TestCase):
    """coh-dec-01: one published total ordering; single-valued exits."""

    def test_the_matrix_is_single_valued_over_the_published_states(self):
        cases = [
            (["SATISFIED"], 4, None, ("PASS", result.EXIT_PASS)),
            (["VIOLATED"], 1, None, ("ADVISORY", result.EXIT_ADVISORY)),
            (["VIOLATED"], 3, None, ("FAIL", result.EXIT_FAIL)),
            (["VIOLATED", "SATISFIED"], 3, None, ("FAIL", result.EXIT_FAIL)),
            (["UNRESOLVED"], 3, None, ("FAIL", result.EXIT_FAIL)),
            (["VIOLATED", "UNRESOLVED"], 3, "execution",
             ("ERROR", result.EXIT_EXECUTION)),
        ]
        for outcomes, stage, err, expected in cases:
            ledger = [{"outcome": o} for o in outcomes]
            self.assertEqual(result.decide(ledger, stage, error_class=err),
                             expected, (outcomes, stage, err))
            self.assertEqual(result.decide(ledger, stage, error_class=err),
                             expected, "the matrix is deterministic")

    def test_every_published_exit_code_maps_to_exactly_one_decision_state(self):
        # error-class -> exit (the frozen ERROR rows of the published table)
        class_exit = [("invalid-input", result.EXIT_INVALID_INPUT),
                      ("policy-resolution", result.EXIT_POLICY),
                      ("execution", result.EXIT_EXECUTION),
                      ("evidence", result.EXIT_EVIDENCE),
                      ("attestation", result.EXIT_EVIDENCE),
                      ("protocol", result.EXIT_PROTOCOL)]
        code_to_decisions = {}
        for err, code in class_exit:
            decision, got = result.decide([{"outcome": "VIOLATED"}], 3,
                                          error_class=err)
            self.assertEqual(decision, "ERROR")
            self.assertEqual(got, code)
            code_to_decisions.setdefault(got, set()).add(decision)
        for outcomes, stage, code in [
            (["SATISFIED"], 4, result.EXIT_PASS),
            (["VIOLATED"], 1, result.EXIT_ADVISORY),
            (["VIOLATED"], 3, result.EXIT_FAIL),
        ]:
            decision, got = result.decide([{"outcome": o} for o in outcomes],
                                          stage)
            code_to_decisions.setdefault(got, set()).add(decision)
        for code, decisions in code_to_decisions.items():
            self.assertEqual(len(decisions), 1,
                             f"exit {code} maps to several decision states: "
                             f"{decisions}")

    def test_error_dominates_fail_in_the_same_run_and_is_never_permissive(self):
        ledger = [{"outcome": "VIOLATED"}, {"outcome": "UNRESOLVED"}]
        decision, code = result.decide(ledger, 3, error_class="execution")
        self.assertEqual((decision, code), ("ERROR", result.EXIT_EXECUTION))
        self.assertNotIn(code, (result.EXIT_PASS, result.EXIT_ADVISORY,
                                result.EXIT_FAIL),
                         "an ERROR-class condition must never resolve toward "
                         "the more permissive signal")


class TestCohDec02StructuredErrorEnvelopes(unittest.TestCase):
    """coh-dec-02 scenario 2: unsupported api_version -> exit 40, the
    envelope names the supported versions, and no resolver ran (identities
    explicitly null, no invented digest)."""

    def test_an_unsupported_protocol_envelope_names_the_supported_versions(self):
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td))
            r = json.loads(req.read_text(encoding="utf-8"))
            r["api_version"] = "devgate.spec-coherence/v99"
            req.write_text(json.dumps(r), encoding="utf-8")
            code, res = _run(req, out)
        self.assertEqual(code, result.EXIT_PROTOCOL)
        self.assertEqual(res["decision"], "ERROR")
        self.assertEqual(res["error"]["class"], "protocol")
        self.assertIn("supported: devgate.spec-coherence/v1",
                      res["error"]["reason"],
                      "the envelope must name the supported versions")
        ids = res["identities"]
        self.assertTrue(ids, "identities are reported explicitly")
        for name, value in ids.items():
            self.assertIsNone(value,
                              f"{name} was fabricated before any resolver ran")


class TestCohDec03CanonicalVersusEnvelope(unittest.TestCase):
    """coh-dec-03: envelope differences (host, environment, wall clock) never
    change the canonical result or the decision."""

    def test_host_and_environment_differences_never_change_the_canonical_decision(self):
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td), declared_name="widget",
                                     approved_name="widget", stage=1)
            code1, res1 = _run(req, out,
                               env={"HOSTNAME": "runner-a", "TZ": "UTC"})
            first = (out / "result.json").read_bytes()
            code2, res2 = _run(req, out,
                               env={"HOSTNAME": "runner-b",
                                    "TZ": "Pacific/Auckland",
                                    "LANG": "C"})
            second = (out / "result.json").read_bytes()
        self.assertEqual((code1, code2), (result.EXIT_PASS, result.EXIT_PASS))
        self.assertEqual(first, second,
                         "host and environment are not inputs to the "
                         "canonical result")
        self.assertEqual(res1["decision"], res2["decision"])
        for forbidden in ("timestamp", "duration_ms", "hostname", "worker"):
            self.assertNotIn(forbidden, first.decode("utf-8"),
                             "run-envelope fields must not enter the "
                             "canonical payload")


class TestCohDec04ExitCodeContract(unittest.TestCase):
    """coh-dec-04: ERROR-class exits block promotion citing the error class,
    and an inventory (Stage 0) run is never a coherence authorization."""

    def _error_run(self, td, stage):
        crash = fx.assertion(aid="crasher",
                             subjects=[{"kind": "file", "path": "."}])
        files = {"README.md": "# product: gadget\n"}
        req, out = fx.build_root(Path(td), declared_name="gadget",
                                 approved_name="widget",
                                 assertions=[crash, fx.assertion()],
                                 stage=stage, subject_files=files)
        code, res = _run(req, out)
        return code, res, out

    def test_an_enforced_error_blocks_promotion_citing_the_error_class(self):
        with tempfile.TemporaryDirectory() as td:
            code, res, out = self._error_run(Path(td), stage=3)
            self.assertEqual(code, result.EXIT_EXECUTION)
            self.assertEqual(res["decision"], "ERROR")
            self.assertEqual(res["error"]["class"], "execution")
            # Both condition classes stay visible: the envelope carries the
            # VIOLATED finding beside the ERROR.
            violated = [r for r in res["assertion_results"]
                        if r["outcome"] == "VIOLATED"]
            self.assertTrue(violated, "the FAIL-class rows stay visible")
            # A promotion consumer reading the result is blocked, and the
            # blocked reason cites the error class — never a violation count.
            may_promote, why = consumer_policy.promotion_verdict(
                res["decision"], "fresh-promotion", stage=3)
            self.assertFalse(may_promote)
            self.assertEqual(why, consumer_policy.NOT_PROMOTION_PASS
                             + ": decision='ERROR'")
            self.assertIn("ERROR", why)
            self.assertNotIn("violation", why.lower())
            # The full promotion seam refuses the run as well.
            ok, _reason = attest.verify_promotion(
                str(out), {"signers": []}, "sha256:" + "0" * 64)
            self.assertFalse(ok, "an enforced ERROR must block promotion")

    def test_an_inventory_mode_run_is_never_a_coherence_authorization(self):
        with tempfile.TemporaryDirectory() as td:
            code, res, out = self._error_run(Path(td), stage=0)
        self.assertEqual(code, result.EXIT_EXECUTION)
        self.assertEqual(res["decision"], "ERROR",
                         "an inventory-mode error is never an authorization")
        # Stage 0 is inventory: the run is not promotion-authorizing, so it
        # is never signed and can never be reported as a coherence
        # authorization for the subject.
        self.assertFalse(attest.required(0, "fresh-promotion"))
        self.assertFalse((out / "attestation.json").exists(),
                         "a stage-0 run carries no promotion attestation")
        # Contrast: the same semantics at an enforced stage IS authorizing.
        self.assertTrue(attest.required(3, "fresh-promotion"))
        may_promote, _why = consumer_policy.promotion_verdict(
            res["decision"], "fresh-promotion", stage=0)
        self.assertFalse(may_promote)


class TestCohDec05FindingSortOrder(unittest.TestCase):
    """coh-dec-05: findings sort by assertion ID, then subject location,
    then finding key; input order is irrelevant and two runs over identical
    inputs produce byte-identical findings arrays."""

    def test_permuted_finding_orders_produce_identical_canonical_results(self):
        findings = [
            _finding("a", "z.md", "a|z.md|k1"),
            _finding("a", "a.md", "a|a.md|k2"),
            _finding("a", "a.md", "a|a.md|k1"),
            _finding("b", "m.md", "b|m.md|k0"),
        ]
        ledger = [{"assertion_id": "a", "version": 1, "outcome": "VIOLATED",
                   "reason": None, "enforcement": "BLOCK"}]
        b1 = result.to_canonical(result.build(
            ledger, findings, _identities(), 3, "fresh-promotion",
            "sha256:" + "0" * 64, blocked=True))
        b2 = result.to_canonical(result.build(
            ledger, list(reversed(findings)), _identities(), 3,
            "fresh-promotion", "sha256:" + "0" * 64, blocked=True))
        self.assertEqual(b1, b2,
                         "input order must not reach the canonical bytes")
        order = [(f["assertion_id"], f["subject_locations"][0],
                  f["finding_key"])
                 for f in result._sort_findings(findings)]
        self.assertEqual(order, [
            ("a", "a.md", "a|a.md|k1"),
            ("a", "a.md", "a|a.md|k2"),
            ("a", "z.md", "a|z.md|k1"),
            ("b", "m.md", "b|m.md|k0")],
            "sort chain: assertion ID, then subject location, then finding key")

    def test_two_runs_over_identical_inputs_produce_identical_findings_arrays(self):
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td), declared_name="gadget",
                                     approved_name="widget", stage=1)
            code1, res1 = _run(req, out)
            code2, res2 = _run(req, out)
        self.assertEqual((code1, code2), (result.EXIT_ADVISORY,
                                          result.EXIT_ADVISORY))
        self.assertEqual(res1["findings"], res2["findings"])
        self.assertEqual(json.dumps(res1["findings"], sort_keys=True),
                         json.dumps(res2["findings"], sort_keys=True),
                         "byte-identical findings arrays across runs")


if __name__ == "__main__":
    unittest.main()

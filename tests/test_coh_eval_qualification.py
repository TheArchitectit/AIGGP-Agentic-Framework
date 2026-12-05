# // spec: coh-eval-01, coh-eval-02, coh-eval-03, coh-eval-04, coh-eval-05, coh-eval-06
"""DG02-U-026..031 row-bound behavioral controls for the coh-eval family.

The sealed DG-02 disposition (batch-003) recorded for these rows that the
cited diffs change no named behavioral test module and that the aggregate
test run "does not establish a row-bound behavior receipt". The controls
below close the clause-level gaps the cited suites leave unasserted, with
real calls only (no mocks):

  * coh-eval-01 — repeated execution reproduces canonical result bytes AND
    the evidence manifest digest (the conformance fixture binds only the
    result bytes transitively), and a would-be time-reading evaluator is
    denied by name and cannot pass using that value.
  * coh-eval-02/03 — a mixed run's ledger carries EXACTLY one entry per
    planned required assertion (SATISFIED/VIOLATED/UNRESOLVED only, never
    omitted), and the summary counts equal the ledger tallies.
  * coh-eval-04 — an assertion that declares no normative requirement
    reference is rejected as structurally invalid at planning.
  * coh-eval-05 — enforcement policy never rewrites the assertion outcome:
    the same violation is VIOLATED under advisory (stage 1) and under
    enforced (stage 3) policy alike.
  * coh-eval-06 — an evaluator reads only the subject location its
    assertion declares (an undeclared decoy is never consulted), an
    undeclared path escape is denied and recorded as UNRESOLVED (never
    SATISFIED) even when the escaped content would satisfy the check, and
    an undeclared captured fact cannot satisfy a declared input.

All fixtures synthetic (R9). Child processes run with the repository root
as their cwd and inherit the parent environment (incl. LD_LIBRARY_PATH).
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import evaluate, plan, result
from tests.fixtures.coherence import fixtures as fx

REPO = Path(__file__).resolve().parent.parent


def _run(req_path: Path, out_dir: Path):
    """Invoke the real CLI; return (exit_code, parsed result or None)."""
    r = subprocess.run([sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=str(REPO), env={**os.environ, **fx.cli_env()})
    rp = out_dir / "result.json"
    parsed = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return r.returncode, parsed


class TestCohEval01DeterministicEvaluation(unittest.TestCase):
    """coh-eval-01: identical immutable inputs reproduce canonical bytes AND
    the evidence manifest digest; an undeclared time capability is denied and
    the check cannot pass using that value."""

    def test_repeated_runs_reproduce_canonical_bytes_and_the_evidence_manifest_digest(self):
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td), declared_name="widget",
                                     approved_name="widget", stage=1)
            code1, res1 = _run(req, out)
            first_bytes = (out / "result.json").read_bytes()
            code2, res2 = _run(req, out)
            second_bytes = (out / "result.json").read_bytes()
        self.assertEqual((code1, code2), (result.EXIT_PASS, result.EXIT_PASS))
        self.assertEqual(first_bytes, second_bytes,
                         "canonical result bytes must be replay-identical")
        self.assertEqual(res1["decision"], res2["decision"])
        self.assertIsNotNone(res1["evidence_manifest_digest"])
        self.assertEqual(res1["evidence_manifest_digest"],
                         res2["evidence_manifest_digest"],
                         "the evidence manifest digest is part of the "
                         "deterministic-evaluation promise")

    def test_an_undeclared_time_capability_is_denied_and_the_check_cannot_pass(self):
        # A would-be wall-clock reader is not an allowlisted built-in: the
        # capability is denied at the runtime seam, the denial is RECORDED on
        # the ledger row, and the check can never pass using a time value.
        a = fx.assertion(aid="time-reader", evaluator={
            "id": "devgate.time-dependent", "digest": "sha256:" + "c" * 64})
        out = evaluate.run([a], {}, ".")
        row = out["ledger"][0]
        self.assertEqual(row["outcome"], "UNRESOLVED")
        self.assertEqual(row["reason"], "unapproved-evaluator")
        self.assertNotEqual(row["outcome"], "SATISFIED")
        decision, code = result.decide(out["ledger"], 3)
        self.assertNotEqual(decision, "PASS",
                            "a check that used a denied capability must not pass")


class TestCohEval0203LedgerAccounting(unittest.TestCase):
    """coh-eval-02 ("MUST NOT disappear from the result") and coh-eval-03
    scenario 1 ("exactly N entries, summary counts equal the ledger
    tallies"): the ledger accounts for every planned required assertion
    exactly once, whatever its outcome."""

    def test_every_planned_assertion_gets_exactly_one_ledger_entry_and_the_summary_matches(self):
        ok = fx.assertion(aid="ok")
        bad = fx.assertion(aid="bad",
                           subjects=[{"kind": "file", "path": "other.md"}])
        factmissing = fx.assertion(
            aid="factmissing",
            subjects=[{"kind": "captured-fact", "fact_id": "fact.absent"}],
            evaluator={"id": "devgate.builtin.captured-fact-consistency",
                       "digest": "sha256:" + "a" * 64})
        files = {"README.md": "# product: widget\n",
                 "other.md": "# product: gadget\n"}
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td), declared_name="widget",
                                     approved_name="widget",
                                     assertions=[ok, bad, factmissing],
                                     stage=3, subject_files=files)
            code, res = _run(req, out)
        self.assertEqual(code, result.EXIT_FAIL)
        rows = res["assertion_results"]
        ids = [r["assertion_id"] for r in rows]
        self.assertEqual(sorted(ids), ["bad", "factmissing", "ok"],
                         "every planned required assertion ends in the ledger")
        self.assertEqual(len(ids), len(set(ids)),
                         "exactly one ledger entry per planned assertion")
        outcomes = {r["outcome"] for r in rows}
        self.assertLessEqual(outcomes, {"SATISFIED", "VIOLATED", "UNRESOLVED"})
        by_id = {r["assertion_id"]: r for r in rows}
        self.assertEqual(by_id["ok"]["outcome"], "SATISFIED")
        self.assertEqual(by_id["bad"]["outcome"], "VIOLATED")
        self.assertEqual(by_id["factmissing"]["outcome"], "UNRESOLVED")
        self.assertEqual(by_id["factmissing"]["reason"],
                         "captured-fact-missing:fact.absent")
        tallies = Counter(r["outcome"] for r in rows)
        self.assertEqual(res["assertion_summary"], {
            "planned": 3,
            "satisfied": tallies["SATISFIED"],
            "violated": tallies["VIOLATED"],
            "unresolved": tallies["UNRESOLVED"]})

    def test_a_crash_and_a_dependency_block_never_erase_their_rows(self):
        # The ERROR-execution path (coh-eval-02 scenario 1 / scenario 3)
        # keeps the full ledger in the envelope: crash and dependency-blocked
        # rows are recorded UNRESOLVED with stable reasons, never omitted.
        ok = fx.assertion(aid="ok")
        crash = fx.assertion(aid="crash",
                             subjects=[{"kind": "file", "path": "."}])
        blocked = fx.assertion(aid="blocked", deps=["crash"])
        files = {"README.md": "# product: widget\n"}
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td), declared_name="widget",
                                     approved_name="widget",
                                     assertions=[ok, crash, blocked],
                                     stage=3, subject_files=files)
            code, res = _run(req, out)
        self.assertEqual(code, result.EXIT_EXECUTION)
        by_id = {r["assertion_id"]: r for r in res["assertion_results"]}
        self.assertEqual(sorted(by_id), ["blocked", "crash", "ok"])
        self.assertEqual(by_id["crash"]["outcome"], "UNRESOLVED")
        self.assertTrue(str(by_id["crash"]["reason"]).startswith(
            "evaluator-crash:"), by_id["crash"]["reason"])
        self.assertEqual(by_id["blocked"]["outcome"], "UNRESOLVED")
        self.assertEqual(by_id["blocked"]["reason"], "dependency-blocked")
        self.assertEqual(by_id["ok"]["outcome"], "SATISFIED")


class TestCohEval04RequirementTraceability(unittest.TestCase):
    """coh-eval-04 scenario 2: an assertion that declares no normative
    requirement reference is rejected as structurally invalid."""

    def test_an_assertion_without_a_requirement_reference_is_rejected(self):
        empty = fx.assertion(aid="a1")
        empty["requirement_refs"] = []
        with self.assertRaises(plan.PlanError):
            plan.plan([empty], [])

        missing = fx.assertion(aid="a1")
        del missing["requirement_refs"]
        with self.assertRaises(plan.PlanError):
            plan.plan([missing], [])

    def test_an_unknown_requirement_reference_is_rejected(self):
        a = fx.assertion(aid="a1")
        a["requirement_refs"] = ["nope-req"]
        with self.assertRaises(plan.PlanError):
            plan.plan([a], [], requirements={"real-req": {"testable": False}})


class TestCohEval05UnderlyingTruthPreserved(unittest.TestCase):
    """coh-eval-05: enforcement policy MUST NOT change the assertion
    outcome — the same underlying violation is VIOLATED with advisory
    enforcement (stage 1) and with enforced policy (stage 3) alike."""

    def _violated_run(self, td_name, stage):
        with tempfile.TemporaryDirectory() as td:
            req, out = fx.build_root(Path(td) / td_name, declared_name="gadget",
                                     approved_name="widget", stage=stage)
            code, res = _run(req, out)
        return code, res

    def test_enforcement_policy_never_rewrites_the_violated_outcome(self):
        code1, res1 = self._violated_run("advisory", stage=1)
        code2, res2 = self._violated_run("enforced", stage=3)
        # Stage 1: visible, non-blocking. The outcome is VIOLATED.
        self.assertEqual(code1, result.EXIT_ADVISORY)
        self.assertEqual(res1["decision"], "ADVISORY")
        f1 = res1["findings"][0]
        self.assertEqual(f1["outcome"], "VIOLATED")
        self.assertEqual(f1["enforcement"], "ADVISORY")
        self.assertEqual(res1["assertion_results"][0]["outcome"], "VIOLATED")
        # Stage 3: the policy changes the ENFORCEMENT and the decision only.
        self.assertEqual(code2, result.EXIT_FAIL)
        self.assertEqual(res2["decision"], "FAIL")
        f2 = res2["findings"][0]
        self.assertEqual(f2["outcome"], "VIOLATED",
                         "enforcement policy must not rewrite the outcome")
        self.assertEqual(f2["enforcement"], "BLOCK")
        self.assertEqual(res2["assertion_results"][0]["outcome"], "VIOLATED")


class TestCohEval06DeclaredInputsOnly(unittest.TestCase):
    """coh-eval-06: evaluators receive only their assertion's declared
    inputs — declared subject locations, declared captured facts — and an
    undeclared path escape is denied and recorded."""

    PACKAGE = {"product": {"identity": {"name": "widget"}}}

    def test_an_evaluator_reads_only_the_subject_location_its_assertion_declares(self):
        # chosen.md is the DECLARED location; README.md is an undeclared
        # decoy whose product line contradicts it. The verdict must follow
        # the declared file, never the decoy.
        a = fx.assertion(aid="declared-only",
                         subjects=[{"kind": "file", "path": "chosen.md"}])
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            subj.mkdir()
            (subj / "chosen.md").write_text("# product: widget\n",
                                            encoding="utf-8")
            (subj / "README.md").write_text("# product: gadget\n",
                                            encoding="utf-8")
            out = evaluate.run([a], self.PACKAGE, str(subj))
        self.assertEqual(out["ledger"][0]["outcome"], "SATISFIED",
                         "the undeclared decoy must never be consulted")

        # Flipped: the DECLARED file conflicts while the decoy would satisfy.
        with tempfile.TemporaryDirectory() as td:
            subj = Path(td) / "subject"
            subj.mkdir()
            (subj / "chosen.md").write_text("# product: gadget\n",
                                            encoding="utf-8")
            (subj / "README.md").write_text("# product: widget\n",
                                            encoding="utf-8")
            out = evaluate.run([a], self.PACKAGE, str(subj))
        row = out["ledger"][0]
        self.assertEqual(row["outcome"], "VIOLATED")
        f = out["findings"][0]
        self.assertEqual(f["subject_locations"], ["chosen.md"],
                         "the finding cites the declared location that was read")
        self.assertEqual(f["observed"], "gadget")

    def test_an_undeclared_path_escape_is_denied_recorded_and_never_satisfied(self):
        # ../outside.md is outside the subject root and its content WOULD
        # satisfy the check if read. The containment seam must refuse the
        # read and record the denial; the assertion is UNRESOLVED, never
        # SATISFIED from undeclared bytes.
        a = fx.assertion(aid="escaper",
                         subjects=[{"kind": "file", "path": "../outside.md"}])
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "outside.md").write_text("# product: widget\n",
                                             encoding="utf-8")
            subj = root / "subject"
            subj.mkdir()
            (subj / "README.md").write_text("# product: widget\n",
                                            encoding="utf-8")
            out = evaluate.run([a], self.PACKAGE, str(subj))
        row = out["ledger"][0]
        self.assertEqual(row["outcome"], "UNRESOLVED")
        self.assertEqual(row["reason"], "selector-escapes-subject:../outside.md")
        self.assertEqual(out["findings"], [],
                         "undeclared bytes must never produce evidence")

    def test_an_undeclared_captured_fact_cannot_satisfy_a_declared_input(self):
        # The declared fact is unbound; an UNDECLARED fact carrying the
        # approved value is present. Undeclared inputs must not substitute:
        # the assertion is UNRESOLVED on its own declared id.
        a = fx.assertion(
            aid="fact-scoped",
            subjects=[{"kind": "captured-fact", "fact_id": "fact.declared"}],
            evaluator={"id": "devgate.builtin.captured-fact-consistency",
                       "digest": "sha256:" + "a" * 64})
        out = evaluate.run([a], self.PACKAGE, ".",
                           captured_facts={"fact.undeclared": {"value": "widget"}})
        row = out["ledger"][0]
        self.assertEqual(row["outcome"], "UNRESOLVED")
        self.assertEqual(row["reason"], "captured-fact-missing:fact.declared")


if __name__ == "__main__":
    unittest.main()

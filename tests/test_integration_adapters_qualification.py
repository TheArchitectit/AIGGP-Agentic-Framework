# // spec: coh-int-01, coh-int-05, coh-int-06
"""DG02-U-078/082/083 qualification — adapter equivalence, error semantics and
the CI-to-hub nonpassing path (coh-int-01, coh-int-05, coh-int-06).

Sealed gaps: "Equivalent end-to-end canonical results across actual local and
CI adapters need row-bound evidence." / "A row-bound timeout and malformed
canonical result receipt is missing." / "The reviewed receipt does not
demonstrate the entire CI-to-hub nonpassing path."

Everything here runs the ACTUAL adapters on identical immutable inputs:

  * the local adapter is the real `scripts/coherence-local` (builder + the
    containerized driver, real podman, the PINNED image);
  * the CI adapter is the template's OWN two commands, extracted verbatim at
    test time (the test_coherence_local_wrapper extraction) and replayed;
  * the timeout/malformed receipt executes the template's OWN verdict logic
    (extracted verbatim) over the real failure shapes;
  * the CI-to-hub path runs the template's real gate block (GitHub expressions
    substituted, exactly as GitHub does before bash) for a gate that cannot
    run, then drives the conclusion that run recorded through the REAL hub
    monitor.

Honest NOT_RUN: a CI PLATFORM timeout that kills the adapter mid-wait is
platform behavior and cannot be created on this host; the receipt binds the
adapter's handling of that shape, through the template's own code.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from hub_monitor_harness import (  # noqa: E402
    _CollectSink,
    _hub_state,
    _start_fake_gh,
    _wire_gh,
)
from hub.monitor import MonitorLoop  # noqa: E402
from tests.fixtures.coherence import fixtures as fx  # noqa: E402
from tests.test_coherence_image_identity import ensure_pinned_image  # noqa: E402
from tests.test_coherence_local_wrapper import (  # noqa: E402
    _template_builder_command,
    _template_driver_command,
    _template_blocks,
)
from tests.test_coherence_workflow_template import _run_blocks  # noqa: E402

WRAPPER = REPO / "scripts" / "coherence-local"


def _substitute(argv: list, roots: dict, out_dir: Path, subject_name: str) -> list:
    reg = json.loads((REPO / "container" / "execution-profiles.json").read_text())
    prof = reg["profiles"][0]
    subs = {
        "$CAND_ROOT": str(roots["subject"].parent),
        "$SUBJECT": subject_name,
        "$COHERENCE_OPENSPEC_ROOT": str(roots["openspec"]),
        "$COHERENCE_POLICY_ROOT": str(roots["policy"]),
        "$COHERENCE_CONTEXT_ROOT": str(roots["context"]),
        "$OUT": str(out_dir),
        "$cp_out": str(out_dir),
        "$cp_ro": str(roots["openspec"]),
        "$cp_po": str(roots["policy"]),
        "$cp_ct": str(roots["context"]),
        "$COHERENCE_IMAGE": reg["image"],
        "$COHERENCE_PROFILE": prof["label"],
        "$DIGEST": prof["image_manifest_digest"],
    }
    out = []
    for arg in argv:
        for key, value in subs.items():
            arg = arg.replace(key, value)
        out.append(arg)
    return out


def _verdict_fragment() -> str:
    """The template's OWN exit/result agreement code, extracted verbatim
    (from `case "$CODE" in` to the closing `fi`)."""
    body = _template_blocks()
    m = re.search(r'(case "\$CODE" in.*?)\n(\s*)fi\b', body, re.S)
    assert m, "the template's verdict block changed shape — re-read this suite"
    return m.group(1) + "\nfi"


def _run_verdict(tmp_path: Path, code: int, result_payload: str | None) -> tuple:
    """Execute the template's verdict code against a real OUT directory in
    the state the given failure shape leaves it in."""
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    if result_payload is not None:
        (out / "result.json").write_text(result_payload, encoding="utf-8")
    script = (
        "note() { echo \"NOTE[$1] $2\"; }\n"
        f"OUT={json.dumps(str(out))}\n"
        "SUBJECT=subject\n"
        f"CODE={code}\n"
        "FAIL=0\n"
        + _verdict_fragment() + "\n"
        'echo "FAILSTATE=$FAIL"\n'
    )
    proc = subprocess.run(["bash", "-c", script], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=60)
    return proc.returncode, proc.stdout


@unittest.skipUnless(shutil.which("podman"), "podman not available")
class TestCohInt01EndToEndEquivalence(unittest.TestCase):
    """coh-int-01: identical immutable inputs through both actual adapters —
    equivalent canonical results, byte for byte."""

    def setUp(self):
        self.image = ensure_pinned_image(self)  # skips named when unpullable
        self.tmp = Path(tempfile.mkdtemp(prefix="dg-cohint01-"))
        fx.build_root(self.tmp, stage=2)
        self.roots = {
            "subject": self.tmp / "subject",
            "openspec": self.tmp / "openspec",
            "policy": self.tmp / "policy",
            "context": self.tmp / "ctx",
        }

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_the_local_and_ci_adapters_produce_equivalent_canonical_results(self):
        out_local = self.tmp / "out-local"
        out_ci = self.tmp / "out-ci"
        for d in (out_local, out_ci):
            d.mkdir()
            d.chmod(0o777)
        env = {**os.environ, **fx.cli_env(), "PYTHONPATH": "."}

        # CI adapter: the template's own two commands, replayed verbatim.
        builder = _substitute(_template_builder_command(), self.roots,
                              out_ci, "subject")
        driver = _substitute(_template_driver_command(), self.roots,
                             out_ci, "subject")
        b = subprocess.run(builder, cwd=str(REPO), env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        assert b.returncode == 0, f"CI builder failed: {b.stderr}"
        d = subprocess.run(driver, cwd=str(REPO), env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")

        # Local adapter: the real wrapper, full end-to-end (container included).
        local = subprocess.run(
            [str(WRAPPER), "--subject", str(self.roots["subject"]),
             "--openspec", str(self.roots["openspec"]),
             "--policy", str(self.roots["policy"]),
             "--context", str(self.roots["context"]),
             "--outputs", str(out_local)],
            env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=600)

        # Both adapters ran the same pinned service to completion ...
        assert local.returncode == d.returncode, (
            f"exit codes differ: local={local.returncode} ci={d.returncode}\n"
            f"local: {local.stderr[-800:]}\nci: {d.stderr[-800:]}")
        assert (out_local / "result.json").is_file(), local.stderr[-800:]
        assert (out_ci / "result.json").is_file(), d.stderr[-800:]

        # ... and produced equivalent canonical results — byte for byte.
        local_result = json.loads((out_local / "result.json").read_text())
        ci_result = json.loads((out_ci / "result.json").read_text())
        # Both runs must really have completed (not merely produced equal
        # ERROR envelopes — equal errors would be a vacuous pass here).
        assert local_result.get("decision") == "PASS", local_result
        assert local_result.get("error") is None, local_result
        self.assertEqual((out_local / "result.json").read_bytes(),
                         (out_ci / "result.json").read_bytes(),
                         "canonical results differ between the local and CI "
                         "adapters for identical immutable inputs")


class TestCohInt05AdapterErrorSemantics(unittest.TestCase):
    """coh-int-05: timeout and malformed-result shapes surface failed/error —
    never a neutral or passing check — through the template's own verdict code."""

    def test_a_timeout_shape_reports_a_failed_check_never_a_pass(self):
        # The adapter timed out waiting: the driver was killed mid-wait and no
        # canonical result exists (the real shape a CI timeout leaves behind).
        with tempfile.TemporaryDirectory(prefix="dg-cohint05-") as td:
            rc, out = _run_verdict(Path(td), 124, None)
        assert rc == 0, out
        assert "FAILSTATE=1" in out, out
        assert "NOTE[subject] FAIL" in out, out
        assert "UNREADABLE" in out, out
        assert "PASS" not in out, out

    def test_a_malformed_canonical_result_reports_a_failed_check_never_a_pass(self):
        with tempfile.TemporaryDirectory(prefix="dg-cohint05-") as td:
            rc, out = _run_verdict(Path(td), 0, "{not json")
        assert rc == 0, out
        assert "FAILSTATE=1" in out, out
        assert "NOTE[subject] FAIL" in out, out
        assert "PASS" not in out, out

    def test_a_disagreeing_exit_and_result_fails_closed(self):
        """Exit/result disagreement resolves never in favor of the more
        permissive signal (the template's own rule)."""
        with tempfile.TemporaryDirectory(prefix="dg-cohint05-") as td:
            rc, out = _run_verdict(Path(td), 0,
                                  json.dumps({"decision": "FAIL"}))
        assert rc == 0, out
        assert "FAILSTATE=1" in out, out
        assert "PASS" not in out, out

    def test_an_agreeing_pass_still_passes(self):
        """Negative control: the verdict code is not fail-shaped."""
        with tempfile.TemporaryDirectory(prefix="dg-cohint05-") as td:
            rc, out = _run_verdict(Path(td), 0,
                                  json.dumps({"decision": "PASS"}))
        assert rc == 0, out
        assert "FAILSTATE=0" in out, out
        assert "NOTE[subject] PASS" in out, out

    def test_the_local_adapter_surfaces_error_semantics_for_invalid_input(self):
        """'MUST surface ERROR semantics, never a default-allow': the real
        wrapper relays invalid input as exit 30 (ERROR class), never 0."""
        with tempfile.TemporaryDirectory(prefix="dg-cohint05w-") as td:
            tdp = Path(td)
            fx.build_root(tdp, stage=2)
            # Unbind the context: the builder refuses it — ERROR semantics.
            ctx = json.loads((tdp / "ctx" / "context.json").read_text())
            ctx.pop("policy_binding", None)
            (tdp / "ctx" / "context.json").write_text(json.dumps(ctx))
            proc = subprocess.run(
                [str(WRAPPER), "--subject", str(tdp / "subject"),
                 "--openspec", str(tdp / "openspec"),
                 "--policy", str(tdp / "policy"),
                 "--context", str(tdp / "ctx"),
                 "--outputs", str(tdp / "out"), "--build-only"],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120)
        assert proc.returncode == 30, (proc.returncode, proc.stderr[-500:])
        assert proc.returncode != 0


class TestCohInt06CiToHubNonpassingPath(unittest.TestCase):
    """coh-int-06: a named coherence gate that cannot run reports SKIPPED with
    a reason (non-zero job), and the hub records that conclusion as
    NON-PASSING — absence is never green."""

    def _run_gate_block(self, extra_env: dict) -> tuple:
        """Execute the template's REAL 'Run coherence gate' block, with the
        GitHub expressions substituted exactly as GitHub substitutes them
        before bash runs."""
        blocks = [b for b in _run_blocks() if "declare -A RES" in b]
        assert len(blocks) == 1, f"gate block shape changed: {len(blocks)}"
        script = blocks[0]
        script = script.replace("${{ steps.doctor.outputs.doctor }}", "ok")
        script = script.replace("${{ steps.doctor.outputs.doctor_reason }}", "")
        sandbox = Path(tempfile.mkdtemp(prefix="dg-cohint06-"))
        (sandbox / ".devgate").symlink_to(REPO)
        summary = sandbox / "summary.md"
        env = {**os.environ, **fx.cli_env(),
               "PYTHONPATH": ".", "GITHUB_STEP_SUMMARY": str(summary),
               "DEVGATE_PIN": "replay", "COHERENCE_SUBJECTS": "subject",
               "COHERENCE_PROFILE": "linux-amd64-v1",
               "COHERENCE_IMAGE": "ghcr.io/x/y",
               "COHERENCE_IMAGE_MANIFEST_DIGEST": "sha256:" + "a" * 64,
               # The block runs under `set -u`: every variable its conditionals
               # expand must exist — empty is what an unprovisioned job has.
               "COHERENCE_OPENSPEC_ROOT": "", "COHERENCE_POLICY_ROOT": "",
               "COHERENCE_CONTEXT_ROOT": "", "DEVGATE_HOST_WORK_ROOT": "",
               "RUNNER_WORKDIR": "",
               "RUNNER_TEMP": str(sandbox)}
        env.update(extra_env)
        proc = subprocess.run(["bash", "-c", script], cwd=str(sandbox),
                              env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120)
        text = summary.read_text(encoding="utf-8") if summary.exists() else ""
        return proc, text, sandbox

    def test_a_gate_that_cannot_run_reports_skipped_with_a_reason_and_non_zero(self):
        """Both cannot-run shapes report SKIPPED WITH A REASON and a non-zero
        job — a named gate never exits 0 having evaluated nothing."""
        real_digest = json.loads(
            (REPO / "container" / "execution-profiles.json").read_text()
        )["profiles"][0]["image_manifest_digest"]
        cases = [
            ({}, "SKIPPED (pinned digest"),
            ({"COHERENCE_IMAGE_MANIFEST_DIGEST": real_digest},
             "SKIPPED (control-plane inputs not provisioned"),
        ]
        for extra, expected in cases:
            with self.subTest(expected=expected):
                proc, text, sandbox = self._run_gate_block(extra)
                try:
                    assert expected in text, text
                    assert proc.returncode != 0, (proc.returncode, text)
                finally:
                    shutil.rmtree(sandbox, ignore_errors=True)

    def test_the_entire_ci_to_hub_nonpassing_path(self):
        """CI side (real gate block, cannot run) -> the platform conclusion it
        records -> the REAL hub monitor: non-passing, never green."""
        real_digest = json.loads(
            (REPO / "container" / "execution-profiles.json").read_text()
        )["profiles"][0]["image_manifest_digest"]
        proc, text, sandbox = self._run_gate_block(
            {"COHERENCE_IMAGE_MANIFEST_DIGEST": real_digest})
        shutil.rmtree(sandbox, ignore_errors=True)
        assert "SKIPPED (control-plane inputs not provisioned" in text, text
        assert proc.returncode != 0, (proc.returncode, text)

        # The platform records this job's conclusion as `failure` (non-zero
        # exit) — or `skipped` for a job-level skip. Both must land hub-side
        # as NON-PASSING states, and absence is its own non-passing state.
        state = _hub_state(Path(tempfile.mkdtemp(prefix="dg-cohint06h-")))
        state.config.watched_branches = ["main"]

        def check_runs(conclusion):
            return {
                "/repos/owner/repo": lambda: (200, {"default_branch": "main"}),
                "/repos/owner/repo/commits/main?per_page=1":
                    lambda: (200, {"sha": "e" * 40}),
                "/repos/owner/repo/commits/" + "e" * 40 + "/check-runs?per_page=100":
                    lambda: (200, {"check_runs": (
                        [{"id": 1, "name": "spec-coherence-gate",
                          "conclusion": conclusion}]
                        if conclusion else [])}),
            }

        # (a) the non-zero job: channel B's failure class.
        server, port = _start_fake_gh(check_runs("failure"))
        try:
            sink = _CollectSink()
            monitor = MonitorLoop(state, alert_sink=sink)
            _wire_gh(monitor, port)
            monitor._check_spec_coherence("owner/repo")
        finally:
            server.shutdown()
        assert any(a[1] == "coherence_failure" for a in sink.alerts), sink.alerts

        # (b) a workflow-level skip: the skip keeps its own non-passing class.
        now = __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc)
        server, port = _start_fake_gh({
            "/repos/owner/repo/actions/workflows?per_page=100":
                lambda: (200, {"workflows": [{"id": 7, "name": "Coherence Scan"}]}),
            "/repos/owner/repo/actions/workflows/7/runs?per_page=100":
                lambda: (200, {"workflow_runs": [{
                    "conclusion": "skipped", "head_branch": "main",
                    "completed_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "html_url": "https://example.invalid/skip"}]}),
        })
        try:
            sink = _CollectSink()
            monitor = MonitorLoop(state, alert_sink=sink)
            _wire_gh(monitor, port)
            monitor._check_spec_coherence("owner/repo")
        finally:
            server.shutdown()
        assert any(a[1] == "coherence_skipped" for a in sink.alerts), sink.alerts

        # (c) ABSENCE is its own non-passing state — never "no news is good".
        server, port = _start_fake_gh(check_runs(None))
        try:
            sink = _CollectSink()
            monitor = MonitorLoop(state, alert_sink=sink)
            _wire_gh(monitor, port)
            monitor._check_spec_coherence("owner/repo")
        finally:
            server.shutdown()
        assert any(a[1] == "coherence_absent" for a in sink.alerts), sink.alerts

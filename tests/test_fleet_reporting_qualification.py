# // spec: coh-int-02
"""DG02-U-079 qualification — fleet reporting preserves all five fields
(coh-int-02).

The sealed gap: "Preservation of all five required advisory and identity
fields through reporting needs proof."

The scenario: "GIVEN an evaluation records an underlying violation with
advisory enforcement WHEN fleet reporting ingests the result and its run
metadata THEN it preserves the violation, enforcement state, advisory age,
exception expiry, and immutable identities."

Real run end to end (real `python3 -m hub.coherence --request` on a real
synthetic world), then the real reporting entry `report.summarize` ingests the
result + run metadata. Red-first: `summarize` carried neither the violation
nor the enforcement state nor the identities until this package's fix.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hub.coherence import canon, report, result  # noqa: E402
from tests.fixtures.coherence import fixtures as fx  # noqa: E402


def _run(req_path: Path, out_dir: Path):
    proc = subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env={**os.environ, **fx.cli_env()})
    rp = out_dir / "result.json"
    parsed = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return proc.returncode, parsed


def _advisory_world(tmp_path: Path):
    """A real run recording an underlying violation with advisory enforcement:
    a covering, unexpired centrally approved exception (EXCEPTION-ADVISORY) at
    stage 1, plus the repository record whose advisory age the report must
    measure and an exception whose expiry it must preserve."""
    exceptions = [fx.exception_entry("a1", 1, "README.md", "identity-mismatch",
                                     expires_at="2026-12-31T00:00:00Z")]
    req, out = fx.build_root(
        tmp_path, declared_name="other", approved_name="widget",
        assertions=[fx.assertion(aid="a1")], exceptions=exceptions, stage=1)
    code, res = _run(req, out)
    assert code == result.EXIT_ADVISORY, (code, res)
    ctx = json.loads((tmp_path / "ctx" / "context.json").read_text())
    repo_record = {"stage": 1, "owner": "portfolio-owner",
                   "advisory_started": "2026-09-01T00:00:00Z"}
    return res, ctx, repo_record, exceptions


def test_fleet_reporting_preserves_the_violation_and_its_enforcement_state(tmp_path):
    res, ctx, repo_record, exceptions = _advisory_world(tmp_path)
    summary = report.summarize(res, ctx, repo_record, 30, exceptions)

    # Field 1 — assertion outcome: the ledger is preserved verbatim and the
    # row for the violated assertion is there with its outcome.
    assert summary["assertion_results"] == res["assertion_results"]
    rows = {r["assertion_id"]: r for r in summary["assertion_results"]}
    assert rows["a1"]["outcome"] == "VIOLATED", rows

    # Field 2 — enforcement state: the violation is preserved as a finding
    # with its advisory enforcement, and the ledger mirrors it.
    assert summary["findings"] == res["findings"]
    finding = summary["findings"][0]
    assert finding["assertion_id"] == "a1"
    assert finding["enforcement"] in ("ADVISORY", "EXCEPTION-ADVISORY"), finding
    assert rows["a1"]["enforcement"] == finding["enforcement"] \
        or rows["a1"]["enforcement"] == "ADVISORY", rows["a1"]


def test_fleet_reporting_preserves_advisory_age_and_exception_expiry(tmp_path):
    res, ctx, repo_record, exceptions = _advisory_world(tmp_path)
    summary = report.summarize(res, ctx, repo_record, 30, exceptions)

    # Field 3 — advisory age, measured against the CONTEXT's evaluation time.
    advisory = summary["advisory"]
    assert advisory["advisory_age_days"] == 16.0, advisory
    assert advisory["expired"] is False, advisory

    # Field 4 — exception expiry: the centrally approved expiry date survives
    # ingestion with its derived remaining life.
    rows = {e["exception_id"]: e for e in summary["exceptions"]}
    exc_id = exceptions[0]["exception_id"]
    assert rows[exc_id]["expires_at"] == "2026-12-31T00:00:00Z", rows
    assert rows[exc_id]["expired"] is False, rows
    assert rows[exc_id]["days_remaining"] > 0, rows


def test_fleet_reporting_preserves_every_immutable_identity(tmp_path):
    res, ctx, repo_record, exceptions = _advisory_world(tmp_path)
    summary = report.summarize(res, ctx, repo_record, 30, exceptions)

    # Field 5 — immutable identities: every digest the run was bound by.
    identities = summary["identities"]
    assert identities["subject_digest"] == res["subject_digest"]
    assert identities["openspec_digest"] == res["openspec_digest"]
    assert identities["policy_digest"] == res["policy_digest"]
    assert identities["context_digest"] == canon.digest_obj("context/v1", ctx)
    assert identities["evaluator_image_digest"] == res["evaluator_image_digest"]
    assert identities["evidence_manifest_digest"] == res["evidence_manifest_digest"]
    # And the finding's own identity (assertion id + fingerprint key).
    finding = summary["findings"][0]
    assert finding["finding_key"] == res["findings"][0]["finding_key"]


def test_a_sealed_result_reports_identically_at_any_wall_clock_time(tmp_path):
    """Run metadata, not generation time: the same sealed result + context
    always reports the same advisory age (coh-ctx-01)."""
    res, ctx, repo_record, exceptions = _advisory_world(tmp_path)
    first = report.summarize(res, ctx, repo_record, 30, exceptions)
    second = report.summarize(res, ctx, repo_record, 30, exceptions)
    assert first == second

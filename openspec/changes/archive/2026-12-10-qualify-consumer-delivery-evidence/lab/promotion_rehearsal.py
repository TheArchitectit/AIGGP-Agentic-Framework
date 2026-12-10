"""Hermetic, non-authorizing rehearsal for delivery tasks 2.2 and 4.1.

The rehearsal binds the existing hosted PR #65 receipt, a deterministic
package of pinned synthetic consumer source, separate test-only approval,
recovery fixture bytes, and readback from an isolated directory. It has no network or
deployment adapter. The repository has no verified deployment-approval
interface, so a fixture pass is never production acceptance.
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from io import BytesIO
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from hub.coherence import attest, canon, ed25519_vetted, manifest


ROOT = Path(__file__).resolve().parents[5]
# The package archived 2026-12-10 (the wave): the lab module moved one level
# deeper (openspec/changes/archive/<date>-<name>/lab/), so the repo root is
# parents[5] now (was parents[4] at the active location) and CHANGE names the
# archived package. The rehearsal replays the archived run — the fixtures are
# the repo's templates/ + the package's own receipts/ and lab/fixtures/.
CHANGE = ROOT / "openspec" / "changes" / "archive" / "2026-12-10-qualify-consumer-delivery-evidence"
HOSTED_RECEIPTS = CHANGE / "receipts" / "hosted.json"
ARTIFACT_FIXTURE = ROOT / "templates" / "consumer-delivery-reference" / "app.py"
RECOVERY_FIXTURE = CHANGE / "lab" / "fixtures" / "recovery-state.json"

REPO = "TheArchitectit/AIGGP-Agentic-Framework"
PR = 65
HEAD = "27e177d3525602d302008d5f7baf7ef8ed7eeda3"
MERGE = "9a60f46b879cb77a6667a81865918fba6a0aec9a"
TOOL = "bdbd450e0275a05b319ce29d83f761e8ed552e69"
ARTIFACT_FIXTURE_SHA256 = "d1e419d2bd1069b30dc533641d8e9e0e09174e255e49c12c42eeddf795159ce5"
ARTIFACT_PACKAGE_SHA256 = "d06cd121b086c9f5d1a5080c7600f2676681b1971f117757c813e34da6d13c65"
RECOVERY_FIXTURE_SHA256 = "6bbc20365979e3710125f7631a5d15703d004b8582b6cf7827a64cbb5fbb2d62"
APP_ID = 2550930
CHECK_NAMES = {
    "Text integrity (charset / encoding / corruption)",
    "Synthetic source behavior",
}
RUNS = {
    "Text integrity (charset / encoding / corruption)": (46031782121, 140617140858, 140618583112),
    "Synthetic source behavior": (46031781967, 140617139630, 140618597712),
}
DESTINATION = "fixture://consumer-stage"
MAX_APPROVAL_SECONDS = 15 * 60
HEX64 = re.compile(r"^[0-9a-f]{64}$")


class RehearsalRejected(ValueError):
    """A fixture input did not satisfy the bounded rehearsal contract."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("ascii")


def source_checks(receipt_path: Path = HOSTED_RECEIPTS) -> list[dict]:
    """Compose only the pinned, known-success checks; never trust candidate claims."""
    try:
        receipts = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RehearsalRejected("hosted-receipt-unavailable-or-invalid") from exc
    require(isinstance(receipts, list), "hosted-receipt-malformed")
    rows = [r for r in receipts if isinstance(r, dict) and r.get("case") == "pass"
            and r.get("pr") == PR]
    require(len(rows) == 2, "missing-or-duplicate-source-check")
    require({r.get("name") for r in rows} == CHECK_NAMES, "unexpected-source-check-set")
    for row in rows:
        run_id, job_id, app_check_id = RUNS[row["name"]]
        require(row.get("head_sha") == HEAD and row.get("tested_checkout") == MERGE
                and row.get("observed_merge") == MERGE, "stale-or-wrong-source-revision")
        require(row.get("tool") == TOOL and row.get("approved_tool") == TOOL,
                "stale-or-unapproved-tool-pin")
        require(row.get("event") == "pull_request" and row.get("native_result") == "success"
                and row.get("app_result") == "success" and row.get("run") == run_id
                and row.get("attempt") == 1, "failed-or-wrong-source-check")
        require(row.get("skipped") == [], "source-check-skipped-step")
        require(row.get("runner_id", 0) > 0 and row.get("labels") == ["ubuntu-latest"],
                "unexpected-runner-source")
        require(row.get("job_url") ==
            f"https://github.com/{REPO}/actions/runs/{run_id}/job/{job_id}"
                and row.get("app_url") == f"https://github.com/{REPO}/runs/{app_check_id}",
                "unexpected-check-producer")
    return [{"name": row["name"], "source": "GitHub Actions + Mission Control",
             "app_id": APP_ID, "head": HEAD, "tested_merge": MERGE,
             "tool": TOOL, "runner_id": row["runner_id"],
             "job_url": row["job_url"], "app_url": row["app_url"],
             "result": "success"} for row in sorted(rows, key=lambda x: x["name"])]


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RehearsalRejected(reason)


def _time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise RehearsalRejected("approval-time-invalid") from exc
    require(parsed.tzinfo is not None, "approval-time-must-be-zoned")
    return parsed.astimezone(timezone.utc)


def artifact_files() -> dict[str, bytes]:
    """Reproducible synthetic consumer package from the independently pinned app."""
    try:
        app = ARTIFACT_FIXTURE.read_bytes()
    except OSError as exc:
        raise RehearsalRejected("consumer-source-fixture-unavailable") from exc
    require(sha256(app) == ARTIFACT_FIXTURE_SHA256, "unapproved-consumer-fixture-bytes")
    return {"README.md": b"# product: widget\n", "app.py": app}


def artifact_bytes() -> bytes:
    """Deterministic ZIP_STORED package; paths and bytes are allowlisted above."""
    stream = BytesIO()
    with ZipFile(stream, "w", compression=ZIP_STORED) as archive:
        for name, data in sorted(artifact_files().items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_STORED
            info.create_system = 3  # force Unix metadata on Windows and Unix
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    package = stream.getvalue()
    require(sha256(package) == ARTIFACT_PACKAGE_SHA256,
            "consumer-artifact-package-digest-mismatch")
    return package


def _subject_digest(files: dict[str, bytes]) -> str:
    """Run the repository's real subject manifest over exact packaged bytes."""
    with tempfile.TemporaryDirectory(prefix="aiggp-promotion-subject-") as td:
        root = Path(td)
        for name, data in files.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        return manifest.build(str(root))["subject_digest"]


def evaluate(candidate: dict, approval: dict, approval_public_key: bytes,
             readback: dict, *, now: str, sealed_run_dir: Path,
             readback_root: Path,
             signer_set: dict, receipt_path: Path = HOSTED_RECEIPTS,
             recovery_path: Path = RECOVERY_FIXTURE) -> dict:
    """Verify fixture bindings and return a fixture-only result, never a grant."""
    require(isinstance(candidate, dict), "candidate-malformed")
    checks = source_checks(receipt_path)
    require(candidate.get("source_repo") == REPO and candidate.get("source_pr") == PR
            and candidate.get("source_sha") == HEAD, "candidate-source-mismatch")
    files = artifact_files()
    artifact = artifact_bytes()
    try:
        recovery = recovery_path.read_bytes()
    except OSError as exc:
        raise RehearsalRejected("recovery-fixture-unavailable") from exc
    artifact_digest, recovery_digest = sha256(artifact), sha256(recovery)
    require(recovery_digest == RECOVERY_FIXTURE_SHA256,
            "unapproved-recovery-fixture-bytes")
    subject_digest = _subject_digest(files)
    require(candidate.get("subject_digest") == subject_digest,
            "candidate-subject-digest-mismatch")
    candidate_artifact_digest = candidate.get("artifact_sha256")
    require(isinstance(candidate_artifact_digest, str)
            and HEX64.fullmatch(candidate_artifact_digest) is not None
            and candidate_artifact_digest == artifact_digest,
            "artifact-bytes-digest-mismatch")
    require(candidate.get("recovery_ref") == "fixture:recovery-state-v1"
            and candidate.get("recovery_sha256") == recovery_digest,
            "recovery-reference-or-digest-mismatch")
    require(candidate.get("destination") == DESTINATION, "candidate-destination-out-of-scope")
    require(isinstance(sealed_run_dir, (str, Path))
            and isinstance(signer_set, dict)
            and isinstance(signer_set.get("signers"), list),
            "sealed-promotion-input-malformed")
    try:
        ok, reason = attest.verify_promotion(str(sealed_run_dir), signer_set,
                                             subject_digest)
    except (OSError, ValueError, TypeError, KeyError):
        raise RehearsalRejected("sealed-promotion-malformed") from None
    require(ok, "sealed-promotion-invalid:" + reason)
    try:
        result_doc = json.loads((Path(sealed_run_dir) / "result.json").read_text(encoding="utf-8"))
        context = json.loads((Path(sealed_run_dir).parent / "ctx" / "context.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RehearsalRejected("sealed-promotion-malformed") from exc
    require(isinstance(result_doc, dict) and isinstance(context, dict)
            and result_doc.get("decision") == "PASS"
            and result_doc.get("semantics") == "fresh-promotion"
            and result_doc.get("subject_digest") == subject_digest
            and result_doc.get("context_digest") == canon.digest_obj("context/v1", context)
            and context.get("stage", 0) >= 2
            and context.get("semantics") == "fresh-promotion",
            "sealed-decision-not-promotion-pass")

    require(isinstance(approval, dict), "approval-malformed")
    expected = {
        "schema": "aiggp.fixture-approval/v1",
        "authority": "test-only-fixture-approver",
        "scope": REPO,
        "source_sha": HEAD,
        "subject_digest": subject_digest,
        "artifact_sha256": artifact_digest,
        "recovery_ref": "fixture:recovery-state-v1",
        "recovery_sha256": recovery_digest,
        "destination": DESTINATION,
        "issued_at": approval.get("issued_at"),
        "expires_at": approval.get("expires_at"),
    }
    require({k: approval.get(k) for k in expected} == expected,
            "approval-scope-or-binding-mismatch")
    issued, expiry = (_time(approval[k]) for k in ("issued_at", "expires_at"))
    current = _time(now)
    duration = (expiry - issued).total_seconds()
    require(0 < duration <= MAX_APPROVAL_SECONDS and issued <= current <= expiry,
            "approval-outside-bounded-validity-window")
    signature_hex = approval.get("signature_hex", "")
    require(isinstance(signature_hex, str) and re.fullmatch(r"[0-9a-f]{128}", signature_hex)
            is not None, "approval-signature-malformed")
    signed = {k: approval[k] for k in expected}
    require(ed25519_vetted.verify(approval_public_key, canonical(signed),
                                  bytes.fromhex(signature_hex)),
            "approval-signature-invalid")

    # Validate approval before reading the isolated destination observation.
    require(isinstance(readback, dict) and readback.get("destination") == DESTINATION,
            "readback-destination-mismatch")
    require(readback.get("artifact_path") == "consumer-artifact.zip"
            and isinstance(readback_root, (str, Path)), "readback-path-out-of-scope")
    raw_root = Path(readback_root)
    require(not raw_root.is_symlink(), "readback-root-out-of-scope")
    root = raw_root.resolve()
    target = root / "consumer-artifact.zip"
    require(target.parent == root and root.is_dir() and not target.is_symlink()
            and target.is_file(), "destination-readback-unavailable")
    try:
        observed = target.read_bytes()
    except OSError:
        raise RehearsalRejected("destination-readback-unavailable") from None
    require(isinstance(observed, bytes) and sha256(observed) == artifact_digest,
            "destination-readback-digest-mismatch")
    require(readback.get("subject_digest") == subject_digest,
            "destination-readback-subject-mismatch")

    # Explicitly non-authorizing: the repo has no verified deployment approval
    # interface or owner grant. These checks test bindings only in a local lab.
    return {
        "verdict": "FIXTURE_PASS",
        "fixture_only": True,
        "production_authorizing": False,
        "acceptance": "OPEN",
        "reason": "deployment approval interface and accountable owner remain unverified",
        "source_sha": HEAD,
        "checks": [{"name": row["name"], "result": "success"} for row in checks],
        "subject_digest": subject_digest,
        "artifact_sha256": artifact_digest,
        "recovery_ref": "fixture:recovery-state-v1",
        "recovery_sha256": recovery_digest,
        "destination": DESTINATION,
        "readback_sha256": sha256(observed),
        "approval_authority": "test-only-fixture-approver",
        "approval_valid_until": approval["expires_at"],
    }

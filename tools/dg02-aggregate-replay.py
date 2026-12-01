#!/usr/bin/env python3
"""Replay archive relocation and coherent-forgery negative controls."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / "tools" / "dg02-aggregate-validate.py"
DEFAULT_CHANGE_ROOT = "openspec/changes/dg-02-evidence-ledger-reconciliation"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def digest(raw: bytes) -> str:
    return "sha256:" + sha256(raw)


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def copy_package(source_root: Path, target_root: Path) -> None:
    source = ROOT / source_root / "aggregate"
    target = target_root / "aggregate"
    shutil.copytree(source, target)


def validator_command(args: argparse.Namespace, change_root: str) -> list[str]:
    return [
        sys.executable,
        str(VALIDATOR),
        "--revision", args.revision,
        "--receipt-revision", args.receipt_revision,
        "--source-root", args.source_root,
        "--change-root", change_root,
        "--audit-receipt", args.audit_receipt,
        "--expected-audit-receipt-sha256", args.expected_audit_receipt_sha256,
        "--expected-aggregate-sha256", args.expected_aggregate_sha256,
        "--expected-evidence-digest", args.expected_evidence_digest,
    ]


def run_validator(args: argparse.Namespace, change_root: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        validator_command(args, change_root), cwd=ROOT,
        text=True, capture_output=True,
    )


def ensure_temp_root_is_contained(temp_path: Path) -> str:
    resolved = temp_path.resolve()
    if not resolved.is_relative_to(ROOT.resolve()):
        raise RuntimeError("temporary replay directory escaped repository root")
    return resolved.relative_to(ROOT.resolve()).as_posix()


def cleanup_temp(path: Path) -> None:
    """Retry Windows antivirus/indexer file locks before leaving the replay."""
    for attempt in range(6):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.2)


def verify_archive_relocation(args: argparse.Namespace) -> None:
    """Copy sealed output under an archive-like root and rerun the verifier."""
    temporary = Path(tempfile.mkdtemp(prefix=".dg02-archive-replay-", dir=ROOT))
    try:
        target_root = temporary
        relative_root = ensure_temp_root_is_contained(target_root)
        copy_package(Path(args.change_root), target_root)
        result = run_validator(args, relative_root)
        if result.returncode:
            raise RuntimeError(
                "archive relocation replay failed: " + result.stdout + " " + result.stderr
            )
    finally:
        cleanup_temp(temporary)


def rehash_forgery(args: argparse.Namespace) -> None:
    """Change and coherently reseal artifacts, then retain original external pins."""
    temporary = Path(tempfile.mkdtemp(prefix=".dg02-forgery-replay-", dir=ROOT))
    try:
        target_root = temporary
        relative_root = ensure_temp_root_is_contained(target_root)
        copy_package(Path(args.change_root), target_root)
        aggregate_dir = target_root / "aggregate"
        report_path = aggregate_dir / "disposition.jsonl"
        rows = [json.loads(line) for line in report_path.read_text(encoding="utf-8").splitlines()]
        rows[0]["historical_reviewer"] = "forged-but-rehashed"
        forged_report = b"\n".join(canonical_json(row) for row in rows) + b"\n"
        report_path.write_bytes(forged_report)

        inputs_path = aggregate_dir / "input-manifest.json"
        inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
        inputs["aggregate_sha256"] = digest(forged_report)
        forged_inputs = canonical_json(inputs) + b"\n"
        inputs_path.write_bytes(forged_inputs)

        evidence_dir = aggregate_dir / "evidence"
        manifest_path = evidence_dir / "evidence-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        objects = [item for item in manifest["objects"] if item.get("assertion_id") == "dg02.aggregate"]
        if len(objects) != 1:
            raise RuntimeError("fixture aggregate evidence finding is missing or duplicated")
        relative_finding = PurePosixPath(objects[0]["path"])
        if relative_finding.is_absolute() or ".." in relative_finding.parts:
            raise RuntimeError("fixture evidence path is unsafe")
        finding_path = evidence_dir.joinpath(*relative_finding.parts)
        if not finding_path.resolve().is_relative_to(evidence_dir.resolve()):
            raise RuntimeError("fixture evidence path escapes bundle")
        finding = json.loads(finding_path.read_text(encoding="utf-8"))
        for section in ("expected", "observed"):
            finding[section]["aggregate_sha256"] = digest(forged_report)
            finding[section]["input_manifest_sha256"] = digest(forged_inputs)

        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from hub.coherence import evidence

        new_evidence_digest = evidence.seal([finding], str(evidence_dir))
        pin_path = aggregate_dir / "seal-pin.json"
        pin = json.loads(pin_path.read_text(encoding="utf-8"))
        pin["aggregate_sha256"] = digest(forged_report)
        pin["input_manifest_sha256"] = digest(forged_inputs)
        pin["evidence_manifest_digest"] = new_evidence_digest
        pin_path.write_bytes(canonical_json(pin) + b"\n")

        readme = (aggregate_dir / "README.md").read_text(encoding="utf-8")
        readme = readme.replace(args.expected_aggregate_sha256, digest(forged_report))
        readme = readme.replace(args.expected_evidence_digest, new_evidence_digest)
        (aggregate_dir / "README.md").write_text(readme, encoding="utf-8", newline="\n")

        rejected = run_validator(args, relative_root)
        combined = rejected.stdout + rejected.stderr
        if rejected.returncode == 0:
            raise RuntimeError("coherently rehashed forgery was accepted")
        if "raw aggregate bytes differ from externally supplied expected SHA-256" not in combined:
            raise RuntimeError("forgery rejected for an unexpected reason: " + combined)
    finally:
        cleanup_temp(temporary)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--receipt-revision", required=True)
    parser.add_argument("--source-root", default=DEFAULT_CHANGE_ROOT)
    parser.add_argument("--change-root", default=DEFAULT_CHANGE_ROOT)
    parser.add_argument("--audit-receipt", required=True)
    parser.add_argument("--expected-audit-receipt-sha256", required=True)
    parser.add_argument("--expected-aggregate-sha256", required=True)
    parser.add_argument("--expected-evidence-digest", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        verify_archive_relocation(args)
        print("archive relocation: PASS")
        rehash_forgery(args)
        print("coherently rehashed forgery against original external pins: REJECTED")
        return 0
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"dg02-aggregate-replay: FAIL — {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Fail-closed verifier for the DG-02 aggregate and sealed evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CHANGE_ROOT = "openspec/changes/dg-02-evidence-ledger-reconciliation"
GENERATOR = ROOT / "tools" / "dg02-aggregate-generate.py"
EVIDENCE_VALIDATOR = ROOT / "scripts" / "evidence-validate.py"


class AggregateError(RuntimeError):
    """A validation failure."""


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob(revision: str, path: str) -> bytes:
    result = subprocess.run(
        ["git", "cat-file", "blob", f"{revision}:{path}"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout


def relative_path(value: str, label: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise AggregateError(f"{label}: noncanonical or Windows-qualified path {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value or not path.parts or any(part in ("", ".", "..") for part in path.parts):
        raise AggregateError(f"{label}: unsafe relative path {value!r}")
    return path.as_posix()


def checked_output_root(value: str) -> Path:
    """Resolve the caller's artifact root and reject checkout escapes via reparse points."""
    relative = relative_path(value, "output root")
    checkout = ROOT.resolve(strict=True)
    candidate = (checkout / Path(*PurePosixPath(relative).parts)).resolve(strict=False)
    if not candidate.is_relative_to(checkout):
        raise AggregateError("output root resolves outside the checkout")
    return candidate


def parse_json(raw: bytes, label: str) -> Any:
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AggregateError(f"{label}: invalid JSON: {error}") from error


def expected_digest(value: str, label: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", value):
        raise AggregateError(f"{label}: external expected digest is empty or malformed")
    return value


def run_generator(args: argparse.Namespace, aggregate_path: Path, inputs_path: Path) -> None:
    command = [
        sys.executable,
        str(GENERATOR),
        "--revision", args.revision,
        "--receipt-revision", args.receipt_revision,
        "--source-root", args.source_root,
        "--change-root", args.change_root,
        "--audit-receipt", args.audit_receipt,
        "--expected-audit-receipt-sha256", args.expected_audit_receipt_sha256,
        "--write",
        "--aggregate-output", str(aggregate_path),
        "--inputs-output", str(inputs_path),
    ]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if result.returncode:
        raise AggregateError(f"exact Git-blob reconstruction failed: {result.stdout} {result.stderr}")


def validate_seal_bundle(bundle: Path, expected_manifest_digest: str) -> None:
    result = subprocess.run(
        [sys.executable, str(EVIDENCE_VALIDATOR), str(bundle), "--expected", expected_manifest_digest],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    if result.returncode:
        raise AggregateError(f"aggregate evidence-validate.py failed: {result.stdout} {result.stderr}")


def validate_seal_payload(
    bundle: Path,
    expected_manifest_digest: str,
    aggregate_sha256: str,
    input_manifest_sha256: str,
    expected_receipt_sha256: str,
) -> None:
    validate_seal_bundle(bundle, expected_manifest_digest)
    manifest = parse_json((bundle / "evidence-manifest.json").read_bytes(), "aggregate evidence manifest")
    objects = manifest.get("objects", [])
    aggregate_objects = [item for item in objects if item.get("assertion_id") == "dg02.aggregate"]
    if len(aggregate_objects) != 1:
        raise AggregateError("aggregate evidence must contain exactly one dg02.aggregate finding")
    declared_files = {"evidence-manifest.json"}
    for item in objects:
        relative = relative_path(item.get("path", ""), "aggregate evidence object path")
        object_file = bundle.joinpath(*PurePosixPath(relative).parts)
        if not object_file.resolve().is_relative_to(bundle.resolve()):
            raise AggregateError("aggregate evidence object escapes its evidence bundle")
        declared_files.add(relative)
    actual_files = {
        path.relative_to(bundle).as_posix()
        for path in bundle.rglob("*")
        if path.is_file()
    }
    if actual_files != declared_files:
        raise AggregateError("aggregate evidence bundle has missing or unreferenced files")
    object_path = relative_path(aggregate_objects[0].get("path", ""), "aggregate finding path")
    finding_path = bundle.joinpath(*PurePosixPath(object_path).parts)
    if not finding_path.resolve().is_relative_to(bundle.resolve()):
        raise AggregateError("aggregate finding escapes its evidence bundle")
    finding = parse_json(finding_path.read_bytes(), "aggregate finding")
    for section in ("expected", "observed"):
        payload = finding.get(section)
        if not isinstance(payload, dict):
            raise AggregateError(f"aggregate finding has no {section} digest map")
        if payload.get("aggregate_sha256") != aggregate_sha256:
            raise AggregateError(f"aggregate finding {section} raw JSONL hash mismatch")
        if payload.get("input_manifest_sha256") != input_manifest_sha256:
            raise AggregateError(f"aggregate finding {section} input-manifest hash mismatch")
    if finding["observed"].get("row_count") != 182:
        raise AggregateError("aggregate finding does not bind 182 rows")
    review = finding["observed"].get("independent_review")
    if not isinstance(review, dict) or review.get("receipt_sha256") != expected_receipt_sha256:
        raise AggregateError("aggregate finding does not bind the externally pinned audit receipt")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="public source commit containing batches 001–017")
    parser.add_argument("--receipt-revision", required=True, help="later public commit containing audit receipt")
    parser.add_argument("--source-root", default=DEFAULT_CHANGE_ROOT, help="historical source package path")
    parser.add_argument("--change-root", default=DEFAULT_CHANGE_ROOT, help="current active or archived artifact path")
    parser.add_argument("--audit-receipt", required=True, help="repository-relative pre-seal independent receipt")
    parser.add_argument("--expected-audit-receipt-sha256", required=True, help="external raw receipt hash")
    parser.add_argument("--expected-aggregate-sha256", required=True, help="independently reviewed raw JSONL hash")
    parser.add_argument("--expected-evidence-digest", required=True, help="independently reviewed sealed manifest digest")
    args = parser.parse_args()

    try:
        expected_receipt = expected_digest(args.expected_audit_receipt_sha256, "audit receipt")
        expected_aggregate = expected_digest(args.expected_aggregate_sha256, "aggregate")
        expected_evidence = expected_digest(args.expected_evidence_digest, "aggregate evidence")
        source_root = relative_path(args.source_root, "source root")
        change_root = checked_output_root(args.change_root)
        receipt_path = relative_path(args.audit_receipt, "receipt path")

        aggregate_path = change_root / "aggregate" / "disposition.jsonl"
        inputs_path = change_root / "aggregate" / "input-manifest.json"
        pin_path = change_root / "aggregate" / "seal-pin.json"
        evidence_dir = change_root / "aggregate" / "evidence"
        actual_aggregate = aggregate_path.read_bytes()
        actual_inputs = inputs_path.read_bytes()
        pin = parse_json(pin_path.read_bytes(), str(pin_path))

        if "sha256:" + sha256(actual_aggregate) != expected_aggregate:
            raise AggregateError("raw aggregate bytes differ from externally supplied expected SHA-256")
        if pin.get("aggregate_sha256") != expected_aggregate:
            raise AggregateError("OpenSpec seal pin does not match the external aggregate digest")
        if pin.get("evidence_manifest_digest") != expected_evidence:
            raise AggregateError("OpenSpec seal pin does not match the external evidence digest")
        if pin.get("source_revision") != args.revision:
            raise AggregateError("seal pin source revision differs from requested source commit")
        if pin.get("receipt_revision") != args.receipt_revision:
            raise AggregateError("seal pin receipt revision differs from requested receipt commit")
        if pin.get("row_count") != 182:
            raise AggregateError("OpenSpec seal pin does not declare exactly 182 rows")
        if "sha256:" + sha256(actual_inputs) != pin.get("input_manifest_sha256"):
            raise AggregateError("input manifest raw bytes differ from OpenSpec pin")

        receipt_raw = git_blob(args.receipt_revision, receipt_path)
        if "sha256:" + sha256(receipt_raw) != expected_receipt:
            raise AggregateError("raw independent receipt differs from the external expected SHA-256")
        delivered_receipt = (change_root / "aggregate" / "independent-audit.json").read_bytes()
        if delivered_receipt != receipt_raw:
            raise AggregateError("delivered independent receipt differs from exact pinned Git bytes")
        review_pin = pin.get("independent_review")
        if not isinstance(review_pin, dict) or review_pin.get("receipt_sha256") != expected_receipt:
            raise AggregateError("OpenSpec seal pin does not bind the external audit receipt")

        with tempfile.TemporaryDirectory(prefix="dg02-aggregate-check-") as directory:
            temporary = Path(directory)
            rebuilt_aggregate = temporary / "disposition.jsonl"
            rebuilt_inputs = temporary / "input-manifest.json"
            run_generator(args, rebuilt_aggregate, rebuilt_inputs)
            if rebuilt_aggregate.read_bytes() != actual_aggregate:
                raise AggregateError("aggregate differs from exact source/receipt Git reconstruction")
            if rebuilt_inputs.read_bytes() != actual_inputs:
                raise AggregateError("input manifest differs from exact source/receipt Git reconstruction")

        rows = [json.loads(line) for line in actual_aggregate.splitlines() if line.strip()]
        ids = [row.get("row_id") for row in rows]
        if ids != [f"DG02-U-{number:03d}" for number in range(1, 183)]:
            raise AggregateError("aggregate does not contain exactly 182 unique ordered source rows")
        if any(row.get("finding") != "UNPROVEN" for row in rows):
            raise AggregateError("aggregate contains a verdict other than UNPROVEN")
        if any(row.get("proof_conjuncts", {}).get("transition") != "NONE" for row in rows):
            raise AggregateError("aggregate contains an invented lifecycle transition")

        validate_seal_payload(
            evidence_dir,
            expected_evidence,
            expected_aggregate,
            pin["input_manifest_sha256"],
            expected_receipt,
        )
        print(
            "dg02-aggregate-validate: VALID — 182 rows reconstructed from exact Git blobs; "
            "aggregate seal accepted; 17 source bundles accepted"
        )
        print(f"aggregate={expected_aggregate} evidence={expected_evidence} receipt={expected_receipt}")
        return 0
    except (AggregateError, OSError, KeyError, TypeError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        print(f"dg02-aggregate-validate: INVALID — {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

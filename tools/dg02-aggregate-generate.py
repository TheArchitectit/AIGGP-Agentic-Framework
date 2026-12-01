#!/usr/bin/env python3
"""Rebuild DG-02 aggregate JSONL from exact Git blobs and seal it."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

DEFAULT_CHANGE_ROOT = "openspec/changes/dg-02-evidence-ledger-reconciliation"
AUDIT_FORMAT = "dg02-independent-roster-audit/v1"
AUDIT_REVIEWER = "Codex independent DG-02 repository audit"
ROW_FORMAT = "dg02-aggregate-review-row/v1"


class AggregateError(RuntimeError):
    """Raised when an input or binding is invalid."""


@dataclass
class SourceRow:
    number: int
    batch: str
    batch_root: str
    disposition_path: str
    disposition_file_sha256: str
    line_number: int
    line_sha256: str
    disposition: dict[str, Any]
    batch_manifest_path: str
    batch_manifest_sha256: str
    batch_manifest: dict[str, Any]
    batch_readme_path: str
    batch_readme_sha256: str
    evidence_manifest_path: str
    evidence_manifest_sha256: str
    evidence_manifest: dict[str, Any]
    leaf_object: dict[str, Any]
    leaf_path: str
    leaf_file_sha256: str
    leaf: dict[str, Any]
    receipt_path: str | None
    receipt_sha256: str | None
    receipt: dict[str, Any] | None


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def git_blob(revision: str, path: str) -> bytes:
    """Read exact Git blob bytes, avoiding checkout EOL/path conversion."""
    result = subprocess.run(
        ["git", "cat-file", "blob", f"{revision}:{path}"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def parse_json(raw: bytes, label: str) -> Any:
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AggregateError(f"{label}: invalid JSON: {error}") from error


def parse_jsonl(raw: bytes, label: str) -> list[tuple[int, bytes, dict[str, Any]]]:
    records = []
    for line_number, line in enumerate(raw.splitlines(keepends=True), 1):
        if not line.strip() or line.lstrip().startswith(b"#"):
            continue
        row = parse_json(line, f"{label}:{line_number}")
        if not isinstance(row, dict):
            raise AggregateError(f"{label}:{line_number}: expected object")
        records.append((line_number, line, row))
    return records


def relative_path(value: str, label: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise AggregateError(f"{label}: noncanonical or Windows-qualified path {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value or not path.parts or any(part in ("", ".", "..") for part in path.parts):
        raise AggregateError(f"{label}: unsafe relative path {value!r}")
    return path.as_posix()


def checked_output_root(root: Path, value: str) -> Path:
    """Resolve output through junctions/symlinks and confine it to this checkout."""
    relative = relative_path(value, "output change root")
    checkout = root.resolve(strict=True)
    candidate = (checkout / Path(*PurePosixPath(relative).parts)).resolve(strict=False)
    if not candidate.is_relative_to(checkout):
        raise AggregateError("output change root resolves outside the checkout")
    return candidate


def canonical_row_digest(row: dict[str, Any]) -> str:
    projection = {
        key: value for key, value in row.items()
        if key not in ("review_evidence_ref", "review_evidence_digest")
    }
    return digest(canonical_json(projection))


def require_utc(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise AggregateError(f"{label}: timestamp missing")
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        timestamp = datetime.fromisoformat(normalized)
    except ValueError as error:
        raise AggregateError(f"{label}: malformed timestamp {value!r}") from error
    if timestamp.tzinfo is None or timestamp.utcoffset() != timezone.utc.utcoffset(timestamp):
        raise AggregateError(f"{label}: timestamp must be UTC")
    return value


def validate_source_review(row: dict[str, Any], number: int, batch: str) -> None:
    common = {"format", "row_id", "spec", "req", "commit_review", "missing_conjuncts", "state_transition"}
    if number <= 3:
        required = common | {"citation", "source_and_behavior_review", "batch_disposition"}
        verdict = row.get("batch_disposition")
    elif number <= 13:
        required = common | {"citation", "review_evidence_ref", "review_evidence_digest", "verdict"}
        verdict = row.get("verdict")
    else:
        required = common | {
            "discovered_range", "reviewed_head", "reviewed_at_utc", "review_evidence_ref",
            "review_evidence_digest", "test_receipt_ref", "test_receipt_sha256",
            "commit_review", "behavioral_test_review", "missing_conjuncts",
            "verdict", "state_transition", "state_gate_review",
        }
        verdict = row.get("verdict")
    absent = sorted(required - set(row))
    if absent:
        raise AggregateError(f"{batch} {row.get('row_id')}: source fields missing: {absent}")
    if row.get("format") != "dg02-batch-review-row/v1":
        raise AggregateError(f"{batch}: unsupported source row format")
    for field in ("row_id", "spec", "req"):
        if not isinstance(row.get(field), str) or not row[field]:
            raise AggregateError(f"{batch}: empty {field}")
    if verdict != "UNPROVEN":
        raise AggregateError(f"{batch} {row['row_id']}: invalid source verdict {verdict!r}")
    if row.get("state_transition") != "NONE":
        raise AggregateError(f"{batch} {row['row_id']}: source contains a transition")
    missing = row.get("missing_conjuncts")
    if not isinstance(missing, list) or not missing or any(not isinstance(item, str) or not item.strip() for item in missing):
        raise AggregateError(f"{batch} {row['row_id']}: no explicit missing-conjunct cause")
    canonical_review = row.get("canonical_bundle_review", {})
    status = canonical_review.get("status") if isinstance(canonical_review, dict) else None
    missing_evidence = any(
        any(term in item.lower() for term in ("bundle", "evidence", "digest", "proof"))
        and any(term in item.lower() for term in ("no ", "not ", "absent", "missing", "without ", "unavailable"))
        for item in missing
    )
    if not missing_evidence and status not in {"NOT_DISCOVERED", "ABSENT", "NOT_PRESENT"}:
        raise AggregateError(f"{batch} {row['row_id']}: requirement-specific proof gap is not explicit")
    if not isinstance(row.get("commit_review"), dict) or not row["commit_review"]:
        raise AggregateError(f"{batch} {row['row_id']}: historical citation review is empty")
    if number >= 14:
        require_utc(row["reviewed_at_utc"], f"{batch} {row['row_id']} review")
        if not isinstance(row["behavioral_test_review"], dict) or not row["behavioral_test_review"]:
            raise AggregateError(f"{batch} {row['row_id']}: behavioral-test review is empty")
        if not (row.get("source_traces") or row.get("source_marker_locations") or row["commit_review"].get("marker_files_within_cited_range")):
            raise AggregateError(f"{batch} {row['row_id']}: source/enforcement trace is absent")
    elif number >= 4:
        if not any(key in row for key in ("source_and_behavior_review", "source_marker_locations", "source_path")):
            raise AggregateError(f"{batch} {row['row_id']}: source/enforcement review fields are absent")


def object_map(manifest: dict[str, Any], batch: str) -> dict[str, dict[str, Any]]:
    objects = manifest.get("objects")
    if not isinstance(objects, list) or not objects:
        raise AggregateError(f"{batch}: evidence manifest has no objects")
    result = {}
    for item in objects:
        if not isinstance(item, dict):
            raise AggregateError(f"{batch}: malformed evidence object")
        assertion = item.get("assertion_id")
        if not isinstance(assertion, str) or not assertion or assertion in result:
            raise AggregateError(f"{batch}: empty or duplicate evidence assertion ID")
        item["path"] = relative_path(item.get("path", ""), f"{batch} evidence path")
        if not isinstance(item.get("digest"), str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", item["digest"]):
            raise AggregateError(f"{batch}: empty or malformed evidence digest")
        result[assertion] = item
    return result


def validate_bundle_with_existing_cli(
    root: Path, revision: str, batch_root: str,
    manifest_raw: bytes, manifest: dict[str, Any], expected_digest: str,
) -> dict[str, str]:
    """Validate exact source-bundle Git blobs through evidence-validate.py."""
    script = root / "scripts" / "evidence-validate.py"
    if script.read_bytes() != git_blob(revision, "scripts/evidence-validate.py"):
        raise AggregateError("working evidence-validate.py differs from candidate Git blob")
    for module in ("hub/coherence/evidence.py", "hub/coherence/canon.py", "hub/coherence/verification.py"):
        if (root / module).read_bytes() != git_blob(revision, module):
            raise AggregateError(f"working {module} differs from candidate Git blob")
    with tempfile.TemporaryDirectory(prefix="dg02-bundle-") as temporary:
        bundle = Path(temporary) / "evidence"
        bundle.mkdir()
        (bundle / "evidence-manifest.json").write_bytes(manifest_raw)
        raw_hashes = {}
        for item in manifest["objects"]:
            rel = relative_path(item["path"], "evidence object path")
            payload = git_blob(revision, f"{batch_root}/evidence/{rel}")
            target = bundle.joinpath(*PurePosixPath(rel).parts)
            if not target.resolve().is_relative_to(bundle.resolve()):
                raise AggregateError(f"{batch_root}: evidence payload escapes temporary bundle")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
            raw_hashes[item["assertion_id"]] = digest(payload)
        result = subprocess.run(
            [sys.executable, str(script), str(bundle), "--expected", expected_digest],
            cwd=root, text=True, capture_output=True,
        )
        if result.returncode:
            raise AggregateError(f"{batch_root}: evidence-validate.py rejected Git blobs: {result.stdout} {result.stderr}")
        return raw_hashes


def check_row_leaf(
    row: dict[str, Any], object_ref: dict[str, Any], leaf: dict[str, Any],
    row_projection_digest: str, number: int, manifest: dict[str, Any], receipt_digest: str | None,
    batch: str,
) -> None:
    if number == 17:
        if leaf.get("row_id") != row["row_id"]:
            raise AggregateError(f"{batch} {row['row_id']}: finding row ID mismatch")
    elif leaf.get("assertion_id") != row["row_id"].lower():
        raise AggregateError(f"{batch} {row['row_id']}: finding assertion ID mismatch")
    if number <= 3:
        return  # Legacy evidence seals the batch run; there is no row-level projection binding.
    if row.get("review_evidence_ref") != "evidence/" + object_ref["path"]:
        raise AggregateError(f"{batch} {row['row_id']}: row finding reference mismatch")
    if row.get("review_evidence_digest") != object_ref["digest"]:
        raise AggregateError(f"{batch} {row['row_id']}: row finding digest mismatch")
    if number <= 13:
        observed = leaf.get("observed")
        if not isinstance(observed, str) or row_projection_digest not in observed:
            raise AggregateError(f"{batch} {row['row_id']}: finding lacks canonical row projection")
    else:
        binding = leaf.get("binding")
        previous = manifest.get("previous_batch")
        if not isinstance(binding, dict) or not isinstance(previous, dict):
            raise AggregateError(f"{batch} {row['row_id']}: modern binding or predecessor pin absent")
        expected = {
            "canonical_disposition_sha256": row_projection_digest,
            "test_receipt_sha256": receipt_digest,
            "previous_expected_manifest_seal": previous.get("evidence_manifest_digest"),
        }
        if number == 17:
            expected["source_record_sha256"] = row.get("source_record_sha256")
        if any(not value or binding.get(key) != value for key, value in expected.items()):
            raise AggregateError(f"{batch} {row['row_id']}: modern row/receipt/predecessor binding mismatch")
    if number >= 14 and leaf.get("verdict") != "UNPROVEN":
        raise AggregateError(f"{batch} {row['row_id']}: leaf verdict does not preserve UNPROVEN")


def row_receipt_pin(row: dict[str, Any], number: int, receipt_digest: str | None, batch: str) -> None:
    if number <= 3:
        return
    if receipt_digest is None:
        raise AggregateError(f"{batch} {row['row_id']}: receipt missing")
    branches = [row.get("source_and_behavior_review"), row.get("behavioral_test_review")]
    row_digests = []
    row_refs = []
    for branch in branches:
        if isinstance(branch, dict):
            if branch.get("test_receipt_sha256"):
                row_digests.append(branch["test_receipt_sha256"])
            if branch.get("test_receipt_ref"):
                row_refs.append(branch["test_receipt_ref"])
    for key in ("test_receipt_sha256", "test_receipt_ref"):
        if row.get(key):
            (row_digests if key.endswith("sha256") else row_refs).append(row[key])
    if number >= 14 and (not row_digests or not row_refs):
        raise AggregateError(f"{batch} {row['row_id']}: modern row does not name receipt and hash")
    if any(value != receipt_digest for value in row_digests):
        raise AggregateError(f"{batch} {row['row_id']}: row receipt digest differs from receipt bytes")
    expected_ref = f"batches/{batch}/test-receipt.json"
    if any(value not in (expected_ref, "test-receipt.json") for value in row_refs):
        raise AggregateError(f"{batch} {row['row_id']}: row points to an unexpected test receipt")


def validate_independent_receipt(
    receipt: dict[str, Any], receipt_raw: bytes, receipt_path: str,
    source_revision: str, tree_sha: str, roster: list[dict[str, Any]],
    sources: dict[str, SourceRow], batch_refs: list[dict[str, Any]],
    source_snapshot: dict[str, Any],
) -> dict[str, Any]:
    if receipt.get("format") != AUDIT_FORMAT:
        raise AggregateError(f"{receipt_path}: wrong receipt format")
    if receipt.get("reviewer") != AUDIT_REVIEWER:
        raise AggregateError(f"{receipt_path}: wrong independent reviewer")
    review_time = require_utc(receipt.get("reviewed_at_utc"), receipt_path)
    if receipt.get("subject_git_commit") != source_revision or receipt.get("subject_git_tree") != tree_sha:
        raise AggregateError(f"{receipt_path}: candidate commit/tree binding mismatch")
    if receipt.get("source_snapshot") != source_snapshot:
        raise AggregateError(f"{receipt_path}: baseline roster/ledger input bindings do not match")
    coverage = receipt.get("coverage")
    if not isinstance(coverage, dict):
        raise AggregateError(f"{receipt_path}: coverage summary missing")
    expected_coverage = {
        "rows": 182,
        "unique_original_row_ids": 182,
        "unique_spec_requirement_pairs": 182,
        "unique_specs": 42,
        "reviewed_batches": 17,
        "lifecycle_transitions": 0,
        "verdicts": {"UNPROVEN": 182},
    }
    if any(coverage.get(key) != value for key, value in expected_coverage.items()):
        raise AggregateError(f"{receipt_path}: coverage summary does not describe the 182-row unproven roster")
    verification = receipt.get("verification")
    bundles = verification.get("bundles") if isinstance(verification, dict) else None
    if not isinstance(bundles, dict) or any(bundles.get(key) != 17 for key in (
        "valid_original", "rejected_changed_finding",
        "rejected_changed_finding_and_recomputed_manifest_against_original_expected_seal",
    )):
        raise AggregateError(f"{receipt_path}: independent bundle and tamper replays are incomplete")
    replay = verification.get("raw_git_content_and_sources") if isinstance(verification, dict) else None
    expected_replay = {
        "verified_batch_manifests": 17,
        "verified_disposition_streams": 17,
        "verified_evidence_finding_objects": 196,
        "ordered_historical_row_range_references": 137,
        "separate_test_receipts": 14,
    }
    if not isinstance(replay, dict) or any(replay.get(key) != value for key, value in expected_replay.items()):
        raise AggregateError(f"{receipt_path}: independent raw-source replay summary is incomplete")
    state = verification.get("state")
    if not isinstance(state, dict) or state.get("state_gate_exit") != 0 or state.get("lifecycle_transitions") != 0:
        raise AggregateError(f"{receipt_path}: state-gate or no-transition result is missing")
    rows = receipt.get("rows")
    if not isinstance(rows, list) or len(rows) != 182:
        raise AggregateError(f"{receipt_path}: expected exactly 182 audited row records")
    for base_row, audit_row in zip(roster, rows, strict=True):
        source = sources[base_row["row_id"]]
        required = {
            "row_id": base_row["row_id"],
            "spec": base_row["spec"],
            "req": base_row["req"],
            "source_record_sha256": "sha256:" + base_row["source_record_sha256"],
            "disposition_row_sha256": "sha256:" + source.line_sha256,
            "canonical_disposition_sha256": canonical_row_digest(source.disposition),
            "verdict": "UNPROVEN",
            "audit_status": "VERIFIED",
            "row_leaf_digest": source.leaf_object["digest"],
            "batch": source.batch,
            "missing_conjuncts_count": len(source.disposition["missing_conjuncts"]),
        }
        if not isinstance(audit_row, dict) or any(audit_row.get(key) != value for key, value in required.items()):
            raise AggregateError(f"{receipt_path}: row audit binding mismatch for {base_row['row_id']}")
    audited_batches = receipt.get("batches")
    if not isinstance(audited_batches, list) or len(audited_batches) != 17:
        raise AggregateError(f"{receipt_path}: expected exactly 17 batch pins")
    keys = (
        "batch", "manifest_sha256", "disposition_sha256", "evidence_manifest_digest",
        "raw_evidence_manifest_sha256", "test_receipt_sha256", "row_count", "first_row", "last_row",
    )
    for expected, actual in zip(batch_refs, audited_batches, strict=True):
        if not isinstance(actual, dict) or any(actual.get(key) != expected.get(key) for key in keys):
            raise AggregateError(f"{receipt_path}: batch receipt binding mismatch for {expected['batch']}")
    return {
        "reviewer": AUDIT_REVIEWER,
        "reviewed_at_utc": review_time,
        "receipt_path": receipt_path,
        "receipt_sha256": digest(receipt_raw),
        "subject_git_commit": source_revision,
        "subject_git_tree": tree_sha,
    }


def source_conjuncts(source: SourceRow) -> dict[str, Any]:
    row = source.disposition
    missing = row["missing_conjuncts"]
    source_review = row.get("source_and_behavior_review", {})
    if not isinstance(source_review, dict):
        source_review = {"source_shape": source_review}
    markers = row.get("source_marker_locations")
    if markers is None:
        markers = source_review.get("reviewed_source_markers", [])
    markers = {
        "marker_locations": markers,
        "source_traces": row.get("source_traces", []),
        "source_path": row.get("source_path"),
        "source_line": row.get("source_line"),
        "full_source_review": source_review,
    }
    if source.number <= 3:
        behavioral = {
            "scope": "HISTORICAL_BATCH_AGGREGATE_ONLY",
            "receipt": "NO_SEPARATE_RECEIPT",
            "row_specific_test_promotion": "NONE",
            "source_review": source_review,
        }
    else:
        behavioral = row.get("behavioral_test_review", source_review)
    proof = row.get("canonical_bundle_review")
    if proof is None:
        proof = {"scope": "NOT_RECORDED_IN_SOURCE_SCHEMA", "missing_conjuncts": missing}
    return {
        "enforcement_and_source": markers,
        "historical_citation_reachability_and_changed_files": {
            "citation": row.get("citation", ""),
            "discovered_range": row.get("discovered_range"),
            "commit_review": row["commit_review"],
        },
        "behavioral_tests_and_limits": behavioral,
        "requirement_specific_validated_proof": proof,
        "missing_conjuncts": missing,
        "transition": row["state_transition"],
        "state_gate": row.get("state_gate_review", {"scope": "NOT_RECORDED_IN_SOURCE_SCHEMA"}),
    }


def normalize_row(base_row: dict[str, Any], source: SourceRow, audit: dict[str, Any]) -> dict[str, Any]:
    row = source.disposition
    reviewer = row.get("reviewer") or source.batch_manifest.get("reviewer")
    review_time = row.get("reviewed_at_utc") or source.batch_manifest.get("reviewed_at_utc")
    if source.number <= 3:
        source_scope = "LEGACY_001_003_BATCH_SUITE_ONLY_NO_ROW_RECEIPT"
    elif source.number <= 13:
        source_scope = "LEGACY_004_013_SEALED_CANONICAL_ROW_PROJECTION"
    else:
        source_scope = "MODERN_014_017_CANONICAL_ROW_RECEIPT_BINDING"
    leaf_reference = row.get("review_evidence_ref") or "IMPLICIT_LEGACY_ROW_OBJECT"
    return {
        "format": ROW_FORMAT,
        "row_id": base_row["row_id"],
        "spec": base_row["spec"],
        "req": base_row["req"],
        "baseline_source_record_sha256": base_row["source_record_sha256"],
        "baseline_source_line": base_row["source_line"],
        "historical_reviewer": reviewer or "UNRECORDED_IN_SOURCE_BATCH",
        "historical_reviewer_source": "row" if row.get("reviewer") else ("batch-manifest" if source.batch_manifest.get("reviewer") else "UNRECORDED_IN_SOURCE_BATCH"),
        "historical_reviewed_at_utc": review_time or "UNRECORDED_IN_SOURCE_BATCH",
        "historical_review_time_source": "row" if row.get("reviewed_at_utc") else ("batch-manifest" if source.batch_manifest.get("reviewed_at_utc") else "UNRECORDED_IN_SOURCE_BATCH"),
        "reviewed_head": row.get("reviewed_head", source.batch_manifest.get("reviewed_head", "UNRECORDED_IN_SOURCE_BATCH")),
        "aggregate_review": audit,
        "source": {
            "batch": source.batch,
            "source_schema_scope": source_scope,
            "disposition_path": source.disposition_path,
            "disposition_file_sha256": "sha256:" + source.disposition_file_sha256,
            "disposition_line": source.line_number,
            "disposition_row_sha256": "sha256:" + source.line_sha256,
            "batch_manifest_path": source.batch_manifest_path,
            "batch_manifest_file_sha256": "sha256:" + source.batch_manifest_sha256,
            "batch_readme_path": source.batch_readme_path,
            "batch_readme_file_sha256": "sha256:" + source.batch_readme_sha256,
            "evidence_manifest_path": source.evidence_manifest_path,
            "evidence_manifest_file_sha256": "sha256:" + source.evidence_manifest_sha256,
            "evidence_manifest_digest": source.batch_manifest["evidence_manifest_digest"],
            "finding_path": source.leaf_path,
            "finding_file_sha256": source.leaf_file_sha256,
            "finding_digest": source.leaf_object["digest"],
            "review_evidence_ref": leaf_reference,
            "review_evidence_digest": row.get("review_evidence_digest"),
            "citation": row.get("citation", ""),
            "discovered_range": row.get("discovered_range"),
            "reviewed_head_public_visibility": "VERIFIED_PUBLIC",
            "citation_range_public_visibility": "NOT_INDEPENDENTLY_VERIFIED_BY_AGGREGATE",
            "test_receipt_path": source.receipt_path,
            "test_receipt_sha256": source.receipt_sha256,
            "raw_discovery_refs": row.get("review_evidence_ref", row.get("review_evidence_refs", [])),
        },
        "proof_conjuncts": source_conjuncts(source),
        "finding": row.get("verdict", row.get("batch_disposition")),
        "source_canonical_row_sha256": canonical_row_digest(row),
    }


def build_aggregate(
    repo_root: Path,
    revision: str,
    receipt_revision: str,
    source_root: str,
    allow_incomplete: bool,
    audit_path: str | None,
    expected_audit_sha256: str | None,
) -> tuple[bytes, bytes, dict[str, Any]]:
    roster_path = f"{source_root}/unproven-baseline-roster.jsonl"
    input_path = f"{source_root}/input-manifest.json"
    roster_raw = git_blob(revision, roster_path)
    roster = [row for _, _, row in parse_jsonl(roster_raw, roster_path)]
    expected_ids = [f"DG02-U-{number:03d}" for number in range(1, 183)]
    if [row.get("row_id") for row in roster] != expected_ids or len(roster) != 182:
        raise AggregateError("original baseline roster is not exactly 182 ordered unique rows")
    roster_map = {row["row_id"]: row for row in roster}

    input_raw = git_blob(revision, input_path)
    input_manifest = parse_json(input_raw, input_path)
    baseline_commit = input_manifest.get("baseline_commit")
    original_source = git_blob(baseline_commit, "openspec/state-unproven.jsonl")
    if digest(original_source) != input_manifest.get("unproven_source_file_sha256"):
        raise AggregateError("original state-unproven bytes do not match baseline input manifest")
    original_ledger = git_blob(baseline_commit, "openspec/state-ledger.jsonl")
    discovery_path = f"{source_root}/task-1.2-disposition.jsonl"
    discovery_raw = git_blob(revision, discovery_path)
    source_snapshot = {
        "baseline_commit": baseline_commit,
        "baseline_58_file_input_digest": input_manifest["source_input_digest"],
        "initial_discovery_file_sha256": digest(discovery_raw),
        "input_manifest_file_sha256": digest(input_raw),
        "original_state_ledger_sha256": digest(original_ledger),
        "original_unproven_state_sha256": digest(original_source),
        "source_roster_file_sha256": digest(roster_raw),
    }

    sources: dict[str, SourceRow] = {}
    batch_pins: list[dict[str, Any]] = []
    previous_manifest: dict[str, Any] | None = None
    found_missing = False
    for number in range(1, 18):
        batch = f"batch-{number:03d}"
        batch_root = f"{source_root}/batches/{batch}"
        disposition_path = f"{batch_root}/{batch}-disposition.jsonl"
        try:
            disposition_raw = git_blob(revision, disposition_path)
        except subprocess.CalledProcessError:
            found_missing = True
            continue
        if found_missing:
            raise AggregateError(f"{batch}: found after a missing batch")
        manifest_path = f"{batch_root}/batch-manifest.json"
        manifest_raw = git_blob(revision, manifest_path)
        manifest = parse_json(manifest_raw, manifest_path)
        if not isinstance(manifest, dict) or manifest.get("batch") != batch:
            raise AggregateError(f"{batch}: invalid batch manifest")
        if manifest.get("evidence_integrity_only") is not True:
            raise AggregateError(f"{batch}: batch evidence is not scoped as review integrity only")
        if manifest.get("lifecycle_transitions") != 0:
            raise AggregateError(f"{batch}: batch manifest reports a lifecycle transition")
        if manifest.get("canonical_roster_ledger_state_unchanged") is not True:
            raise AggregateError(f"{batch}: source roster/ledger preservation marker is missing")
        roster_pin = manifest.get("source_roster_sha256")
        if number <= 14 and (not isinstance(roster_pin, str) or roster_pin.removeprefix("sha256:") != hashlib.sha256(roster_raw).hexdigest()):
            raise AggregateError(f"{batch}: source roster pin is empty or mismatched")
        if roster_pin and roster_pin.removeprefix("sha256:") != hashlib.sha256(roster_raw).hexdigest():
            raise AggregateError(f"{batch}: source roster pin is mismatched")
        readme_path = f"{batch_root}/README.md"
        readme_raw = git_blob(revision, readme_path)
        if digest(disposition_raw) != manifest.get("batch_disposition_sha256"):
            raise AggregateError(f"{batch}: empty or mismatched disposition pin")
        disposition_rows = parse_jsonl(disposition_raw, disposition_path)
        manifest_rows = manifest.get("rows")
        row_ids = [row.get("row_id") for _, _, row in disposition_rows]
        if not isinstance(manifest_rows, list) or not manifest_rows or row_ids != manifest_rows:
            raise AggregateError(f"{batch}: manifest rows missing or not exact ordered disposition")
        if len(row_ids) != len(set(row_ids)):
            raise AggregateError(f"{batch}: duplicate row IDs")

        evidence_path = f"{batch_root}/evidence/evidence-manifest.json"
        evidence_raw = git_blob(revision, evidence_path)
        evidence_manifest = parse_json(evidence_raw, evidence_path)
        evidence_file_pin = manifest.get("evidence_manifest_file_sha256")
        expected_evidence_digest = manifest.get("evidence_manifest_digest")
        if number >= 14 and (not isinstance(evidence_file_pin, str) or digest(evidence_raw) != evidence_file_pin):
            raise AggregateError(f"{batch}: empty/mismatched modern evidence-manifest file pin")
        if not isinstance(expected_evidence_digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", expected_evidence_digest):
            raise AggregateError(f"{batch}: empty/malformed evidence expected digest")
        raw_hashes = validate_bundle_with_existing_cli(
            repo_root, revision, batch_root, evidence_raw,
            evidence_manifest, expected_evidence_digest,
        )
        objects = object_map(evidence_manifest, batch)
        for assertion_id, item in objects.items():
            if assertion_id not in raw_hashes:
                raise AggregateError(f"{batch}: raw evidence object hash missing for {assertion_id}")
            item["raw_file_sha256"] = raw_hashes[assertion_id]

        receipt_path = None
        receipt_sha = None
        receipt = None
        if number <= 3:
            if manifest.get("test_receipt_sha256"):
                raise AggregateError(f"{batch}: legacy batch must not invent a separate receipt")
        else:
            receipt_sha = manifest.get("test_receipt_sha256")
            if not isinstance(receipt_sha, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", receipt_sha):
                raise AggregateError(f"{batch}: empty/malformed test receipt pin")
            receipt_path = f"{batch_root}/test-receipt.json"
            receipt_raw = git_blob(revision, receipt_path)
            if digest(receipt_raw) != receipt_sha:
                raise AggregateError(f"{batch}: raw receipt bytes differ from manifest pin")
            receipt = parse_json(receipt_raw, receipt_path)
            if not isinstance(receipt, dict) or not receipt:
                raise AggregateError(f"{batch}: receipt is empty or malformed")

        if number >= 14:
            previous = manifest.get("previous_batch")
            if not isinstance(previous, dict) or previous.get("batch") != f"batch-{number - 1:03d}":
                raise AggregateError(f"{batch}: predecessor link is missing")
            if previous_manifest is None or number - 1 < 13:
                raise AggregateError(f"{batch}: predecessor manifest was not loaded")
            if previous.get("evidence_manifest_digest") != previous_manifest["evidence_manifest_digest"]:
                raise AggregateError(f"{batch}: predecessor evidence digest mismatch")
            if previous.get("manifest_file_sha256") != previous_manifest["manifest_sha256"]:
                raise AggregateError(f"{batch}: predecessor manifest hash mismatch")

        for line_number, raw_line, row in disposition_rows:
            validate_source_review(row, number, batch)
            row_id = row["row_id"]
            if row_id not in roster_map:
                raise AggregateError(f"{batch}: unexpected row {row_id}")
            if row_id in sources:
                raise AggregateError(f"{row_id}: duplicate source row")
            baseline_row = roster_map[row_id]
            if (row["spec"], row["req"]) != (baseline_row["spec"], baseline_row["req"]):
                raise AggregateError(f"{batch} {row_id}: spec/req differs from original roster")
            if row.get("source_record_sha256") and row["source_record_sha256"] != baseline_row["source_record_sha256"]:
                raise AggregateError(f"{batch} {row_id}: original source record digest mismatch")
            leaf_object = objects.get(row_id.lower())
            if leaf_object is None:
                raise AggregateError(f"{batch} {row_id}: row finding object absent")
            leaf_path = f"{batch_root}/evidence/{leaf_object['path']}"
            leaf_raw = git_blob(revision, leaf_path)
            leaf = parse_json(leaf_raw, leaf_path)
            projection = canonical_row_digest(row)
            check_row_leaf(row, leaf_object, leaf, projection, number, manifest, receipt_sha, batch)
            row_receipt_pin(row, number, receipt_sha, batch)
            source = SourceRow(
                number, batch, batch_root, disposition_path, hashlib.sha256(disposition_raw).hexdigest(),
                line_number, hashlib.sha256(raw_line).hexdigest(), row, manifest_path,
                hashlib.sha256(manifest_raw).hexdigest(), manifest, readme_path,
                hashlib.sha256(readme_raw).hexdigest(), evidence_path,
                hashlib.sha256(evidence_raw).hexdigest(), evidence_manifest, leaf_object,
                leaf_path, raw_hashes[leaf_object["assertion_id"]], leaf,
                receipt_path, receipt_sha, receipt,
            )
            sources[row_id] = source

        batch_pin = {
            "batch": batch,
            "manifest_sha256": digest(manifest_raw),
            "disposition_sha256": digest(disposition_raw),
            "evidence_manifest_digest": expected_evidence_digest,
            "raw_evidence_manifest_sha256": digest(evidence_raw),
            "test_receipt_sha256": receipt_sha,
            "row_count": len(disposition_rows),
            "first_row": row_ids[0],
            "last_row": row_ids[-1],
            "source_roster_binding_scope": (
                "BATCH_MANIFEST_SOURCE_ROSTER_SHA256"
                if roster_pin else "ROW_SOURCE_DIGESTS_BOUND_BY_INDEPENDENT_182_ROW_RECEIPT"
            ),
        }
        batch_pins.append({
            **batch_pin,
            "manifest_path": manifest_path,
            "readme_path": readme_path,
            "readme_sha256": digest(readme_raw),
            "evidence_manifest_path": evidence_path,
            "evidence_manifest_file_sha256": digest(evidence_raw),
            "disposition_path": disposition_path,
            "all_evidence_objects": [
                {
                    "assertion_id": item["assertion_id"],
                    "path": f"{batch_root}/evidence/{item['path']}",
                    "digest": item["digest"],
                    "raw_file_sha256": item["raw_file_sha256"],
                }
                for item in object_map(evidence_manifest, batch).values()
            ],
            "test_receipt_path": receipt_path,
            "reviewed_head_public_visibility": "VERIFIED_PUBLIC",
        })
        previous_manifest = {
            "manifest_sha256": digest(manifest_raw),
            "evidence_manifest_digest": expected_evidence_digest,
        }

    count = len(sources)
    if count < 182 and not allow_incomplete:
        raise AggregateError(f"only {count} of 182 source rows found")
    expected_prefix = [f"DG02-U-{number:03d}" for number in range(1, count + 1)]
    if list(sources) != expected_prefix:
        raise AggregateError("rows are not a contiguous, ordered roster prefix")
    if count == 182 and len(batch_pins) != 17:
        raise AggregateError("complete roster requires all 17 constituent batches")

    tree_sha = subprocess.run(
        ["git", "rev-parse", f"{revision}^{{tree}}"], check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout.decode("ascii").strip()
    audit = None
    if count == 182:
        if not audit_path:
            raise AggregateError("complete aggregate requires the independent roster receipt")
        if not isinstance(expected_audit_sha256, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", expected_audit_sha256):
            raise AggregateError("complete aggregate requires an external expected audit-receipt SHA-256")
        receipt_path = relative_path(audit_path, "independent receipt path")
        receipt_raw = git_blob(receipt_revision, receipt_path)
        if digest(receipt_raw) != expected_audit_sha256:
            raise AggregateError("independent receipt raw bytes do not match external expected SHA-256")
        receipt = parse_json(receipt_raw, receipt_path)
        audit = validate_independent_receipt(
            receipt, receipt_raw, receipt_path, revision, tree_sha,
            roster, sources, batch_pins, source_snapshot,
        )

    output_rows = []
    for row in roster[:count]:
        output_rows.append(json.dumps(
            normalize_row(row, sources[row["row_id"]], audit),
            ensure_ascii=True, sort_keys=True, separators=(",", ":"),
        ))
    aggregate_raw = ("\n".join(output_rows) + "\n").encode("utf-8")
    inputs = {
        "format": "dg02-aggregate-inputs/v1",
        "source_revision": revision,
        "source_tree_sha256": tree_sha,
        "receipt_revision": receipt_revision,
        "source_root": source_root,
        "baseline_commit": baseline_commit,
        "source_input_digest": input_manifest.get("source_input_digest"),
        "source_snapshot": source_snapshot,
        "original_source_path": "openspec/state-unproven.jsonl",
        "original_source_sha256": digest(original_source),
        "source_input_manifest_sha256": digest(input_raw),
        "roster_path": roster_path,
        "roster_sha256": digest(roster_raw),
        "row_count": count,
        "aggregate_sha256": digest(aggregate_raw),
        "independent_review": audit,
        "independent_audit_expected_sha256": expected_audit_sha256,
        "batches": batch_pins,
    }
    return aggregate_raw, canonical_json(inputs) + b"\n", inputs


def seal_aggregate(root: Path, output_root: str, aggregate_raw: bytes, inputs_raw: bytes, inputs: dict[str, Any]) -> str:
    revision = inputs["source_revision"]
    for module in ("hub/coherence/evidence.py", "hub/coherence/canon.py", "hub/coherence/result.py"):
        if (root / module).read_bytes() != git_blob(revision, module):
            raise AggregateError(f"working {module} differs from source revision")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from hub.coherence import evidence

    finding = {
        "assertion_id": "dg02.aggregate",
        "finding_key": "dg02.aggregate|complete-roster|unproven",
        "subject_locations": [
            f"{inputs['source_root']}/aggregate/disposition.jsonl",
            f"{inputs['source_root']}/aggregate/input-manifest.json",
        ],
        "expected": {
            "aggregate_sha256": digest(aggregate_raw),
            "input_manifest_sha256": digest(inputs_raw),
            "roster_sha256": inputs["roster_sha256"],
            "original_source_sha256": inputs["original_source_sha256"],
            "source_input_digest": inputs["source_input_digest"],
            "ordered_batches": inputs["batches"],
        },
        "observed": {
            "row_count": inputs["row_count"],
            "aggregate_sha256": digest(aggregate_raw),
            "input_manifest_sha256": digest(inputs_raw),
            "independent_review": inputs["independent_review"],
            "all_verdicts": "UNPROVEN",
            "all_transitions": "NONE",
        },
    }
    final_bundle = root / output_root / "aggregate" / "evidence"
    final_bundle.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".dg02-seal-", dir=final_bundle.parent) as temporary:
        staged_bundle = Path(temporary) / "evidence"
        manifest_digest = evidence.seal([finding], str(staged_bundle))
        backup_bundle = final_bundle.parent / (Path(temporary).name + "-previous")
        had_previous = final_bundle.exists()
        if had_previous:
            final_bundle.replace(backup_bundle)
        try:
            staged_bundle.replace(final_bundle)
        except OSError:
            if had_previous and backup_bundle.exists() and not final_bundle.exists():
                backup_bundle.replace(final_bundle)
            raise
        if backup_bundle.exists():
            shutil.rmtree(backup_bundle)
    return manifest_digest


def write_pin(root: Path, change_root: str, aggregate_raw: bytes, inputs_raw: bytes, inputs: dict[str, Any], evidence_digest: str) -> None:
    output = root / change_root / "aggregate"
    output.mkdir(parents=True, exist_ok=True)
    pin = {
        "format": "dg02-aggregate-seal-pin/v1",
        "source_revision": inputs["source_revision"],
        "receipt_revision": inputs["receipt_revision"],
        "aggregate_sha256": digest(aggregate_raw),
        "input_manifest_sha256": digest(inputs_raw),
        "original_source_sha256": inputs["original_source_sha256"],
        "evidence_manifest_digest": evidence_digest,
        "evidence_manifest_path": f"{inputs['source_root']}/aggregate/evidence/evidence-manifest.json",
        "row_count": inputs["row_count"],
        "independent_review": inputs["independent_review"],
    }
    (output / "seal-pin.json").write_bytes(canonical_json(pin) + b"\n")
    review = inputs["independent_review"]
    summary = (
        "# DG-02 aggregate seal\n\n"
        "The JSONL is reconstructed from exact Git blobs. Independent validation requires the expected aggregate and evidence digests.\n\n"
        f"- Source commit: `{inputs['source_revision']}`\n"
        f"- Source tree: `{inputs['source_tree_sha256']}`\n"
        f"- Aggregate SHA-256: `{pin['aggregate_sha256']}`\n"
        f"- Input manifest SHA-256: `{pin['input_manifest_sha256']}`\n"
        f"- Original source SHA-256: `{pin['original_source_sha256']}`\n"
        f"- Aggregate reviewer: `{review['reviewer']}`\n"
        f"- Reviewed at UTC: `{review['reviewed_at_utc']}`\n"
        f"- Independent receipt source ref: `{review['receipt_path']}` at `{inputs['receipt_revision']}` ({review['receipt_sha256']})\n"
        "- Delivered receipt copy: `aggregate/independent-audit.json` (must match the pinned source bytes)\n"
        "- Current evidence bundle: `aggregate/evidence/evidence-manifest.json`\n"
        f"- Evidence manifest digest: `{evidence_digest}`\n"
        f"- Rows: `{inputs['row_count']}`\n"
        "\n## Rebuild and validate\n\n"
        "The source root is read from the immutable source commit. The output root is the package path in the current checkout; after archive relocation, change only that output-root argument.\n\n"
        "```powershell\n"
        "python tools/dg02-aggregate-generate.py `\n"
        f"  --revision {inputs['source_revision']} `\n"
        f"  --receipt-revision {inputs['receipt_revision']} `\n"
        f"  --source-root {inputs['source_root']} `\n"
        f"  --change-root {DEFAULT_CHANGE_ROOT} `\n"
        f"  --audit-receipt {review['receipt_path']} `\n"
        f"  --expected-audit-receipt-sha256 {review['receipt_sha256']} `\n"
        "  --write --seal\n\n"
        "python tools/dg02-aggregate-validate.py `\n"
        f"  --revision {inputs['source_revision']} `\n"
        f"  --receipt-revision {inputs['receipt_revision']} `\n"
        f"  --source-root {inputs['source_root']} `\n"
        f"  --change-root {DEFAULT_CHANGE_ROOT} `\n"
        f"  --audit-receipt {review['receipt_path']} `\n"
        f"  --expected-audit-receipt-sha256 {review['receipt_sha256']} `\n"
        f"  --expected-aggregate-sha256 {pin['aggregate_sha256']} `\n"
        f"  --expected-evidence-digest {evidence_digest}\n"
        "```\n"
    )
    (output / "README.md").write_bytes(summary.encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="immutable source batch commit")
    parser.add_argument("--receipt-revision", help="later Git commit containing the external audit receipt")
    parser.add_argument("--source-root", default=DEFAULT_CHANGE_ROOT, help="historical source path in --revision")
    parser.add_argument("--change-root", default=DEFAULT_CHANGE_ROOT, help="current output path; may be archived")
    parser.add_argument("--audit-receipt", help="repository-relative independent receipt path")
    parser.add_argument("--expected-audit-receipt-sha256", help="external independent raw receipt pin")
    parser.add_argument("--allow-incomplete", action="store_true", help="preview only; prohibits writing/sealing")
    parser.add_argument("--write", action="store_true", help="write output bytes with LF terminators")
    parser.add_argument("--seal", action="store_true", help="seal a complete 182-row aggregate")
    parser.add_argument("--aggregate-output", help="override JSONL path for isolated validation")
    parser.add_argument("--inputs-output", help="override input manifest path for isolated validation")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    receipt_revision = args.receipt_revision or args.revision
    try:
        source_root = relative_path(args.source_root, "source root")
        change_root = checked_output_root(root, args.change_root)
        aggregate_raw, inputs_raw, inputs = build_aggregate(
            root, args.revision, receipt_revision, source_root,
            args.allow_incomplete, args.audit_receipt,
            args.expected_audit_receipt_sha256,
        )
        if args.allow_incomplete and (args.write or args.seal):
            raise AggregateError("incomplete preview cannot write or seal")
        print(json.dumps({
            "source_revision": args.revision,
            "row_count": inputs["row_count"],
            "complete": inputs["row_count"] == 182,
            "aggregate_sha256": digest(aggregate_raw),
            "input_manifest_sha256": digest(inputs_raw),
            "validated_batch_count": len(inputs["batches"]),
        }, indent=2))
        if args.write:
            output_dir = root / change_root / "aggregate"
            aggregate_path = Path(args.aggregate_output) if args.aggregate_output else output_dir / "disposition.jsonl"
            inputs_path = Path(args.inputs_output) if args.inputs_output else output_dir / "input-manifest.json"
            aggregate_path.parent.mkdir(parents=True, exist_ok=True)
            inputs_path.parent.mkdir(parents=True, exist_ok=True)
            aggregate_path.write_bytes(aggregate_raw)
            inputs_path.write_bytes(inputs_raw)
            if inputs["row_count"] == 182 and args.audit_receipt and not args.aggregate_output:
                receipt_raw = git_blob(receipt_revision, args.audit_receipt)
                receipt_copy = output_dir / "independent-audit.json"
                receipt_copy.write_bytes(receipt_raw)
        if args.seal:
            if not args.write or inputs["row_count"] != 182:
                raise AggregateError("sealing requires --write and exactly 182 rows")
            evidence_digest = seal_aggregate(root, change_root, aggregate_raw, inputs_raw, inputs)
            write_pin(root, change_root, aggregate_raw, inputs_raw, inputs, evidence_digest)
        return 0
    except (AggregateError, OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"dg02-aggregate-generate: INVALID — {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

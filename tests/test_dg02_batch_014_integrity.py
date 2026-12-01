"""End-to-end binding checks for the DG02 batch-014 review bundle."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from hub.coherence import canon, evidence

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "openspec/changes/archive/2026-12-01-dg-02-evidence-ledger-reconciliation/batches/batch-014"
EXPECTED_BATCH_MANIFEST = "sha256:a1540d96305312adbd4e92a3a960b40b6c73bbd4614eb169a8a5a50581a66394"
EXPECTED_EVIDENCE_SEAL = "sha256:ab73b2c36af2eb2ce8055502ff202f22d7717ea85b67436b358e950dca6939f9"
PREVIOUS_SEAL = "sha256:3fe84def525a3b1f0cd88f7f787b5a82eefdfc51b23335b83222a357b57a3efb"
RECEIPT = "sha256:c2b300197f1f589dcb67a88a2f9866d8efe22661e783e390d44fcd1d2d85e736"
ROW_IDS = ("DG02-U-157", "DG02-U-158", "DG02-U-159", "DG02-U-160")


def raw_sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def test_batch_014_binds_rows_receipt_and_predecessor_seal():
    batch_manifest_path = BATCH / "batch-manifest.json"
    batch_manifest = json.loads(batch_manifest_path.read_text(encoding="utf-8"))
    assert raw_sha(batch_manifest_path) == EXPECTED_BATCH_MANIFEST
    receipt_path = BATCH / "test-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    disposition_path = BATCH / "batch-014-disposition.jsonl"
    rows = [json.loads(line) for line in disposition_path.read_text(encoding="utf-8").splitlines()]
    assert tuple(row["row_id"] for row in rows) == ROW_IDS
    assert raw_sha(receipt_path) == RECEIPT
    assert batch_manifest["test_receipt_sha256"] == RECEIPT
    assert batch_manifest["batch_disposition_sha256"] == raw_sha(disposition_path)
    assert batch_manifest["previous_batch"]["evidence_manifest_digest"] == PREVIOUS_SEAL
    assert batch_manifest["previous_batch"]["manifest_file_sha256"] == "sha256:978c8b1d08bf6cf9c83d46860c04579842671b20bb5f91c9b622b2167a3de3d1"
    prior = ROOT / "openspec/changes/archive/2026-12-01-dg-02-evidence-ledger-reconciliation/task-1.2-disposition.jsonl"
    normalized_prior = prior.read_bytes().replace(b"\r\n", b"\n")
    prior_digest = "sha256:" + hashlib.sha256(normalized_prior).hexdigest()
    assert len(prior_digest.removeprefix("sha256:")) == 64
    assert batch_manifest["prior_discovery_disposition_sha256"] == prior_digest
    assert set(receipt["test_ids"]) == set(ROW_IDS)
    assert receipt["named_selector_replay"] == {
        "exit_code": 0,
        "scope": "four row test-id sets",
        "summary": "18 passed in 0.47s",
    }

    for row in rows:
        projection = {key: value for key, value in row.items()
                      if key not in ("review_evidence_ref", "review_evidence_digest")}
        canonical_sha = "sha256:" + hashlib.sha256(
            json.dumps(projection, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":")).encode("ascii")
        ).hexdigest()
        leaf_path = BATCH / row["review_evidence_ref"]
        leaf = json.loads(leaf_path.read_text(encoding="utf-8"))
        assert canon.digest_bytes("evidence-manifest/v1", leaf_path.read_bytes()) == row["review_evidence_digest"]
        assert leaf["binding"]["canonical_disposition_sha256"] == canonical_sha
        assert leaf["binding"]["test_receipt_sha256"] == RECEIPT
        assert leaf["binding"]["previous_expected_manifest_seal"] == PREVIOUS_SEAL
        assert receipt["test_ids"][row["row_id"]]

    expected_test_counts = {
        "DG02-U-157": 3,
        "DG02-U-158": 5,
        "DG02-U-159": 5,
        "DG02-U-160": 5,
    }
    node_id = re.compile(
        r"^test_[a-z0-9_]+\.py::[A-Za-z_][A-Za-z0-9_]*::"
        r"test_[a-z0-9_]+$"
    )
    assert set(receipt["test_ids"]) == set(expected_test_counts)
    for row_id, expected_count in expected_test_counts.items():
        selectors = receipt["test_ids"][row_id]
        assert len(selectors) == expected_count
        for selector in selectors:
            path, class_name, method_name = selector.split("::")
            relative = Path(path)
            assert not relative.is_absolute()
            assert ".." not in relative.parts
            assert node_id.fullmatch(
                f"{relative.name}::{class_name}::{method_name}"
            )
            assert class_name
            assert method_name.startswith("test_")

    shared = BATCH / "evidence/evidence/findings/dg02-batch-014-tests.json"
    shared_leaf = json.loads(shared.read_text(encoding="utf-8"))
    assert shared_leaf["binding"] == {
        "previous_expected_manifest_seal": PREVIOUS_SEAL,
        "test_receipt_sha256": RECEIPT,
    }


def test_batch_014_expected_evidence_seal_and_object_digests():
    evidence_dir = BATCH / "evidence"
    manifest_path = evidence_dir / "evidence-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert raw_sha(manifest_path) == json.loads((BATCH / "batch-manifest.json").read_text(encoding="utf-8"))["evidence_manifest_file_sha256"]
    assert canon.digest_obj("evidence-manifest/v1", manifest) == EXPECTED_EVIDENCE_SEAL
    assert evidence.verify(str(evidence_dir), EXPECTED_EVIDENCE_SEAL)
    assert len(manifest["objects"]) == 5

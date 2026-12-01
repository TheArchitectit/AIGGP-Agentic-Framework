"""End-to-end binding checks for the DG02 batch-014 review bundle."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from hub.coherence import canon, evidence

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "openspec/changes/dg-02-evidence-ledger-reconciliation/batches/batch-014"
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
    prior = ROOT / "openspec/changes/dg-02-evidence-ledger-reconciliation/task-1.2-disposition.jsonl"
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

    expected_test_ids = {
        "DG02-U-157": [
            "fleet-manager/tests/test_reconcile_v1.py::TestTheDiffIsDeterministic::test_a_reconciliation_is_reproducible_byte_for_byte",
            "fleet-manager/tests/test_reconcile_v1.py::TestTheDiffIsDeterministic::test_the_id_is_a_digest_of_the_revision_the_reports_and_the_limits",
            "fleet-manager/tests/test_reconcile_v1.py::TestTheDiffIsDeterministic::test_the_id_is_stable_across_hash_seeds",
        ],
        "DG02-U-158": [
            "fleet-manager/tests/test_reconcile_v1.py::TestConvergenceIsBounded::test_a_zero_cap_submits_nothing_and_still_keeps_the_diff",
            "fleet-manager/tests/test_reconcile_v1.py::TestConvergenceIsBounded::test_the_drain_cap_defers_the_rest",
            "fleet-manager/tests/test_reconcile_v1.py::TestConvergenceIsBounded::test_the_replacement_cap_defers_the_rest",
            "fleet-manager/tests/test_reconcile_v1.py::TestConvergenceIsBounded::test_a_pool_disruption_budget_caps_destructive_changes",
            "fleet-manager/tests/test_reconcile_v1.py::TestConvergenceIsBounded::test_every_candidate_is_submitted_or_deferred_never_both",
        ],
        "DG02-U-159": [
            "fleet-manager/tests/test_reconcile_v1.py::TestRunningWorkIsNeverDisturbed::test_an_unmanaged_runner_is_reported_and_left_alone",
            "fleet-manager/tests/test_reconcile_v1.py::TestRunningWorkIsNeverDisturbed::test_a_silent_host_gets_no_assignment",
            "fleet-manager/tests/test_reconcile_v1.py::TestRunningWorkIsNeverDisturbed::test_a_drain_with_an_observed_runner_is_not_completed",
            "fleet-manager/tests/test_reconcile_v1.py::TestRunningWorkIsNeverDisturbed::test_a_drain_with_nothing_left_is_completed",
            "fleet-manager/tests/test_reconcile_v1.py::TestRunningWorkIsNeverDisturbed::test_an_unknown_host_is_reported_and_not_adopted",
        ],
        "DG02-U-160": [
            "fleet-manager/tests/test_reconcile_v1.py::TestTheDiffIsDeterministic::test_every_fixture_matches_its_hand_written_expectation",
            "fleet-manager/tests/test_reconcile_v1.py::TestTheDiffIsDeterministic::test_a_reconciliation_cannot_be_edited",
            "fleet-manager/tests/test_reconcile_v1.py::TestObservationDocuments::test_a_report_round_trips",
            "fleet-manager/tests/test_reconcile_v1.py::TestObservationDocuments::test_a_missing_field_is_named",
            "fleet-manager/tests/test_reconcile_v1.py::TestObservationDocuments::test_an_unknown_field_is_refused",
        ],
    }
    assert receipt["test_ids"] == expected_test_ids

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

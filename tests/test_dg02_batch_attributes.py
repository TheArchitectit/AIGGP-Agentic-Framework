"""Cross-platform line-ending rules preserve hashed DG-02 evidence bytes."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BATCH_ROOT = "openspec/changes/archive/2026-12-01-dg-02-evidence-ledger-reconciliation/batches"


def git(*args: str, input_text: str | None = None) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
        input=input_text,
    ).stdout.strip()


def test_all_batch_disposition_hashes_and_source_checkout_attributes():
    batches = sorted((ROOT / BATCH_ROOT).glob("batch-*"), key=lambda path: path.name)
    assert batches, "DG-02 batch inventory must not be empty"

    hashed_paths = []
    for batch in batches:
        manifest_path = batch / "batch-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        disposition = batch / f"{batch.name}-disposition.jsonl"
        expected = manifest["batch_disposition_sha256"].removeprefix("sha256:")
        actual = hashlib.sha256(disposition.read_bytes()).hexdigest()
        assert actual == expected, f"raw DG-02 disposition bytes changed: {disposition}"
        hashed_paths.extend((manifest_path, disposition))

    # The shipped source tree is checksum-verified as raw bytes too. Sample
    # every declared source suffix so a checkout rule cannot silently omit one.
    source_paths = [
        ROOT / "scripts/gen-checksums.py",
        ROOT / "scripts/silent-success-scan.sh",
        ROOT / "scripts/run-tests.mjs",
        ROOT / "hub/server.py",
    ]
    all_paths = hashed_paths + source_paths
    check = git("check-attr", "-z", "--stdin", "text", "eol",
                input_text="\0".join(path.relative_to(ROOT).as_posix()
                                      for path in all_paths) + "\0")
    fields = check.split("\0")
    attributes = {(fields[index], fields[index + 1]): fields[index + 2]
                  for index in range(0, len(fields) - 2, 3)}
    for path in hashed_paths:
        relative = path.relative_to(ROOT).as_posix()
        assert attributes.get((relative, "text")) == "auto", relative
        assert attributes.get((relative, "eol")) == "lf", relative
    for path in source_paths:
        relative = path.relative_to(ROOT).as_posix()
        assert attributes.get((relative, "eol")) == "lf", relative

#!/usr/bin/env python3
"""seal_binding_bundle.py — re-seal a requirement's evidence bundle for a
state transition (the sealed half of the closure-cell ceremony).

A terminal (EXERCISED) ledger row carries a sealed evidence bundle
(`openspec/evidence/<bundle>`): closure.json (the audit role's observation of
what was verified), tests.json (the recorded outcomes — every named test and
its outcome), run.json (the run citation — the command + the base the run
happened at, G7: the records cite the run, never a bare assertion), and the
sealed evidence-manifest.json. The row's
`evidence_digest` must equal the manifest's canonical digest
(canon.digest_obj("evidence-manifest/v1", manifest)) and
evidence-validate.py must accept the bundle — this tool writes the files
so the row, the digest, and the validator agree by construction.

The bundle directory is re-sealed in place (the R2 pattern: the re-seal is a
new manifest over new objects — the ledger is append-only, the bundle records
the CURRENT binding claim). Every object is written as canonical bytes, so
the object digests (digest_bytes over the raw file) and the manifest digest
(digest_obj over the manifest) are reproducible.

Usage:
  python3 scripts/seal_binding_bundle.py --root . \
      --bundle openspec/evidence/<bundle-name> \
      --req <requirement-id> \
      --finding-key <the audit round that re-sealed> \
      --expected "<what the bundle attests>" \
      --observed "<what the audit role verified>" \
      --test <test-path> [--status passed] [--test ...] \
      --run-command "<the command that ran the tests>" \
      --run-base <the base the run happened at> \
      [--run-at <iso>] [--tool <version line>]

Prints the manifest digest — the ledger row's `evidence_digest`.
Exit: 0 sealed, 2 usage error.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hub.coherence import canon  # noqa: E402

ASSERTION_SUFFIX = "rebinding-closure"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--bundle", required=True,
                    help="bundle dir relative to root (openspec/evidence/<name>)")
    ap.add_argument("--req", required=True, help="the requirement id")
    ap.add_argument("--finding-key", required=True,
                    help="the audit round / finding key that re-sealed the bundle")
    ap.add_argument("--expected", required=True,
                    help="what the bundle attests (the claim under audit)")
    ap.add_argument("--observed", required=True,
                    help="what the audit role verified (the bindings, not the "
                         "behavior claim — procedure Sec.5)")
    ap.add_argument("--test", action="append", required=True,
                    help="a named test of the transition (repeatable)")
    ap.add_argument("--status", default="passed",
                    help="the recorded outcome for every named test")
    ap.add_argument("--run-command", required=True,
                    help="the command that ran the named tests (the run "
                         "citation, G7 — the records cite the run, never a "
                         "bare assertion)")
    ap.add_argument("--run-base", required=True,
                    help="the base the run happened at (the recorded base — "
                         "the run citation's head)")
    ap.add_argument("--run-at", default=None,
                    help="the run's timestamp (default: the seal's UTC now)")
    ap.add_argument("--tool", default=None,
                    help="the test tool's version line (optional)")
    args = ap.parse_args()

    bundle = args.root / args.bundle
    if not bundle.is_dir():
        print(f"seal-binding-bundle: bundle directory not found: {bundle}",
              file=sys.stderr)
        return 2
    assertion_id = f"{args.req}-{ASSERTION_SUFFIX}"
    if re.fullmatch(r"[a-z0-9][a-z0-9._-]*", assertion_id) is None:
        print(f"seal-binding-bundle: assertion id {assertion_id!r} violates the "
              f"grammar ^[a-z0-9][a-z0-9._-]*$", file=sys.stderr)
        return 2

    tests_doc = {"tests": {t: args.status for t in args.test}}
    closure_doc = {
        "assertion_id": assertion_id,
        "expected": args.expected,
        "finding_key": args.finding_key,
        "observed": args.observed,
        "verdict": "ACCEPTED",
    }
    # The run citation (G7): the records cite the run — command + base, the
    # doc-truth precedent. Sealed as a manifest object (the new-seal shape;
    # the pre-citation bundles carry the recorded sidecar instead — sealing
    # it there would move the row's digest under the original row).
    run_doc = {
        "command": args.run_command,
        "head": args.run_base,
        "ran_at": args.run_at or datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "result": args.status,
    }
    if args.tool:
        run_doc["tool"] = args.tool
    objects = []
    for name, doc in (("tests.json", tests_doc), ("closure.json", closure_doc),
                      ("run.json", run_doc)):
        raw = canon.canon(doc)
        (bundle / name).write_bytes(raw)
        objects.append({
            "path": name,
            "digest": canon.digest_bytes("evidence-manifest/v1", raw),
            "media_type": "application/json",
            "assertion_id": assertion_id,
            "retention_class": "standard",
            "redacted": False,
        })
    manifest = {
        "api_version": "devgate.spec-coherence.evidence/v1",
        "objects": objects,
    }
    manifest_digest = canon.digest_obj("evidence-manifest/v1", manifest)
    (bundle / "evidence-manifest.json").write_bytes(canon.canon(manifest))
    print(f"seal-binding-bundle: {args.bundle} re-sealed — "
          f"{len(args.test)} test record(s), digest {manifest_digest}")
    print(manifest_digest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
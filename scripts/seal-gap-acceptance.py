#!/usr/bin/env python3
# // spec: rule-proof-06, rule-proof-07
"""seal-gap-acceptance.py — the audit role's acceptance claim for a gap manifest.

The 2026-12-10 agent-run closure (rule-proof-06): on a platform with no human
reviewer, the truth of a gap-manifest citation is verified by the AUDIT role's
sealed claim — a claim the writer cannot self-certify (hub.coherence.verification
rejects a VERIFIED claim without an independent verification record). This tool
is the audit role's instrument: it re-resolves the manifest's entries, checks
each citation (the artifact exists, its sha256 matches, the artifact names the
requirement id), and seals the verification as a claim bound to the entries
digest (the staleness anchor — any later entry change voids the acceptance).

Run it as the auditor, after reviewing the manifest — not as the writer.

The observation says what the audit ACTUALLY verified — the bindings
(re-resolved entries: artifact exists, digest matches, artifact names
the id, no citation is circular) — never a gate run the seal did not
perform (procedure Sec. 5: the observation must say exactly that). The
old default also asserted "the proof gate --check was run green against
this manifest" — true only via regenerate_openspec.py's ordering
(seal -> build -> check), asserted without running (the review's G2).
The staleness anchor keys on the ENTRIES digest: a manifest change
voids the claim; an artifact edited without an entry change does NOT
void it — the gate's re-resolution (--gaps) is what catches artifact
drift between seals.

And the role boundary is a label: `--verifier` is process-enforced (the
writer is never the only validator), not mechanic-enforced — the
mechanical floor is that the verifier is not the actor (a writer
passing `--verifier audit-agent` still satisfies it mechanically; the
procedure Sec. 5 names the residual).

Usage:
  python3 scripts/seal-gap-acceptance.py --root <repo> \\
      [--verifier <role>] [--observation <what was verified>] \\
      [--invoked-by <who ran this seal>]

The claim's requirement is the BINDING contract (rule-proof-07): each entry's
cited artifact exists, its sha256 matches the entry, the artifact names the
requirement id, and no citation is circular. It is never "the manifest is
realized" (a behavior claim this instrument cannot check) and never "the
proof gate ran green" (a run this seal does not perform). The seal records
its invoker (`sealed_by`) because on this platform the regeneration seals
the claim inside the writer's own run: the record must say so, and the
independent audit is the re-run, not the label.

Writes .guardrails/gap-acceptance.claim.json and sets the manifest's
`acceptance` field (path + the canonical claim digest).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
DEVGATE_ROOT = SCRIPTS.parent
if str(DEVGATE_ROOT) not in sys.path:
    sys.path.insert(0, str(DEVGATE_ROOT))

from hub.coherence import canon, verification  # noqa: E402

MANIFEST = ".guardrails/gap-features.json"
CLAIM_PATH = ".guardrails/gap-acceptance.claim.json"
CIRCULAR_NAMES = ("openspec-proof-ledger.json", "gap-features.json")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_entries(root: Path, features: list) -> tuple[list, list]:
    """(resolved, problems) — every citation checked the way the gate
    checks it: bytes bound, not circular, and the artifact names the id."""
    resolved, problems = [], []
    for feat in features:
        fid = feat.get("id", "?")
        impl = feat.get("implementation") or {}
        if feat.get("absence"):
            problems.append(f"{fid}: a recorded absence is a gap record, not a proof")
            continue
        path = impl.get("path")
        if not path:
            problems.append(f"{fid}: no implementation entry")
            continue
        fpath = root / path
        if not fpath.is_file():
            problems.append(f"{fid}: implementation path missing ({path})")
            continue
        if not impl.get("sha256"):
            problems.append(f"{fid}: the entry binds no sha256")
            continue
        if sha256_file(fpath) != impl["sha256"]:
            problems.append(f"{fid}: sha256 drift ({path})")
            continue
        p = path.replace("\\", "/")
        if p.startswith("openspec/specs/") or p.rsplit("/", 1)[-1] in CIRCULAR_NAMES:
            problems.append(f"{fid}: circular proof ({path})")
            continue
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        if fid not in text:
            problems.append(f"{fid}: the artifact does not name the requirement id ({path})")
            continue
        resolved.append(fid)
    return resolved, problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--verifier", default="audit-agent")
    ap.add_argument("--observation", default=None)
    ap.add_argument("--invoked-by", default="seal-gap-acceptance.py",
                    help="who ran this seal (recorded as the claim's "
                         "sealed_by; the regeneration names itself)")
    args = ap.parse_args()
    root = args.root.resolve()

    # The mechanical floor of the role boundary (G3): the verifier is not
    # the actor. `--verifier` is a LABEL (process-enforced — the writer is
    # never the only validator), but a verifier equal to the actor is
    # self-certification by label; it is refused at the door. A writer
    # passing `--verifier audit-agent` still satisfies it mechanically —
    # the procedure Sec. 5 names the residual.
    verifier = args.verifier.strip()
    if not verifier or verifier == "writer-agent":
        print("seal-gap-acceptance: REFUSED — the verifier IS the actor "
              f"({verifier!r}): independence is the audit role's; the "
              "mechanical floor is a verifier that is not the actor",
              file=sys.stderr)
        return 1

    manifest_path = root / MANIFEST
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    features = manifest.get("features", [])
    resolved, problems = resolve_entries(root, features)
    if problems:
        print("seal-gap-acceptance: REFUSED — the audit did not accept:")
        for p in problems:
            print(f"  {p}")
        return 1

    digest = canon.digest_obj("subject-manifest/v1", features)
    claim = verification.new_claim(
        "gap-manifest-acceptance",
        "each of the gap manifest's implementation entries cites an artifact "
        "that exists, whose sha256 matches the entry, which names the "
        "requirement id, with no circular citation",
        subject_digest=digest, actor="writer-agent")
    verification.bind(claim, "entries", digest)

    # The observation says what the audit actually verified — the bindings
    # this script re-resolved — never a gate run it did not perform (G2),
    # and the invoker is recorded because the regeneration seals this claim
    # inside the writer's own run (rule-proof-07): independence is the
    # process role's label, and the claim must not read as if the seal had
    # looked at anything beyond the entries it re-resolved.
    observation = args.observation or (
        f"the audit role re-resolved all {len(resolved)} entry/entries: each "
        f"artifact exists, its sha256 matches the entry, the artifact names "
        f"the requirement id, and no citation is circular")
    observation = (f"{observation}; sealed_by={args.invoked_by} — the claim "
                   f"verifies the bindings only, and independence is "
                   f"process-enforced (the independent audit re-runs the "
                   f"gates), not mechanic")

    def audit_verifier(_c):
        return True, {"observation": observation, "entries": resolved}

    verification.verify_independently(claim, audit_verifier,
                                      observed_digests={"entries": digest})
    claim["actor"] = "writer-agent"
    claim["verifier_role"] = verifier
    claim["sealed_by"] = args.invoked_by
    claim["independence_scope"] = "process-label"

    claim_path = root / CLAIM_PATH
    claim_path.write_text(json.dumps(claim, indent=2, sort_keys=True) + "\n",
                          encoding="utf-8")
    manifest["acceptance"] = {"path": CLAIM_PATH,
                              "sha256": verification.digest_claim(claim)}
    manifest_path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"seal-gap-acceptance: ACCEPTED — {len(resolved)} entry/entries "
          f"verified; claim sealed at {CLAIM_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

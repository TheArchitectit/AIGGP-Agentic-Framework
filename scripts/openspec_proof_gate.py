#!/usr/bin/env python3
# // spec: rule-proof-01, rule-proof-02, rule-proof-03, rule-proof-04, rule-proof-05, rule-proof-06
"""openspec_proof_gate.py — the sha256 proof gate for openspec work.

Every openspec requirement is bound to the coded work that implements it:
**requirement id -> source file(s) -> sha256**. The proof ledger records the
binding, built off the SAME discovery scan the traceability gate uses
(scripts/lib/spec_discovery.py — SGA-05: one discovery, two consumers, so the
proof and the coverage can never disagree about what covers a requirement).
``--check`` re-resolves the markers, re-hashes the source files, and verifies
the binding still holds. A requirement without a proof, or a hash that drifted
from the recorded one, is a hard failure.

This is the hard-gate rule for any openspec work: a spec or change package
whose coded work carries no sha256 proof does not pass. The traceability gate
asks "does a marker reference the id"; this gate asks "does the CODED WORK
carry the id's hash" — the cryptographic binding behind the reference.

Modes:
  --build     build/refresh the proof ledger (.guardrails/openspec-proof-ledger.json)
  --check     verify the ledger — hard gate (unproven requirement or hash drift -> exit 1)
  --report    print per-requirement proof detail
  --gaps      the gap-feature audit: every gap-analysis feature -> its implementation -> sha256
              (manifest .guardrails/gap-features.json; a feature is IMPLEMENTED (hash
              matches) or EXPLICITLY ABSENT (a named reason) — never silently missing)
  --ledger    the ledger path (default .guardrails/openspec-proof-ledger.json)
  --gap-manifest  the gap manifest path (default .guardrails/gap-features.json)

Exit codes: 0 pass, 1 a proof failure (check, or build under --strict),
2 usage/config error, 3 nothing scanned (an empty scan is a failure, never
a green pass — F1).

The proof surface is exactly two things, both digest-bound (audit 2026-12-10,
the vacuous-green review):
  * source markers (`spec: <id>` in a scanned source file) — the ledger binds
    requirement -> file(s) -> sha256;
  * gap-manifest implementation entries — path + sha256, the entry must bind
    its bytes (F5), must not be circular (the requirement's own spec or the
    gate's own records — F3), and a recorded absence is a GAP, never a proof
    (F2).
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from spec_discovery import (  # noqa: E402
    collect_requirements,
    collect_marker_files,
    find_spec_files,
)

DEVGATE_ROOT = Path(__file__).resolve().parent.parent
if str(DEVGATE_ROOT) not in sys.path:
    sys.path.insert(0, str(DEVGATE_ROOT))
from hub.coherence import canon, verification  # noqa: E402

SCHEMA = "devgate.openspec-proof/v1"
DEFAULT_LEDGER = ".guardrails/openspec-proof-ledger.json"
DEFAULT_GAP_MANIFEST = ".guardrails/gap-features.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_ledger(root: Path) -> dict:
    """Walk the openspecs, resolve each requirement id to its source marker
    files, hash them, and record the binding."""
    requirements = collect_requirements(root)
    marker_files = collect_marker_files(root)
    ledger = {
        "schema": SCHEMA,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "requirements": {},
        "summary": {"total": 0, "proven": 0, "unproven": 0},
    }
    for cap, reqs in sorted(requirements.items()):
        ledger["requirements"][cap] = {}
        for rid, spec_path in sorted(reqs.items()):
            # group the marker lines per file
            by_file: dict[str, list[int]] = {}
            for rel, lineno in marker_files.get(rid, []):
                by_file.setdefault(rel, []).append(lineno)
            sources = []
            for rel in sorted(by_file):
                fpath = root / rel
                if not fpath.is_file():
                    continue
                sources.append({
                    "path": rel,
                    "sha256": sha256_file(fpath),
                    "lines": sorted(by_file[rel]),
                })
            ledger["requirements"][cap][rid] = {
                "spec": spec_path.relative_to(root).as_posix(),
                "sources": sources,
            }
            ledger["summary"]["total"] += 1
            if sources:
                ledger["summary"]["proven"] += 1
            else:
                ledger["summary"]["unproven"] += 1
    return ledger


def _is_circular_impl(rel_path: str) -> bool:
    """F3 (audit 2026-12-10): a proof must be the requirement's coded work.
    A published spec (the requirement's own definition) or the gate's own
    records (the gap manifest, the proof ledger) is circular — citing it
    "proves" a requirement with the document that merely states it."""
    p = rel_path.replace("\\", "/")
    if p.startswith("openspec/specs/"):
        return True
    base = p.rsplit("/", 1)[-1]
    return base in ("openspec-proof-ledger.json", "gap-features.json")


def entries_digest(features: list) -> str:
    """The staleness anchor for the manifest's acceptance claim: a canonical
    digest over the entries themselves (not the manifest wrapper, so the
    acceptance field cannot circularly bind its own claim)."""
    return canon.digest_obj("subject-manifest/v1", features)


def check_acceptance(root: Path, manifest: dict) -> tuple[str | None, dict]:
    """F7 (the 100%-agent-run closure, 2026-12-10): the manifest's entries
    need an INDEPENDENT acceptance — a claim the writer cannot self-certify
    (hub.coherence.verification: a VERIFIED claim without independent
    verification is rejected). On a platform with no human reviewer the
    truth of a citation is verified by the audit role's sealed claim, and
    the gate enforces the claim's integrity, independence and currency.

    Returns (problem, claim) — problem is None when the acceptance holds."""
    acc = manifest.get("acceptance")
    if not isinstance(acc, dict) or not acc.get("path") or not acc.get("sha256"):
        return ("no acceptance claim — the manifest carries no independent "
                "acceptance of its entries (the platform is agent-run: the "
                "audit role's sealed claim is the truth check)", {})
    cpath = root / acc["path"]
    if not cpath.is_file():
        return (f"acceptance claim {acc['path']!r} is missing", {})
    try:
        claim = json.loads(cpath.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return (f"acceptance claim unreadable: {exc}", {})
    if verification.digest_claim(claim) != acc["sha256"]:
        return ("acceptance claim digest drift — the claim was edited after "
                "it was sealed", claim)
    if claim.get("api_version") != verification.CLAIM_API_VERSION:
        return ("acceptance claim is not a devgate.verification.claim/v1", claim)
    if claim.get("state") != verification.VERIFIED:
        return (f"acceptance claim state is {claim.get('state')!r}, not VERIFIED",
                claim)
    iv = claim.get("independent_verification")
    if not isinstance(iv, dict) or not iv.get("ok") or not iv.get("observation"):
        return ("acceptance claim is self-certified — VERIFIED requires an "
                "independent verification record", claim)
    bound = (claim.get("bound_digests") or {}).get("entries")
    current = entries_digest(manifest.get("features", []))
    if bound != current:
        return ("acceptance claim is stale — the entries changed after the "
                "claim was verified (re-verify with a fresh claim)", claim)
    return (None, claim)


def gap_proof_index(root: Path, manifest_path: Path) -> tuple[dict, list]:
    """The gap-manifest proofs: requirement/feature id -> the implementation
    path whose sha256 currently matches. A document-side requirement (a
    corrected handoff, a synthetic fixture) whose coded work is an evidence
    document rather than a marked source file is proven HERE — the manifest
    names the document and its hash, and the index resolves only the entries
    that still match. The --check treats a gap-proven requirement as proven
    (the ledger's source markers and the gap manifest are two proof surfaces
    for one binding).

    The surface is three bindings deep (the 2026-12-10 reviews):
      * the entry binds the bytes (path + sha256 — F5);
      * the artifact names the requirement (F8, content binding: the
        document-side marker — a citation whose artifact never mentions the
        requirement proves nothing);
      * the manifest's entries carry an INDEPENDENT acceptance (F7 — the
        audit role's sealed claim, which the writer cannot self-certify;
        on a 100%-agent-run platform that claim, not a human review, is the
        truth check).

    Returns (index, problems) — a broken acceptance voids every entry's
    proof (no entry proves without it)."""
    problems: list = []
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}, problems
    acc_problem, _claim = check_acceptance(root, manifest)
    if acc_problem:
        problems.append(("__gap-manifest__", "", acc_problem))
        return {}, problems
    index = {}
    for feat in manifest.get("features", []):
        fid = feat.get("id")
        impl = feat.get("implementation")
        absence = feat.get("absence")
        if not fid:
            continue
        if impl and impl.get("path"):
            fpath = root / impl["path"]
            if not fpath.is_file():
                continue
            # A proof is a DIGEST binding (F5, audit 2026-12-10): an entry with
            # no sha256 proves by mere existence — the OK line would claim
            # "a sha256 proof" for a proof that carries no hash. Reject.
            expected = impl.get("sha256")
            if not expected:
                continue  # sha-less entry — not a proof until it names the bytes
            if sha256_file(fpath) != expected:
                continue  # drifted — not a valid proof until rebuilt
            # F3 (audit 2026-12-10): a proof must be the requirement's coded
            # work, not the requirement's own definition or the gate's own
            # records — citing the spec that states the requirement (or the
            # manifest/ledger that records the proof) is circular.
            if _is_circular_impl(impl["path"]):
                continue
            # F8 (the agent-run closure, 2026-12-10): the artifact must NAME
            # the requirement — the document-side marker. A citation whose
            # artifact never mentions the requirement id is a bare claim.
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if fid not in text:
                continue
            index[fid] = impl["path"]
        elif absence:
            # NOT a proof (F2, audit 2026-12-10): the manifest records the
            # absence and --gaps reports it as ABSENT (recorded) — but the
            # --check claim is "a sha256 proof of its coded work", and an
            # absence carries none. The audit fixture proved the
            # contradiction ("0/1 requirements proven … OK").
            continue
    return index, problems


def check_ledger(root: Path, ledger_path: Path, gap_proofs: dict | None = None) -> tuple[list, dict]:
    """Re-resolve + re-hash the current tree and compare against the recorded
    ledger. Returns (failures, current_ledger). A failure is one of:
      - not-in-ledger      a current requirement has no ledger entry (new spec)
      - unproven           a current requirement has no source marker (and no
                           gap-manifest proof)
      - hash-drift         the recorded hash/lines disagree with the current code
      - spec-gone          a ledger entry's requirement left the tree
    A requirement the gap manifest proves (a document-side implementation
    whose sha256 matches) is not an unproven failure.
    """
    gap_proofs = gap_proofs or {}
    try:
        recorded = json.loads(ledger_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"openspec-proof: cannot read ledger {ledger_path}: {exc}", file=sys.stderr)
        return [("__ledger__", "", f"ledger unreadable: {exc}")], build_ledger(root)
    current = build_ledger(root)
    failures = []
    rec_reqs = recorded.get("requirements", {})
    cur_reqs = current["requirements"]
    for cap, reqs in sorted(cur_reqs.items()):
        for rid, entry in sorted(reqs.items()):
            rec = rec_reqs.get(cap, {}).get(rid)
            if rec is None:
                failures.append((cap, rid, "not-in-ledger"))
            elif not entry["sources"]:
                if rid in gap_proofs:
                    continue  # document-side proof (the gap manifest) — proven
                failures.append((cap, rid, "unproven"))
            elif rec.get("sources") != entry["sources"]:
                failures.append((cap, rid, "hash-drift"))
    for cap, reqs in sorted(rec_reqs.items()):
        for rid in sorted(reqs):
            if rid not in cur_reqs.get(cap, {}):
                failures.append((cap, rid, "spec-gone"))
    return failures, current


def audit_gaps(root: Path, manifest_path: Path) -> tuple[list, dict]:
    """The gap-feature audit: every gap-analysis feature -> its implementation
    -> sha256. A feature is IMPLEMENTED (the recorded implementation path
    exists and its sha256 matches) or EXPLICITLY ABSENT (a named reason). A
    feature that is neither — missing from the tree with no recorded absence —
    is a hard failure (the gap that silently never got built)."""
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [("__manifest__", "", "gap manifest missing")], {"features": []}
    except json.JSONDecodeError as exc:
        return [("__manifest__", "", f"gap manifest unreadable: {exc}")], {"features": []}
    failures = []
    results = []
    # F7 (the agent-run closure): the manifest's entries need the audit
    # role's independent acceptance — a claim the writer cannot self-certify.
    acc_problem, _claim = check_acceptance(root, manifest)
    if acc_problem:
        failures.append(("__gap-manifest__", "", acc_problem))
        results.append({"id": "__gap-manifest__", "state": "UNACCEPTED",
                        "reason": acc_problem})
    for feat in manifest.get("features", []):
        fid = feat.get("id", "?")
        impl = feat.get("implementation")
        absence = feat.get("absence")
        if absence:
            results.append({"id": fid, "state": "ABSENT (recorded)", "reason": absence})
            continue
        if not impl or not impl.get("path"):
            failures.append((fid, "", "no implementation and no recorded absence"))
            results.append({"id": fid, "state": "UNRECORDED"})
            continue
        fpath = root / impl["path"]
        if not fpath.is_file():
            failures.append((fid, impl["path"], "implementation path missing"))
            results.append({"id": fid, "state": "MISSING", "path": impl["path"]})
            continue
        actual = sha256_file(fpath)
        expected = impl.get("sha256")
        if not expected:
            # F5 (audit 2026-12-10): an implementation entry must bind its
            # bytes — a sha-less entry is a claim with no proof.
            failures.append((fid, impl["path"], "no sha256 binding — the entry proves by existence only"))
            results.append({"id": fid, "state": "UNBOUND", "path": impl["path"]})
            continue
        if _is_circular_impl(impl["path"]):
            failures.append((fid, impl["path"], "circular proof — the requirement's own spec or the gate's own record"))
            results.append({"id": fid, "state": "CIRCULAR", "path": impl["path"]})
            continue
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        if fid not in text:
            failures.append((fid, impl["path"],
                             "the artifact does not name the requirement id — "
                             "a citation whose artifact never mentions the requirement proves nothing"))
            results.append({"id": fid, "state": "UNREFERENCED", "path": impl["path"]})
            continue
        if actual != expected:
            failures.append((fid, impl["path"], "sha256 drift"))
            results.append({"id": fid, "state": "DRIFT", "path": impl["path"]})
        else:
            results.append({"id": fid, "state": "IMPLEMENTED", "path": impl["path"],
                            "sha256": actual})
    return failures, {"features": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--build", action="store_true", help="build/refresh the ledger")
    parser.add_argument("--check", action="store_true", help="verify the ledger (hard gate)")
    parser.add_argument("--report", action="store_true", help="per-requirement proof detail")
    parser.add_argument("--strict", action="store_true",
                        help="with --build: fail when any requirement is unproven")
    parser.add_argument("--gaps", action="store_true", help="the gap-feature audit")
    parser.add_argument("--ledger", type=Path, default=None)
    parser.add_argument("--gap-manifest", type=Path, default=None)
    args = parser.parse_args()
    root = args.root.resolve()
    ledger_path = (args.ledger or root / DEFAULT_LEDGER)
    gap_path = args.gap_manifest or root / DEFAULT_GAP_MANIFEST

    try:
        spec_files = find_spec_files(root)
        requirements = collect_requirements(root)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"openspec-proof: discovery error: {exc}", file=sys.stderr)
        return 2
    total_ids = sum(len(r) for r in requirements.values())
    if total_ids == 0 and spec_files:
        print(f"openspec-proof: found {len(spec_files)} spec file(s) but 0 requirement "
              "IDs in the <!-- id: name --> format — a config error, not a clean tree.")
        return 2
    if not spec_files and total_ids == 0:
        if args.check or args.gaps:
            # An empty scan is a failure, never a green pass: a tree whose
            # discovery finds nothing (wrong layout, missing openspec/, an
            # empty repo) must not read "every requirement carries a proof".
            print("openspec-proof: nothing scanned (no spec files, no requirement "
                  "IDs) — an empty scan is a failure, never a green pass.", file=sys.stderr)
            return 3
        print("openspec-proof: no spec files and no requirement IDs (nothing to prove).")
        return 0

    if args.gaps:
        failures, report = audit_gaps(root, gap_path)
        feats = report["features"]
        implemented = sum(1 for f in feats if f["state"] == "IMPLEMENTED")
        absent = sum(1 for f in feats if f["state"].startswith("ABSENT"))
        print(f"openspec-proof gaps: {len(feats)} feature(s) — {implemented} implemented, "
              f"{absent} recorded-absent, {len(feats) - implemented - absent} failing")
        if args.report:
            for f in feats:
                print(f"  {f['id']}: {f['state']}" +
                      (f" ({f.get('path') or f.get('reason', '')})" if f.get("path") or f.get("reason") else ""))
        if failures:
            for fid, path, why in failures:
                print(f"openspec-proof gap: {fid}" + (f" [{path}]" if path else "") + f": {why}")
            return 1
        return 0

    if args.build:
        ledger = build_ledger(root)
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
        s = ledger["summary"]
        print(f"openspec-proof: ledger built — {s['proven']}/{s['total']} requirements "
              f"proven ({s['unproven']} unproven) -> {ledger_path.relative_to(root)}")
        if args.report:
            for cap, reqs in sorted(ledger["requirements"].items()):
                for rid, entry in sorted(reqs.items()):
                    state = "PROVEN" if entry["sources"] else "UNPROVEN"
                    files = ", ".join(f"{src['path']}:{src['sha256'][:12]}…" for src in entry["sources"])
                    print(f"  {rid}: {state}" + (f" [{files}]" if files else ""))
        if args.strict and ledger["summary"]["unproven"]:
            print(f"openspec-proof: --strict — {ledger['summary']['unproven']} unproven "
                  "requirement(s) block the build")
            return 1
        return 0

    if args.check:
        if not ledger_path.is_file():
            print(f"openspec-proof: no ledger at {ledger_path} — build it with --build "
                  "(a project without a proof ledger does not pass the hard gate).")
            return 1
        gap_proofs, gap_problems = gap_proof_index(root, gap_path)
        failures, current = check_ledger(root, ledger_path, gap_proofs)
        for fid, path, why in gap_problems:
            failures.append((fid, path, why))
        s = current["summary"]
        print(f"openspec-proof: {s['proven']}/{s['total']} requirements proven at the "
              f"current head; ledger {ledger_path.relative_to(root)}")
        if args.report:
            for cap, reqs in sorted(current["requirements"].items()):
                for rid, entry in sorted(reqs.items()):
                    state = "PROVEN" if entry["sources"] else "UNPROVEN"
                    files = ", ".join(f"{src['path']}:{src['sha256'][:12]}…" for src in entry["sources"])
                    print(f"  {rid}: {state}" + (f" [{files}]" if files else ""))
        if failures:
            # group by failure kind
            by_kind: dict[str, list] = {}
            for cap, rid, why in failures:
                by_kind.setdefault(why, []).append(f"{cap}/{rid}" if rid else cap)
            for why, items in sorted(by_kind.items()):
                shown = ", ".join(items[:8]) + ("…" if len(items) > 8 else "")
                print(f"openspec-proof: {why} ({len(items)}): {shown}")
            print(f"openspec-proof: HARD GATE FAILURE — {len(failures)} proof failure(s). "
                  "Rebuild with --build after reviewing the drift.")
            return 1
        gap_only = sum(1 for cap, reqs in current["requirements"].items()
                       for rid, entry in reqs.items()
                       if not entry["sources"] and rid in gap_proofs)
        print(f"openspec-proof: OK — every requirement is BOUND to a sha256-stable "
              f"artifact that names it ({s['proven']} source-marked, {gap_only} "
              f"gap-manifest-bound) and the ledger matches the current tree. "
              f"NOTE: this is a binding certificate, not a completion certificate — "
              f"implementation_audit.py checks whether the work is demonstrated.")
        return 0

    # default: report
    ledger = build_ledger(root)
    s = ledger["summary"]
    print(f"openspec-proof: {s['proven']}/{s['total']} requirements proven "
          f"({s['unproven']} unproven)")
    if args.report:
        for cap, reqs in sorted(ledger["requirements"].items()):
            for rid, entry in sorted(reqs.items()):
                state = "PROVEN" if entry["sources"] else "UNPROVEN"
                files = ", ".join(f"{src['path']}:{src['sha256'][:12]}…" for src in entry["sources"])
                print(f"  {rid}: {state}" + (f" [{files}]" if files else ""))
    return 0


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("openspec-proof", main(), standard=[__file__]))
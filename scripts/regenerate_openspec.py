#!/usr/bin/env python3
# // spec: agent-procedure-01, spec-state-15
"""regenerate_openspec.py — the one command that regenerates the openspec
surface after spec work.

The ceremony after any spec change is a sequence (the archive, the closure
table + ledger rows + sealed bundles, the index, the plan + routing, the
gap-manifest re-pin + the acceptance, the proof ledger, the checksums).
This tool runs the REGENERABLE steps and names the manual ones — so the
surface is never half-regenerated, and the gates (the index check, the
catalog control, the spec-state, the proof, the checksums) see a tree that
was regenerated on purpose, not by accident.

Steps (the regenerable):
  1. the gap-manifest re-pin      every implementation entry re-bound to its
                                 artifact's current bytes
  2. the acceptance re-seal      the audit role's claim (refuses if a
                                 citation is unbacked)
  3. the proof ledger rebuild    the requirement -> source/gap bindings
  4. the spec index              the generated index + the plan/routing links
  5. the checksums               the shipped source bytes

Steps this tool REPORTS (the manual — the ceremony's human/agent judgments):
  * the closure table cells + the ledger rows + the sealed bundles (the
    state transitions carry authority in the SAME diff — procedure Sec. 3),
  * the CHANGELOG/VERSION + the tag (the release cut — the gate reads
    VERSION and demands HEAD == the tag).

Usage:
  python3 scripts/regenerate_openspec.py --root <repo> [--check]

Exit: 0 all regenerated + the gates accept; 1 a gate refused; 3 nothing
scanned (an empty tree is a failure, never a green pass).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPTS.parent))
if str(SCRIPTS / "lib") not in sys.path:
    sys.path.insert(0, str(SCRIPTS / "lib"))
import spec_discovery  # noqa: E402  (one discovery, both layouts)


def discover_specs(root: Path) -> list[Path]:
    """Every spec this tool must regenerate against, in BOTH OpenSpec layouts.

    spec-state-15: the pre-2026-12-12 scan was `root/openspec/**/spec.md`
    only, so a docs-tree repo (specs under `docs/openspec/specs/`) evaluated
    nothing and the tool reported NOT_RUN — an honest zero-input verdict
    that hid a tree with a full spec universe. The discovery is the shipped
    `spec_discovery.find_spec_files` (published specs + active change
    deltas + the docs-tree layout), never a second glob that can drift from
    the gates that read the same tree (SGA-05).
    """
    return spec_discovery.find_spec_files(root)


def run(cmd, cwd, name):
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900)
    tail = [l for l in ((r.stdout or "") + (r.stderr or "")).splitlines() if l.strip()]
    print(f"  {name}: " + (tail[-1][:100] if tail else "(no output)"))
    return r.returncode


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--check", action="store_true",
                    help="verify only (no regeneration)")
    args = ap.parse_args()
    root = args.root.resolve()

    spec_files = discover_specs(root)
    if not spec_files:
        print("regenerate-openspec: nothing scanned (no specs in either "
              "layout: openspec/specs, openspec/changes/*/specs, "
              "docs/openspec/specs) — an empty scan is a failure, never a "
              "green pass", file=sys.stderr)
        return 3
    print(f"regenerate-openspec: discovered {len(spec_files)} spec file(s) "
          f"(both layouts)")

    print("regenerate-openspec: the ceremony")
    codes = []
    if not args.check:
        # 1. the gap-manifest re-pin (the implementation entries re-bound)
        gm_path = root / ".guardrails" / "gap-features.json"
        if gm_path.is_file():
            gm = json.loads(gm_path.read_text(encoding="utf-8"))
            n = 0
            for f in gm.get("features", []):
                impl = f.get("implementation") or {}
                if impl.get("path"):
                    p = root / impl["path"]
                    if p.is_file():
                        impl["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
                        n += 1
            gm_path.write_text(json.dumps(gm, indent=1) + "\n", encoding="utf-8")
            print(f"  gap-manifest re-pin: {n} entry/entries re-bound")
        # 2. the acceptance re-seal (the audit role's claim)
        if (SCRIPTS / "seal-gap-acceptance.py").is_file():
            codes.append(run([sys.executable, str(SCRIPTS / "seal-gap-acceptance.py"),
                              "--root", str(root), "--verifier", "audit-agent",
                              "--invoked-by", "regenerate_openspec.py"],
                             root, "acceptance re-seal"))
        # 3. the proof ledger rebuild
        codes.append(run([sys.executable, str(SCRIPTS / "openspec_proof_gate.py"),
                          "--root", str(root), "--build"], root, "proof ledger"))
        # 4. the spec index
        idx = root / "scripts" / "spec_index.py"
        if idx.is_file():
            codes.append(run([sys.executable, str(idx), "--write"], root, "spec index"))
        # 5. the checksums
        cs = root / "scripts" / "gen-checksums.py"
        if cs.is_file():
            codes.append(run([sys.executable, str(cs), "generate"], root, "checksums"))

    # the gates accept the regenerated tree
    for name, cmd in (
        ("proof check", [sys.executable, str(SCRIPTS / "openspec_proof_gate.py"), "--root", str(root), "--check"]),
    ):
        codes.append(run(cmd, root, name))
    # rule-proof-08: the acceptance seal is re-derived, not re-read. The seal
    # records the commands an auditor must run; this is the first of them, run
    # here so a manifest/artifact drift since the last seal is a red on the
    # push that caused it (and a tree with no seal reports NOT_RUN, not exit 0).
    seal = SCRIPTS / "seal-gap-acceptance.py"
    if seal.is_file() and (root / ".guardrails" / "gap-acceptance.claim.json").is_file():
        codes.append(run([sys.executable, str(seal), "--root", str(root), "--check"],
                         root, "acceptance re-derivation"))
    idx = root / "scripts" / "spec_index.py"
    if idx.is_file():
        codes.append(run([sys.executable, str(idx), "--check"], root, "index check"))

    print("regenerate-openspec: the MANUAL steps this tool reports (the "
          "ceremony's judgments — procedure Sec. 3 and Sec. 4):")
    print("  * the closure table cells + the ledger rows + the sealed evidence "
          "bundles (a state change and its row are ONE diff)")
    print("  * the CHANGELOG/VERSION + the annotated tag (the release cut: the "
          "gate reads VERSION and demands HEAD == the tag)")
    ok = all(c == 0 for c in codes)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

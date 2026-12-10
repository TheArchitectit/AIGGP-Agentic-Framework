#!/usr/bin/env python3
# // spec: gate-report-01, gate-report-02, gate-report-03
"""gate-report.py — the uniform gate report (rule gate-report-01..03).

Every gate reports the same way, and every report is a digest-bound proof:

    gate-report: <name> <result> — <N> checked; <surfaces> (subject
    sha256:<12>…, standard sha256:<12>…)

  * `<result>` is OK | FAIL | NOT_RUN — never a bare echo;
  * `<N> checked` is the count of evaluated inputs — zero inputs is NOT_RUN
    and exit 3 (an empty scan is a failure, never a green pass);
  * `subject` binds WHAT was checked (the tree commitment, or the named
    files' digests) and `standard` binds WHAT enforced (the rule/contract
    files' digests) — a report without both is a claim about nothing.

Usage (CLI):
  python3 scripts/gate-report.py --name "pattern scan" --result OK \\
      --checked 214 --surfaces "81 rules in effect" \\
      [--subject-tree ROOT | --subject-file PATH ...] [--standard PATH ...]

Exit codes (frozen): 0 OK, 1 FAIL, 3 NOT_RUN (including zero inputs).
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

EXIT_OK, EXIT_FAIL, EXIT_NOT_RUN = 0, 1, 3
RESULTS = ("OK", "FAIL", "NOT_RUN")


def _file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def subject_digest(root: Path, tree: bool, files: list[str]) -> tuple[str, int]:
    """The subject commitment + its evaluated-input count: the tracked tree,
    or the named files. The count is what the emptiness rule reads — a gate
    whose subject holds nothing evaluated nothing."""
    if tree:
        try:
            from hub.coherence import verification
            tracked = [p for p in root.rglob("*") if p.is_file()]
            return verification.content_commitment(root), len(tracked)
        except Exception:
            return "sha256:unavailable", 0
    def _rel(p: str) -> str:
        try:
            return str((root / p).resolve().relative_to(root))
        except Exception:
            return p
    present = [_rel(p) for p in sorted(files) if (root / p).is_file()]
    if len(present) == 1:
        # one artifact: its own sha256 — comparable to a manifest entry.
        return "sha256:" + _file_digest(root / present[0]), 1
    payload = "\n".join(f"{p}:{_file_digest(root / p)}" for p in present).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest(), len(present)


def standard_digest(root: Path, files: list[str]) -> str:
    if not files:
        return "sha256:none-declared"
    return subject_digest(root, False, files)[0]


def report(name: str, result: str, checked: int, surfaces: str = "",
           subject: str = "sha256:none-declared",
           standard: str = "sha256:none-declared",
           details: str = "") -> int:
    """The uniform gate report. Returns the exit code for the result.

    Zero evaluated inputs is NEVER green: the result is forced to NOT_RUN
    (exit 3) whatever the caller claimed — an empty scan is a failure, never
    a green pass (the vacuous-green rule, measured on every gate in the
    2026-12-10 census)."""
    if result not in RESULTS:
        print(f"gate-report: unknown result {result!r}", file=sys.stderr)
        return 2
    if checked <= 0:
        result = "NOT_RUN"
    line = (f"gate-report: {name} {result} — {checked} checked"
            + (f"; {surfaces}" if surfaces else "")
            + f" (subject {subject[:19]}…, standard {standard[:19]}…)")
    print(line)
    if result == "NOT_RUN":
        print(f"gate-report: {name} evaluated zero inputs — an empty scan is "
              f"a failure, never a green pass", file=sys.stderr)
    if details:
        print(details)
    return {"OK": EXIT_OK, "FAIL": EXIT_FAIL, "NOT_RUN": EXIT_NOT_RUN}[result]


def finish(name: str, code: int, root: Path | None = None,
           standard: list[str] | None = None, surfaces: str = "",
           checked: int | None = None) -> int:
    """The adoption shim: a gate's `__main__` becomes

        sys.exit(gate_report.finish("check_charset", main()))

    and its exit code becomes the uniform, digest-bound report. Usage errors
    (exit 2) pass through untouched — a bad invocation is not a verdict. The
    subject is the tree the gate ran against; `checked` defaults to the
    subject's evaluated-input count (the emptiness rule reads it)."""
    if code == 2:
        return 2
    root = root or Path.cwd()
    subject, counted = subject_digest(root, True, [])
    result = {0: "OK", 1: "FAIL", 3: "NOT_RUN"}.get(code, "FAIL")
    return report(name, result, checked if checked is not None else counted,
                  surfaces, subject, standard_digest(root, standard or []))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--result", required=True, choices=RESULTS)
    ap.add_argument("--checked", type=int, default=None)
    ap.add_argument("--surfaces", default="")
    ap.add_argument("--subject-tree", action="store_true")
    ap.add_argument("--subject-file", action="append", default=[])
    ap.add_argument("--standard", action="append", default=[])
    ap.add_argument("--details", default="")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    args = ap.parse_args()
    root = args.root.resolve()
    subject, counted = (subject_digest(root, args.subject_tree, args.subject_file)
                        if (args.subject_tree or args.subject_file)
                        else ("sha256:none-declared", 0))
    standard = standard_digest(root, args.standard)
    checked = args.checked if args.checked is not None else counted
    return report(args.name, args.result, checked, args.surfaces,
                  subject, standard, args.details)


if __name__ == "__main__":
    sys.exit(main())

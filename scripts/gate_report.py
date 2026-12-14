#!/usr/bin/env python3
# // spec: gate-report-01, gate-report-02, gate-report-03, gate-report-04
"""gate-report.py — the uniform gate report (rule gate-report-01..03).

Every gate reports the same way, and every report is a digest-bound proof:

    gate-report: <name> <result> — <N> checked; <surfaces> (subject
    sha256:<12>…, standard sha256:<12>…)

  * `<result>` is OK | FAIL | NOT_RUN — never a bare echo;
  * `<N> checked` is the count of evaluated inputs — zero inputs is NOT_RUN
    and exit 3 (an empty scan is a failure, never a green pass);
  * `subject` binds WHAT was checked (the SCOPED tree commitment — the
    `.guardrails/scope.json` contract is honored, so build output and
    vendored trees never enter the subject — or the named files' digests)
    and `standard` binds WHAT enforced (the rule/contract files' digests) —
    a report without both is a claim about nothing.

Usage (CLI):
  python3 scripts/gate-report.py --name "pattern scan" --result OK \\
      --checked 214 --surfaces "81 rules in effect" \\
      [--subject-tree ROOT | --subject-file PATH ...] [--standard PATH ...]

Exit codes (frozen): 0 OK, 1 FAIL, 3 NOT_RUN (including zero inputs).
"""
from __future__ import annotations

import argparse
import os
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


def scoped_tree_commitment(root: Path) -> tuple[str, int]:
    """The subject commitment over the tree a gate EVALUATED (fw-scope-02).

    The old subject hashed everything beneath the root, including build
    output: on a Rust consumer with a 146,786-file / 88 GB ``target/`` the
    commitment cost 2-10 minutes per gate run (38 s without it), and the
    subject was not the tree any gate had evaluated — a build artifact is
    never first-party source. The walk therefore prunes the scope contract's
    ``skip_dirs`` (``.guardrails/scope.json``) and commits what is left.

    A tree that declares NO scope contract (a partial copy, a fixture) is
    committed whole, and the report says so on stderr: there is no declared
    scope to honor, so the whole tree is the only truthful subject. An
    UNPARSEABLE contract is a configuration error and propagates — a gate
    that cannot read the scope must not silently choose one.

    The commitment keeps ``hub.coherence.verification.content_commitment``'s
    shape (``evidence-manifest/v1`` over ``path``/``sha256`` entries) so a
    subject digest remains the same kind of object; only the SET differs, and
    the difference is the recorded scope. The service function is untouched:
    evidence bundles bind whole trees on purpose.
    """
    from hub.coherence import canon

    sys.path.insert(0, str(SCRIPTS))
    import gate_common  # noqa: PLC0415  (scripts/ is the sibling root)

    try:
        skip = gate_common.load_skip_dirs_at(root)
    except FileNotFoundError:
        skip = frozenset()
        print(f"gate-report: no .guardrails/scope.json under {root} or beside "
              f"the reporter — the subject is the WHOLE tree; declare the "
              f"scope contract to bind only the evaluated tree (fw-scope-01)",
              file=sys.stderr)

    entries = []
    for path, rel in gate_common.scoped_files(root, skip):
        entries.append({"path": rel, "sha256": "sha256:" + _file_digest(path)})
    entries.sort(key=lambda e: e["path"])
    return canon.digest_obj("evidence-manifest/v1",
                            {"commitment": "tree/v1", "entries": entries}), len(entries)


def subject_digest(root: Path, tree: bool, files: list[str]) -> tuple[str, int]:
    """The subject commitment + its evaluated-input count: the SCOPED tree
    (``.guardrails/scope.json`` — fw-scope-02), or the named files. The count
    is what the emptiness rule reads — a gate whose subject holds nothing
    evaluated nothing."""
    if tree:
        try:
            return scoped_tree_commitment(root)
        except Exception as exc:  # noqa: BLE001 (the report degrades, never the verdict)
            # The commitment is unavailable (no canonicalization module, an
            # unreadable scope contract): say why, then evaluate nothing —
            # the emptiness rule turns that into NOT_RUN. A subject nobody
            # could compute is never a green pass.
            print(f"gate-report: the subject commitment is unavailable "
                  f"({type(exc).__name__}: {exc}) — evaluating nothing",
                  file=sys.stderr)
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

    Zero evaluated inputs is NEVER green: an OK whose `checked` is zero is
    forced to NOT_RUN (exit 3) whatever the caller claimed — an empty scan is
    a failure, never a green pass (the vacuous-green rule, measured on every
    gate in the 2026-12-10 census).

    A FAIL is already not green, and its verdict is the gate's: it is never
    rewritten as NOT_RUN. That distinction matters because `checked` can be
    the REPORTER's count (the subject commitment) rather than the gate's own
    input count — when the commitment is unavailable (a partial checkout with
    no `hub/coherence`) the count reads zero, and downgrading a real failure
    to "could not run" would erase the finding the gate produced.
    """
    if result not in RESULTS:
        print(f"gate-report: unknown result {result!r}", file=sys.stderr)
        return 2
    if checked <= 0 and result == "OK":
        result = "NOT_RUN"
    line = (f"gate-report: {name} {result} — {checked} checked"
            + (f"; {surfaces}" if surfaces else "")
            + f" (subject {subject[:19]}…, standard {standard[:19]}…)")
    print(line)
    # A run-scoped verdict log for the NOT_RUN monitor (docs/NOT-RUN.md): the
    # monitor reads gate-report lines and fails an anonymous skip, so the log
    # line carries the BLOCKER in its reason position — never a bare count,
    # which would read as a named reason and hide a silent drop.
    log = os.environ.get("GATE_REPORT_LOG")
    if log:
        try:
            with open(log, "a", encoding="utf-8") as fh:
                if result == "NOT_RUN":
                    blocker = (details.strip()
                               or "zero inputs evaluated — the gate could not run")
                    fh.write(f"gate-report: {name} NOT_RUN — {blocker}\n")
                else:
                    fh.write(f"gate-report: {name} {result} — {checked} checked\n")
        except OSError:
            pass
    if result == "NOT_RUN":
        print(f"gate-report: {name} evaluated zero inputs — an empty scan is "
              f"a failure, never a green pass", file=sys.stderr)
    if details:
        print(details)
    return {"OK": EXIT_OK, "FAIL": EXIT_FAIL, "NOT_RUN": EXIT_NOT_RUN}[result]


def finish(name: str, code: int, root: Path | None = None,
           standard: list[str] | None = None, surfaces: str = "",
           checked: int | None = None, details: str = "") -> int:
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
                  surfaces, subject, standard_digest(root, standard or []),
                  details)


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

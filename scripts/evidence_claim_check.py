#!/usr/bin/env python3
# // spec: evc-01, evc-02, evc-03, evc-04, evc-05, evc-06, evc-07, evc-08, gate-report-01
"""evidence_claim_check.py — mock, stub, or deferral without evidence is not a decision.

WHY THIS EXISTS (measured, not theoretical)
Across 67 days of the digest open-items ledger (`ai-news/nextday-actions.md`,
2026-08-27 -> 2026-11-05), the corpus repeatedly records work that was *declared*
done or blocked without anything a reviewer could check:

    2026-08-26  "TODO/stub/deferred audit — 11 promoted items" (the audit itself is item NEXT-014)
    2026-09-01  "Project Eta's KMS key-rotation landed but is unexercised — confirm a
                 mid-life rotation round-trip test"
    2026-09-02  "N2 mixed-embedding hot-swap — verify artifact stores are single-format
                 or pin before expanding support"
    2026-11-05  "Replace N78's all-caps errata commit subjects with a structured errata
                 file carrying IDs so the failure modes can be counted and gated"

The verify/not-verified family appears on 59/67 days (88%, longest streak 19). The subset
that matters here is narrower and worse: a marker that *looks like* a finished decision.

Three specific shapes, all of which read as complete to a reviewer skimming a diff:
  * `deferred` with no owner, no reason, or no expiry
  * `mock`/`fake` data shipped with no pointer to the real source it stands in for
  * `stub`/`TODO`/`NotImplemented` left in a path that claims to be implemented

This gate makes each one carry a reference a reviewer can follow. It does not forbid any
of them — legitimately deferred and legitimately mocked work is normal. It forbids the
*unevidenced* form.

CONTRACT
  Scan tracked source files for markers, then require an evidence annotation:

    DEFERRED(owner=roger, reason="blocked on PG16 window", review=2027-01-15)
    MOCK(src="docs/fixtures/orders-api.json", why="vendor sandbox unavailable")
    STUB(issue="AIGGP-412", why="interface frozen, impl next sprint")

  A marker with no annotation is a violation. An annotation missing a required field is a
  violation. A `review` date in the past is a violation (deferral expired).

  Markers are only counted in code paths that are NOT explicitly excluded, so a fixtures
  directory or a test double with a real backing file can be declared in the allowlist.

Exit codes: 0 pass | 1 violation | 2 usage/config error | 3 nothing scanned
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

EXIT_OK, EXIT_VIOLATION, EXIT_USAGE, EXIT_EMPTY = 0, 1, 2, 3

# marker shapes this gate governs
MARKERS = {
    "DEFERRED": {"required": ("owner", "reason", "review")},
    "MOCK":     {"required": ("src", "why")},
    "STUB":     {"required": ("issue", "why")},
}

# annotated form: MARKER(field="value", field="value")
ANNOT_RE = re.compile(
    r"\b(DEFERRED|MOCK|STUB)\(([^)\n]{1,400})\)"
)
# A bare marker counts only when it *is* a marker, not when prose mentions the word.
# The 2026-11-05 run against AIGGP's own scripts produced 11 false positives out of 14
# findings — every one a sentence *describing* TODO handling (e.g. "a function body that
# is a TODO"). A gate with that signal-to-noise ratio gets allowlisted into uselessness,
# which is the exact failure `silent-success-scan.sh` exists to catch. So: require the
# token to open a comment, or be followed by a colon/paren, or stand alone as an
# uppercase marker.
BARE_RE = re.compile(
    r"(?:^\s*(?:#|//|/\*|--|;)\s*(TODO|FIXME|XXX)\b(?!,))"   # opens a comment
    r"|\b(TODO|FIXME|XXX)(?=\s*[:()\[])"                     # TODO: / TODO( / TODO[
    r"|\bNotImplementedError\b"                                # a real raise
)
FIELD_RE = re.compile(r'(\w+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^,\s)]+))')
EXACT_LINE_RE = re.compile(
    r"^line-sha256 ([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+) "
    r"([^:\s]+):([1-9][0-9]*) ([0-9a-f]{64})$"
)
REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")

SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".gz",
               ".woff", ".woff2", ".ttf", ".ico", ".mp3", ".wav", ".ogg", ".mp4"}


def parse_fields(body: str) -> dict:
    out = {}
    for m in FIELD_RE.finditer(body):
        val = m.group(2) or m.group(3) or m.group(4) or ""
        out[m.group(1)] = val.strip()
    return out


def load_allow(path: Path | None) -> tuple[list[str], dict[tuple[str, str, int], str]]:
    if path is None or not path.exists():
        return [], {}
    globs, exact = [], {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("line-sha256 "):
            match = EXACT_LINE_RE.fullmatch(line)
            if match is None:
                raise ValueError("malformed exact-line exemption")
            repository, rel, number, digest = match.groups()
            pure = PurePosixPath(rel)
            if pure.is_absolute() or ".." in pure.parts or str(pure) != rel:
                raise ValueError("exact-line exemption path must be normalized and relative")
            key = (repository.casefold(), rel, int(number))
            if key in exact:
                raise ValueError("duplicate exact-line exemption")
            exact[key] = digest
        else:
            globs.append(line)
    return globs, exact


def repository_id(root: Path) -> str | None:
    configured = os.environ.get("GITHUB_REPOSITORY", "")
    if configured:
        return configured if REPOSITORY_RE.fullmatch(configured) else None
    result = subprocess.run(
        ["git", "-C", str(root), "remote", "get-url", "origin"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        return None
    remote = result.stdout.strip()
    if "://" in remote:
        parsed = urlsplit(remote)
        if parsed.hostname != "github.com" or parsed.query or parsed.fragment:
            return None
        rel = parsed.path.strip("/").removesuffix(".git")
    else:
        match = re.fullmatch(r"(?:[^@/]+@)?github\.com:([^?]+)", remote)
        if match is None:
            return None
        rel = match.group(1).strip("/").removesuffix(".git")
    return rel if REPOSITORY_RE.fullmatch(rel) else None


def scan(root: Path, allow_globs: list[str],
         exact_lines: dict[tuple[str, str, int], str] | None = None,
         current_repository: str | None = None,
         skip_dirs: frozenset[str] | set[str] | None = None) -> tuple[list[dict], int]:
    """Scan the SCOPED first-party tree (evc-08) for unevidenced markers.

    The walk honors ``.guardrails/scope.json``: a Rust consumer's ``target/``
    held 146,786 generated files, and this gate read 71+ of their embedded
    "TODO"/"stub" strings as source claims it had to find evidence for — a
    finding about a build artifact is a finding about nothing. The walk
    PRUNES skipped directories (gate_common.scoped_files) instead of listing
    and filtering, so the cost is the first-party tree's, not the whole disk.
    """
    import fnmatch
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gate_common
    exact_lines = exact_lines or {}
    used_exact = set()
    findings, files = [], 0
    for p, rel in gate_common.scoped_files(root, skip_dirs):
        if p.suffix.lower() in SKIP_SUFFIX:
            continue
        if any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(p.name, g) for g in allow_globs):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        files += 1
        for lineno, line in enumerate(text.splitlines(), 1):
            exact_key = ((current_repository or "").casefold(), rel, lineno)
            expected = exact_lines.get(exact_key)
            if expected is not None and hashlib.sha256(line.encode("utf-8")).hexdigest() == expected:
                used_exact.add(exact_key)
                continue
            # annotated markers
            for m in ANNOT_RE.finditer(line):
                kind = m.group(1)
                fields = parse_fields(m.group(2))
                missing = [f for f in MARKERS[kind]["required"] if not fields.get(f)]
                if missing:
                    findings.append({
                        "file": rel, "line": lineno, "kind": kind,
                        "problem": f"annotation missing {missing}", "text": line.strip()[:100],
                    })
                    continue
                if kind == "DEFERRED":
                    try:
                        rb = dt.date.fromisoformat(fields["review"])
                    except ValueError:
                        findings.append({
                            "file": rel, "line": lineno, "kind": kind,
                            "problem": f"review date unparseable: {fields['review']!r}",
                            "text": line.strip()[:100]})
                        continue
                    if rb < dt.date.today():
                        findings.append({
                            "file": rel, "line": lineno, "kind": kind,
                            "problem": f"deferral expired {rb} — re-decide or remove",
                            "text": line.strip()[:100]})
            # bare markers with no annotation on the line
            if BARE_RE.search(line) and not ANNOT_RE.search(line):
                # PRECISION, not weakening: `raise NotImplementedError` as the body of
                # an `@abc.abstractmethod` is not deferred work. It is unreachable —
                # the ABC machinery refuses to instantiate the class — and it is the
                # canonical Python body for a method that must be overridden. Flagging
                # it does not surface a gap; it pressures the author to delete the
                # guard, at which point an unimplemented abstract method silently
                # returns None, which is strictly worse than the raise. The gate
                # governs markers that look like a finished decision; an abstract
                # method's body is the opposite of that. A bare raise NOT under
                # @abstractmethod is still a finding — proved by negative control.
                if re.search(r"\bNotImplementedError\b", line):
                    # Walk back through the enclosing function body to its def
                    # line, then keep walking through the decorator stack above
                    # that def (decorators come BEFORE `def`). Stop at the first
                    # non-decorator, non-comment, non-blank line so a decorator
                    # on an earlier function cannot exempt this one — proved by
                    # negative control: a plain 5-line window did exactly that.
                    prev = text.splitlines()[:lineno - 1]
                    body = []
                    seen_def = False
                    for t in reversed(prev):
                        body.append(t)
                        if re.match(r"\s*(def|class|async def)\b", t):
                            seen_def = True
                            continue
                        if seen_def:
                            if re.match(r"\s*@", t) or not t.strip():
                                continue
                            break
                    if any(re.search(r"@(abc\.)?abstractmethod\b", t) for t in body):
                        continue
                findings.append({
                    "file": rel, "line": lineno, "kind": "bare",
                    "problem": "marker with no evidence annotation",
                    "text": line.strip()[:100],
                })
    for repository, rel, lineno in sorted(set(exact_lines) - used_exact):
        findings.append({
            "file": rel, "line": lineno, "kind": "allowlist",
            "problem": "exact-line exemption is stale or repository identity did not match",
            "text": "<configured exact-line exemption>",
        })
    return findings, files


def _finish(code: int, root: Path, files: int, surfaces: str,
            json_mode: bool) -> int:
    """The uniform gate report (gate-report-01..03), verdict preserved.

    This gate had no `gate-report:` line, so the fleet's uniform reader could
    not see the suite gate that guards every mock/stub/deferral. The report
    keeps the exit contract (2 is usage and passes through unreported) and the
    `--json` contract: the machine document owns stdout, so the report goes to
    stderr in that mode rather than corrupting the JSON.
    """
    try:
        import gate_report  # noqa: PLC0415  (scripts/ is the sibling root)
    except ImportError:
        print("gate-report: unavailable - the verdict stands without the report",
              file=sys.stderr)
        return code
    with contextlib.redirect_stdout(sys.stderr if json_mode else sys.stdout):
        return gate_report.finish(
            "evidence-claim", code, root=root,
            standard=["scripts/evidence_claim_check.py"],
            surfaces=surfaces, checked=files if files else None)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--allow", type=Path, default=None,
                   help="declared path-glob and repository/path/line/fingerprint exemptions")
    p.add_argument("--repository-id", help="OWNER/REPO identity for exact-line exemptions")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    if not args.root.exists():
        print(f"FATAL: root not found: {args.root}", file=sys.stderr)
        return EXIT_USAGE

    try:
        allow_globs, exact_lines = load_allow(args.allow)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"FATAL: invalid evidence-claim allowlist: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if args.repository_id and not REPOSITORY_RE.fullmatch(args.repository_id):
        print("FATAL: repository identity must be OWNER/REPO", file=sys.stderr)
        return EXIT_USAGE
    current_repository = None
    if exact_lines:
        current_repository = args.repository_id or repository_id(args.root)
    findings, files = scan(args.root, allow_globs, exact_lines, current_repository)

    if files == 0:
        print("FATAL: no files scanned — refusing a vacuous pass", file=sys.stderr)
        return _finish(EXIT_EMPTY, args.root, files,
                       "no files scanned - a vacuous pass refused", args.json)

    if args.json:
        print(json.dumps({"files": files, "findings": len(findings),
                          "detail": findings}, indent=1))
    else:
        by_kind = {}
        for f in findings:
            by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
        summary = ", ".join(f"{k}={v}" for k, v in sorted(by_kind.items())) or "none"
        print(f"files scanned: {files} | unevidenced markers: {len(findings)} ({summary})")
        for f in findings[:40]:
            print(f"  {f['file']}:{f['line']}  [{f['kind']}] {f['problem']}")
            print(f"      {f['text']}")
        if len(findings) > 40:
            print(f"  ... and {len(findings) - 40} more")

    if findings:
        print("\nFAIL: mock/stub/deferred work must carry a followable reference. "
              "Use DEFERRED(owner=,reason=,review=), MOCK(src=,why=), or STUB(issue=,why=).",
              file=sys.stderr)
        return _finish(EXIT_VIOLATION, args.root, files,
                       f"{len(findings)} unevidenced marker(s) over {files} file(s)",
                       args.json)
    # --json must emit a parsable document and nothing else: a trailing human
    # line makes `json.loads(stdout)` fail on the clean path only, which is the
    # worst place for machine output to break.
    if not args.json:
        print("OK: every mock/stub/deferred marker carries evidence")
    return _finish(EXIT_OK, args.root, files,
                   f"{files} file(s) scanned; every mock/stub/deferred marker carries evidence",
                   args.json)


if __name__ == "__main__":
    sys.exit(main())

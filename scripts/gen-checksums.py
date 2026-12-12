#!/usr/bin/env python3
# spec: fw-ci-05, fw-ci-06, fw-ci-07, fw-ci-09
"""gen-checksums.py — release-artifact checksums with a verify mode (R12).

Generates sha256 checksums for every shipped script (the gate surface a
consumer actually executes) and verifies them. The release process is:
generate at tag time, commit the manifest, verify in CI or on install.

Verify mode recomputes and compares — it does not trust the manifest's own
digest lines. Exit: 0 verified / 1 mismatch or missing / 2 usage.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

MANIFEST = "CHECKSUMS.sha256"
EXIT_OK, EXIT_MISMATCH, EXIT_USAGE = 0, 1, 2


def tracked_scripts(repo: Path) -> list[str]:
    r = subprocess.run(["git", "ls-files", "-z", "--", "scripts/", "hub/"], cwd=str(repo),
                       capture_output=True)
    if r.returncode != 0:
        print(f"gen-checksums: git ls-files failed: {r.stderr}", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    raw_paths = r.stdout.split(b"\0")
    if raw_paths[-1] != b"":
        print("gen-checksums: FAIL - git ls-files returned an unterminated path record",
              file=sys.stderr)
        sys.exit(EXIT_USAGE)
    files = []
    seen = set()
    for raw in raw_paths[:-1]:
        if not raw:
            continue
        name = raw.rsplit(b"/", 1)[-1]
        if not (raw.endswith((b".py", b".mjs", b".sh")) or b"/" not in raw and b"." in name):
            continue
        try:
            rel = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            print(f"gen-checksums: FAIL - supported script path is not UTF-8: {raw!r}",
                  file=sys.stderr)
            sys.exit(EXIT_USAGE)
        # The verifier uses str.splitlines() for the manifest format, so reject
        # every separator it recognizes, not just CR and LF.
        line_separators = "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029"
        if any(ch in rel for ch in line_separators) or "\\" in rel:
            print(f"gen-checksums: FAIL - supported script path cannot be represented in manifest: {rel!r}",
                  file=sys.stderr)
            sys.exit(EXIT_USAGE)
        if raw in seen:
            print(f"gen-checksums: FAIL - duplicate supported path in Git index (unmerged index): {rel!r}",
                  file=sys.stderr)
            sys.exit(EXIT_USAGE)
        seen.add(raw)
        files.append(rel)
    return sorted(files)


def digest(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def _digest_available(repo: Path, files: list[str]) -> tuple[dict[str, str], list[tuple[str, str]]]:
    """Digest each tracked path; return (digests, [(rel, why_it_is_absent)]).

    A tracked path that is not on disk is a NAMED failure, never a traceback
    (the 2026-12-13 consumer report: RADCA's verify run died with
    ``FileNotFoundError`` from this loop when a manifest-listed file had been
    deleted). ``git ls-files`` reads the INDEX, so a file removed from the
    working tree — or staged-as-deleted — still arrives here; the honest
    answer is "this manifest names a script that is not in the tree", which
    is exactly the drift the manifest is supposed to detect.
    """
    current: dict[str, str] = {}
    absent: list[tuple[str, str]] = []
    for rel in files:
        try:
            current[rel] = digest(repo / rel)
        except FileNotFoundError:
            absent.append((rel, "tracked and manifest-listed but absent from"
                                " the working tree (deleted, or staged as deleted)"))
        except OSError as exc:
            absent.append((rel, f"cannot be read ({exc.__class__.__name__}: {exc})"))
    return current, absent


def main() -> int:
    ap = argparse.ArgumentParser(prog="gen-checksums",
                                 description="generate/verify release checksums")
    ap.add_argument("mode", choices=["generate", "verify"])
    ap.add_argument("--repo", default=".")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    out = repo / MANIFEST

    files = tracked_scripts(repo)
    if not files:
        print("gen-checksums: FAIL — no tracked scripts found", file=sys.stderr)
        return EXIT_MISMATCH

    if args.mode == "generate":
        current, absent = _digest_available(repo, files)
        if absent:
            print(f"gen-checksums: FAIL — {len(absent)} tracked script(s) cannot "
                  f"be digested, so the manifest would ship a hole:", file=sys.stderr)
            for rel, why in absent:
                print(f"  {rel}: {why}", file=sys.stderr)
            return EXIT_MISMATCH
        lines = [
            f"# DevGate release checksums — generated "
            f"{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
            "# Verify before use: python3 scripts/gen-checksums.py verify",
        ]
        for rel in files:
            lines.append(f"{current[rel]}  {rel}")
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"gen-checksums: wrote {len(files)} checksums to {MANIFEST}")
        return EXIT_OK

    # verify
    if not out.exists():
        print(f"gen-checksums: FAIL — {MANIFEST} missing", file=sys.stderr)
        return EXIT_MISMATCH
    recorded = {}
    for line in out.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if (len(parts) != 2 or not parts[1].startswith(("scripts/", "hub/"))
                or re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]) is None):
            print(f"gen-checksums: FAIL — malformed manifest line: {line[:60]}",
                  file=sys.stderr)
            return EXIT_MISMATCH
        rel = parts[1].strip()
        if rel in recorded:
            print(f"gen-checksums: FAIL — duplicate manifest path: {rel}",
                  file=sys.stderr)
            return EXIT_MISMATCH
        recorded[rel] = parts[0].lower()
    current, absent = _digest_available(repo, files)
    absent_names = {rel for rel, _why in absent}

    problems = [f"{rel}: {why}" for rel, why in absent]
    for rel, want in recorded.items():
        if rel in absent_names:
            continue  # already reported, by name, above
        if rel not in current:
            problems.append(f"{rel}: in manifest but no longer tracked")
        elif current[rel] != want:
            problems.append(f"{rel}: DIGEST MISMATCH")
    for rel in current:
        if rel not in recorded:
            problems.append(f"{rel}: shipped script missing from manifest")

    if problems:
        print(f"gen-checksums: VERIFY FAIL — {len(problems)} problem(s):")
        for p in problems:
            print(f"  {p}")
        return EXIT_MISMATCH
    print(f"gen-checksums: VERIFY OK — {len(recorded)} checksums match")
    return EXIT_OK


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("checksums", main(), standard=[__file__]))

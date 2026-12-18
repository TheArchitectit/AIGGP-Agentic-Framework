#!/usr/bin/env python3
# spec: fw-corruption-01
"""Allowlist-scope controls for scripts/check_corruption.py (fw-corruption-01).

Split from tests/test_check_corruption.py (600-line test hard limit). Locks:
  * content corruption in an ALLOWLISTED file still FAILS;
  * a bare path row (the old whole-file scope) refuses to load;
  * whole_file requires a named generator;
  * a stale line disposition is reported, never exempt;
  * a row naming another repository is inert (fail closed);
  * a pinned digest rotation passes; an unpinned or non-digest flip fails;
  * an allowlisted rewrite is counted (fatal under --strict-mass-rewrite)
    unless every added line is line-pinned;
  * allowlisted paths still count toward BULK MUTATION;
  * a declared generated file (whole_file + generated_by) passes a rewrite,
    and its small digest rotation is exempt from flip judgement.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
SCRIPT = SCRIPTS / "check_corruption.py"
PYTHON = sys.executable
sys.path.insert(0, str(SCRIPTS))
import corruption_allow  # noqa: E402


def make_repo(tmp: Path, files: dict[str, bytes],
              allowlist: dict | None = None) -> None:
    subprocess.run(["git", "init", "-q", str(tmp)], check=True)
    subprocess.run(["git", "-C", str(tmp), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(tmp), "config", "user.name", "t"], check=True)
    gd = tmp / ".guardrails"
    gd.mkdir(exist_ok=True)
    (gd / "scope.json").write_text(
        json.dumps({"api_version": "devgate.scope/v1",
                    "skip_dirs": [".git", "node_modules"]}), encoding="utf-8")
    if allowlist is not None:
        (gd / "corruption-allowlist.json").write_text(
            json.dumps(allowlist), encoding="utf-8")
    for rel, data in files.items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    subprocess.run(["git", "-C", str(tmp), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmp), "commit", "-qm", "x"], check=True)


def run(tmp: Path, *args):
    return subprocess.run([PYTHON, str(SCRIPT), "--repo", str(tmp), *args],
                          capture_output=True, text=True)


def line_entry(path: str, lines: dict[int, str], **kwargs):
    """An AllowEntry pinning {line number: line text} for the test."""
    return corruption_allow.AllowEntry(
        path=path, reason="test fixture",
        line_sha256={n: corruption_allow.line_digest(t)
                     for n, t in lines.items()}, **kwargs)


def rewrite_diff(pairs, path="x.md"):
    out = [f"diff --git a/{path} b/{path}", f"--- a/{path}",
           f"+++ b/{path}", "@@ -1,50 +1,50 @@"]
    for old, new in pairs:
        out.append("-" + old)
        out.append("+" + new)
    return "\n".join(out) + "\n"


def _load_cc():
    import importlib.util
    spec = importlib.util.spec_from_file_location("cc", str(SCRIPT))
    cc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cc)
    return cc


class AllowlistContent(unittest.TestCase):
    def test_content_corruption_in_allowlisted_file_fails(self):
        """A line disposition scopes DIGEST ROTATIONS, never content damage.

        The old allowlist skipped the content scan for the whole path, so an
        allowlisted file could carry lossy decoding unnoticed.
        """
        with tempfile.TemporaryDirectory() as d:
            t = Path(d)
            corrupt = "x" + chr(0xFFFD) + "y\n"
            make_repo(t, {"fixtures/bad.txt": corrupt.encode()},
                      allowlist={"entries": [{
                          "path": "fixtures/bad.txt",
                          "line_sha256": [{
                              "line": 1,
                              "sha256": corruption_allow.line_digest(
                                  corrupt.rstrip("\n"))}],
                          "reason": "fixture line"}]})
            r = run(t)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("U+FFFD", r.stdout)

    def test_legacy_path_only_row_refuses_to_load(self):
        """A bare path row is the over-broad shape the schema replaces."""
        with tempfile.TemporaryDirectory() as d:
            t = Path(d)
            make_repo(t, {"a.md": b"x\n"},
                      allowlist={"entries": [
                          {"path": "a.md", "reason": "legacy"}]})
            r = run(t)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("line_sha256", r.stderr)

    def test_whole_file_without_generator_refuses_to_load(self):
        with tempfile.TemporaryDirectory() as d:
            t = Path(d)
            make_repo(t, {"a.md": b"x\n"},
                      allowlist={"entries": [{
                          "path": "a.md", "whole_file": True,
                          "reason": "claims generated"}]})
            r = run(t)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("generated_by", r.stderr)

    def test_stale_line_disposition_is_reported_not_exempt(self):
        with tempfile.TemporaryDirectory() as d:
            t = Path(d)
            make_repo(t, {"a.md": b"perfectly fine\n"},
                      allowlist={"entries": [{
                          "path": "a.md",
                          "line_sha256": [{"line": 1, "sha256": "0" * 64}],
                          "reason": "rotation"}]})
            r = run(t)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("stale disposition", r.stdout)

    def test_repository_identity_scopes_a_row(self):
        """A row naming another repository is inert (fail closed)."""
        with tempfile.TemporaryDirectory() as d:
            t = Path(d)
            make_repo(t, {"a.md": b"perfectly fine\n"},
                      allowlist={"entries": [{
                          "path": "a.md",
                          "repository": "Other/repo",
                          "line_sha256": [{"line": 1, "sha256": "0" * 64}],
                          "reason": "rotation"}]})
            cc = _load_cc()
            with patch.dict(os.environ,
                            {"GITHUB_REPOSITORY": "Org/repo"}, clear=False):
                self.assertEqual(cc.load_allowlist(t), {})
            with patch.dict(os.environ,
                            {"GITHUB_REPOSITORY": "Other/repo"}, clear=False):
                self.assertIn("a.md", cc.load_allowlist(t))


class AllowlistDiff(unittest.TestCase):
    def test_pinned_digest_rotation_passes(self):
        """A line disposition permits exactly the pinned digest rotation."""
        cc = _load_cc()
        path = ".guardrails/openspec-proof-ledger.json"
        old = '  "sha256": "' + "a" * 64 + '"'
        new = '  "sha256": "' + "b" * 64 + '"'
        diff = rewrite_diff([(old, new)], path=path)
        allow = {path: line_entry(path, {1: new})}
        self.assertEqual(cc.scan_diff(diff, allow, 30), 0)

    def test_unpinned_digest_rotation_fails(self):
        """The pin is exact: a different digest covers nothing."""
        cc = _load_cc()
        path = ".guardrails/openspec-proof-ledger.json"
        old = '  "sha256": "' + "a" * 64 + '"'
        new = '  "sha256": "' + "b" * 64 + '"'
        diff = rewrite_diff([(old, new)], path=path)
        other = '  "sha256": "' + "c" * 64 + '"'
        allow = {path: line_entry(path, {1: other})}
        self.assertEqual(cc.scan_diff(diff, allow, 30), 1)

    def test_non_digest_flip_in_allowlisted_file_fails(self):
        """A disposition can never launder a prose/structural edit."""
        cc = _load_cc()
        path = ".guardrails/openspec-proof-ledger.json"
        old = "alpha bravo charlie delta echo foxtrot golf"
        new = "qwerty uiopas dfghjkl zxcvbnm nm,./ poiuyt"
        diff = rewrite_diff([(old, new)], path=path)
        # Even a pin of THIS line's exact bytes is inert: the line carries no
        # 64-hex digest, so it is not a rotation disposition.
        allow = {path: line_entry(path, {1: new})}
        self.assertEqual(cc.scan_diff(diff, allow, 30), 1)

    def test_allowlisted_rewrite_is_counted_and_strict_fails(self):
        """The old path skip hid a rewrite; now it is judged like any file."""
        cc = _load_cc()
        path = ".guardrails/openspec-proof-ledger.json"
        pairs = [(f'sha line {i} ' + "a" * 64,
                  f'sha line {i} ' + "b" * 64) for i in range(12)]
        diff = rewrite_diff(pairs, path=path)
        allow = {path: line_entry(path, {1: pairs[0][1]})}
        self.assertEqual(cc.scan_diff(diff, allow, 30), 0)  # warning by default
        out = io.StringIO()
        with redirect_stdout(out):
            verdict = cc.scan_diff(diff, allow, 30, strict_mass_rewrite=True)
        self.assertEqual(verdict, 1, out.getvalue())
        self.assertIn("MASS REWRITE", out.getvalue())

    def test_fully_line_pinned_rewrite_passes_strict(self):
        """Every added line pinned => the writer declared the whole image."""
        cc = _load_cc()
        path = ".guardrails/openspec-proof-ledger.json"
        pairs = [(f'sha line {i} ' + "a" * 64,
                  f'sha line {i} ' + "b" * 64) for i in range(12)]
        diff = rewrite_diff(pairs, path=path)
        allow = {path: line_entry(path, {i + 1: new
                                         for i, (_old, new) in enumerate(pairs)})}
        out = io.StringIO()
        with redirect_stdout(out):
            verdict = cc.scan_diff(diff, allow, 30, strict_mass_rewrite=True)
        self.assertEqual(verdict, 0, out.getvalue())
        self.assertIn("fully line-pinned rewrite", out.getvalue())

    def test_allowlisted_paths_still_count_toward_bulk_mutation(self):
        """Eleven allowlisted rewrites are still the ransomware shape."""
        cc = _load_cc()
        parts = []
        allow = {}
        for f in range(11):
            path = f".guardrails/generated-{f}.json"
            pairs = [(f'sha line {i} ' + "a" * 64,
                      f'sha line {i} ' + "b" * 64) for i in range(12)]
            parts.append(rewrite_diff(pairs, path=path))
            allow[path] = line_entry(path, {1: pairs[0][1]})
        out = io.StringIO()
        with redirect_stdout(out):
            verdict = cc.scan_diff("".join(parts), allow, 30)
        self.assertEqual(verdict, 1, out.getvalue())
        self.assertIn("BULK MUTATION", out.getvalue())

    def test_declared_generated_file_rewrite_passes(self):
        """whole_file scope is the declared-generator escape hatch."""
        cc = _load_cc()
        path = ".guardrails/generated.json"
        pairs = [(f'sha line {i} ' + "a" * 64,
                  f'sha line {i} ' + "b" * 64) for i in range(12)]
        diff = rewrite_diff(pairs, path=path)
        allow = {path: corruption_allow.AllowEntry(
            path=path, reason="generated", whole_file=True,
            generated_by="scripts/generate.py --write")}
        out = io.StringIO()
        with redirect_stdout(out):
            verdict = cc.scan_diff(diff, allow, 30, strict_mass_rewrite=True)
        self.assertEqual(verdict, 0, out.getvalue())
        self.assertIn("generated-file rewrite", out.getvalue())

    def test_declared_generated_file_small_digest_rotation_passes(self):
        """A generated file's single rotated digest is not a substitution flip.

        whole_file was honoured only by the mass-rewrite rule, so a generator
        run that changed fewer than eight lines left its digest rotation judged
        as corruption (the v1.9.11 landing's three-line ledger diff).
        """
        cc = _load_cc()
        path = ".guardrails/generated.json"
        diff = rewrite_diff([('"sha256": "' + "a" * 64 + '"',
                              '"sha256": "' + "b" * 64 + '"')], path=path)
        allow = {path: corruption_allow.AllowEntry(
            path=path, reason="generated", whole_file=True,
            generated_by="scripts/generate.py --write")}
        out = io.StringIO()
        with redirect_stdout(out):
            verdict = cc.scan_diff(diff, allow, 30)
        self.assertEqual(verdict, 0, out.getvalue())
        self.assertIn("generated-file hunk(s) exempt", out.getvalue())

    def test_small_digest_rotation_without_disposition_still_fails(self):
        """The same rotation with no disposition stays a blocking flip."""
        cc = _load_cc()
        path = ".guardrails/generated.json"
        diff = rewrite_diff([('"sha256": "' + "a" * 64 + '"',
                              '"sha256": "' + "b" * 64 + '"')], path=path)
        out = io.StringIO()
        with redirect_stdout(out):
            verdict = cc.scan_diff(diff, {}, 30)
        self.assertEqual(verdict, 1, out.getvalue())
        self.assertIn("substitution flip", out.getvalue())


if __name__ == "__main__":
    unittest.main()

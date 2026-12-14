#!/usr/bin/env python3
"""Shared disposable-consumer fixture for the historical `open` seal tests.

Not a test module (no test_ functions): both behavioral suites import it so
the consumer tree is built one way. The default shape is the SUBMODULE layout:
`<project>/.devgate/` carries the framework baseline and the scripts (symlink),
`<project>/.guardrails/` carries the project overlay and the seal.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"

import gate_overlay  # noqa: E402
import legacy_status  # noqa: E402
from failure_registry_check import check  # noqa: E402
from regression_diff import (  # noqa: E402
    check_added_against_registry, compile_registry_patterns,
)

REGISTRY_REL = ".guardrails/failure-registry.jsonl"
SEAL_REL = ".guardrails/legacy-status-seal.json"
LEGACY_PATTERN = r"legacy_open_helper\("
REVIEWED = "reviewed 2026-11-02"
ADDED = [("src/legacy.py", 7, "    legacy_open_helper(user_input)")]
GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
}


# --- fixtures ---------------------------------------------------------------

def _entry(failure_id: str, status: str = "resolved", *,
           fix_commit: str = "pending", affected: list[str] | None = None,
           pattern: str = LEGACY_PATTERN) -> dict:
    """A full registry row. The paths name files the disposable tree really
    carries (Consumer.build creates them), so the hygiene gate's path check
    stays clean and a failure in these tests is about STATUS, not paths."""
    return {
        "failure_id": failure_id,
        "timestamp": "2026-11-02T00:00:00Z",
        "category": "runtime", "severity": "high",
        "error_message": "the legacy failure", "root_cause": "an old tool",
        "affected_files": affected if affected is not None else ["src/legacy.py"],
        "fix_commit": fix_commit,
        "regression_pattern": pattern,
        "prevention_rule": "the helper must not come back",
        "status": status,
    }


def _line(entry: dict) -> str:
    """The raw registry line, newline included — exactly what the seal binds."""
    return json.dumps(entry) + "\n"


def _digest(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _row(entry: dict, line: str, reason: str = REVIEWED) -> dict:
    return {"failure_id": entry["failure_id"],
            "line_sha256": legacy_status.line_sha256(line), "reason": reason}


class Consumer:
    """A disposable consumer: a `.devgate/` submodule inside a project tree,
    plus the project's overlay and its legacy-status seal."""

    def __init__(self, root: Path):
        self.root = root
        self.dg = root / ".devgate"
        self.proj = root

    @classmethod
    def build(cls, *, baseline: list[dict] | None = None,
              overlay: list[dict] | None = None,
              submodule: bool = True) -> "Consumer":
        """A disposable consumer.

        The default is the SUBMODULE layout a real consumer has:
        ``<project>/.devgate/`` holds the framework baseline (scripts resolved
        by symlink, registry copied so fixtures never write the live tree) and
        ``<project>/.guardrails/`` holds the project's overlay + seal.
        """
        # Keep the directory alive only as long as its owning fixture.
        scratch = tempfile.TemporaryDirectory(prefix="dg-legacy-")
        c = cls(Path(scratch.name))
        c._scratch = scratch
        for tree in {c.proj, c.dg}:
            (tree / ".guardrails").mkdir(parents=True, exist_ok=True)
        (c.dg / ".guardrails" / "scope.json").write_bytes(
            (REPO / ".guardrails" / "scope.json").read_bytes())
        import shutil
        shutil.copytree(REPO / ".guardrails" / "prevention-rules",
                        c.dg / ".guardrails" / "prevention-rules",
                        dirs_exist_ok=True)
        for entry in (baseline or []) + (overlay or []):
            for rel in entry.get("affected_files") or []:
                for tree in {c.proj, c.dg}:
                    target = tree / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text("# fixture tree\n", encoding="utf-8")
        (c.dg / REGISTRY_REL).write_text(
            "".join(_line(e) for e in baseline or []), encoding="utf-8")
        c.write_overlay(overlay or [])
        c.arm_cli()
        return c

    def arm_cli(self) -> None:
        """Resolve the framework scripts inside the consumer's `.devgate/`.

        A symlink stands in for the submodule checkout; the CLI then resolves
        its project root by its own layout (root-anchor-01) to this consumer.
        """
        link = self.proj / ".devgate"
        if link.is_symlink():
            return
        scripts = self.dg / "scripts"
        if scripts.is_symlink():
            return
        try:
            if scripts.exists():
                scripts.unlink()
            if link.exists():
                link.unlink()
            link.symlink_to(self.proj, target_is_directory=True)
        except OSError:  # pragma: no cover - a filesystem without symlinks
            import shutil
            if scripts.exists():
                shutil.rmtree(scripts)
            shutil.copytree(REPO / "scripts", scripts)

    # -- tree ---------------------------------------------------------------
    @property
    def overlay(self) -> Path:
        return self.proj / REGISTRY_REL

    def write_overlay(self, entries: list[dict]) -> None:
        self.overlay.write_text("".join(_line(e) for e in entries), encoding="utf-8")

    def raw_lines(self) -> dict[str, str]:
        lines: dict[str, str] = {}
        for raw in self.overlay.read_text(encoding="utf-8").splitlines(keepends=True):
            if raw.strip():
                fid = json.loads(raw).get("failure_id")
                if fid:
                    lines[fid] = raw
        return lines

    def overlay_ids(self) -> set[str]:
        return set(self.raw_lines())

    def seal_manifest(self, rows: list[dict], *,
                      schema: str = legacy_status.SEAL_API_VERSION,
                      registry: str = REGISTRY_REL) -> Path:
        (self.proj / SEAL_REL).write_text(
            json.dumps({"schema": schema, "registry": registry, "rows": rows},
                       indent=1) + "\n", encoding="utf-8")
        return self.proj / SEAL_REL

    def read_manifest(self) -> dict:
        return json.loads((self.proj / SEAL_REL).read_text(encoding="utf-8"))

    def write_manifest(self, doc: dict) -> None:
        (self.proj / SEAL_REL).write_text(
            json.dumps(doc, indent=1) + "\n", encoding="utf-8")

    def seal(self, entries: list[dict]) -> None:
        """Seal these overlay rows and bind them to the committed source.

        Provenance is part of the contract (base-open-02), so a fixture seal is
        not a valid seal until the rows are committed and the seal names that
        commit — every consumer test therefore exercises the real arming path.
        """
        lines = self.raw_lines()
        self.seal_manifest([_row(e, lines[e["failure_id"]]) for e in entries])
        self.pin_provenance()

    def evaluate(self) -> dict:
        return legacy_status.evaluate(self.proj, overlay_ids=self.overlay_ids())

    # -- the seal's provenance (base-open-02) -------------------------------
    def git_init(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.proj)], env=GIT_ENV,
                       check=True)

    def commit(self, message: str) -> str:
        for rel in (REGISTRY_REL, SEAL_REL):
            if (self.proj / rel).is_file():
                subprocess.run(["git", "-C", str(self.proj), "add", rel],
                               env=GIT_ENV, check=True)
        subprocess.run(["git", "-C", str(self.proj), "commit", "-q",
                        "--allow-empty", "-m", message],
                       env=GIT_ENV, check=True)
        return subprocess.run(["git", "-C", str(self.proj), "rev-parse", "HEAD"],
                              capture_output=True, text=True, env=GIT_ENV,
                              check=True).stdout.strip()

    def pin_provenance(self) -> str:
        """The seal's reviewed-source binding, built the way a consumer builds
        it: commit the rows first, then bind their bytes at that commit.

        Commit N carries the legacy rows; commit N+1 carries the seal. The seal
        names commit N, a strict prior ancestor of HEAD, so it cannot have been
        written in the commit that introduced the row.
        """
        if not (self.proj / ".git").exists():
            self.git_init()
        base = self.commit("legacy rows")
        blob = subprocess.run(["git", "-C", str(self.proj), "show",
                               f"{base}:{REGISTRY_REL}"],
                              capture_output=True, check=True).stdout
        doc = self.read_manifest()
        for row in doc["rows"]:
            row["base_commit"] = base
            row["blob_sha256"] = _digest(blob.decode("utf-8", "replace"))
        self.write_manifest(doc)
        return self.commit("legacy-status seal")

    # -- the consumers under test -------------------------------------------
    def hygiene(self, scope: dict | None = None):
        return check(registry_path=None, devgate_root=self.dg,
                     project_root=self.proj, scope=scope)

    def merged(self, **kw):
        """The merged read, with the seal resolution collected in `legacy`."""
        original_root = gate_overlay.devgate_root
        gate_overlay.devgate_root = lambda: self.dg
        legacy: dict = {}
        try:
            entries, owner = gate_overlay.resolve_registry(
                self.proj, legacy_out=legacy, **kw)
        finally:
            gate_overlay.devgate_root = original_root
        return entries, owner, legacy

    def enforced(self, added: list[tuple[str, int, str]]):
        """The pattern channel: merged read -> compile -> match ADDED lines."""
        entries, _owner, _legacy = self.merged(statuses=("active", "resolved"))
        compiled, warnings = compile_registry_patterns(entries)
        return check_added_against_registry(added, compiled), warnings




def entry(failure_id: str, status: str = "resolved", *,
          fix_commit: str = "pending", affected: list[str] | None = None,
          pattern: str = "legacy_open_helper\\(") -> dict:
    return _entry(failure_id, status, fix_commit=fix_commit, affected=affected,
                  pattern=pattern)


def line(entry_: dict) -> str:
    return _line(entry_)


def row(entry_: dict, line_: str, reason: str = "reviewed 2026-11-02") -> dict:
    return _row(entry_, line_, reason)


def digest(text: str) -> str:
    return _digest(text)

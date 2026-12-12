#!/usr/bin/env python3
# // spec: fw-scope-01, fw-scope-02
"""scope_walk.py — the scope contract's operations, in their own module.

Split out of ``gate_common.py`` when the scoped walk landed (fw-scope-02):
that file was already at 493 lines (over the 300-line soft limit) and the
scope contract deserved its own home anyway. What lives here is everything the
declarative data implies: which directories are out of scope
(``.guardrails/scope.json`` ``skip_dirs``), which roots the size gate walks
(``source_dirs`` / ``extra_source_dirs`` / per-file ``size_overrides``), the
pruning walk that never enters a skipped directory, and the repository-supplied
path containment rule (coh-sec-01).

``gate_common`` re-exports every public name here, so the documented surface is
unchanged: ``gate_common.load_skip_dirs`` / ``load_skip_dirs_at`` /
``scoped_files`` / ``load_source_dirs`` / ``load_size_overrides`` /
``contained_path``.

Stdlib only, and no import from ``gate_common`` (the two modules must not
import each other): the checkout root is computed locally, and the layout
contract comes straight from ``scripts/lib/project_root.py``.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

_LIB = Path(__file__).resolve().parent
if str(_LIB) not in sys.path:
    sys.path.insert(0, str(_LIB))
from project_root import project_root_for  # noqa: E402  # guardrails-allow PREVENT-024: shared root-contract module in this same scripts/lib directory, not an external package

_SCOPE = Path(".guardrails") / "scope.json"


def devgate_root() -> Path:
    """The checkout that contains this ``scripts/lib/`` folder."""
    return Path(__file__).resolve().parents[2]


def project_root(devgate_root_: Path | str | None = None) -> Path:
    """Layout-contract project root (the same rule as gate_common.project_root).

    Submodule layout (``<project>/.devgate/``) -> the project; a standalone
    checkout -> the checkout itself. ``DEVGATE_PROJECT_ROOT`` overrides, the
    same variable games, CI and the fixture suites already use.
    """
    env = os.environ.get("DEVGATE_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    return project_root_for(Path(devgate_root_) if devgate_root_ else devgate_root())


def _load_scope(devgate_root_: Path | str | None = None) -> tuple[dict, Path]:
    """Read the winning ``.guardrails/scope.json`` (project overlay first).

    Returns ``(data, path)``. Missing/invalid contract raises — a gate that
    silently scans the wrong tree is worse than one that refuses to run.
    """
    dg = Path(devgate_root_) if devgate_root_ else devgate_root()
    for candidate in (project_root(dg) / _SCOPE, dg / _SCOPE):
        if candidate.exists():
            data = json.loads(candidate.read_text(encoding="utf-8"))
            return data, candidate
    raise FileNotFoundError(
        "scope contract missing: .guardrails/scope.json (project root or .devgate/)"
    )


def load_skip_dirs(devgate_root_: Path | str | None = None) -> frozenset[str]:
    """Canonical SKIP_DIRS from ``.guardrails/scope.json`` (fw-scope-01).

    Project overlay wins over the submodule baseline so a consumer extends
    scope without editing DevGate. Missing/invalid contract raises — a gate
    that silently scans the wrong tree is worse than one that refuses to run.
    """
    data, path = _load_scope(devgate_root_)
    dirs = data.get("skip_dirs")
    if not isinstance(dirs, list):
        raise ValueError(f"{path}: skip_dirs must be a list")
    return frozenset(str(d) for d in dirs)


# Size-gate walk roots. Historical gap (2026-10-11): `web` and `infra` were
# absent, so web/render3d.js (1470) and web/index.html (685) sat past SRC_HARD
# while the walk never entered web/ — the FAIL-f6228dda shape again, one
# directory short. Frontend/infra roots are listed explicitly so a consumer
# does not have to know the contract to get sized.
DEFAULT_SOURCE_DIR_CANDIDATES: tuple[str, ...] = (
    "src", "lib", "app", "extensions", "scripts", "internal", "pkg", "cmd",
    "game", "router", "agents", "common", "tools", "migrations", "openspec",
    "hub", "go", "tests", "test",
    "web", "www", "public", "static", "client", "frontend", "backend", "server",
    "api", "infra", "components", "pages", "modules", "packages", "apps",
    "include", "bin", "examples", "utils", "services", "core", "shared",
)


def contained_path(root: Path | str, rel: str) -> tuple[Path | None, str | None]:
    """Contain a repository-supplied relative path under ``root`` (coh-sec-01).

    Returns ``(resolved_path, None)`` when the path may be read, or
    ``(None, reason)`` when it may not. It never opens the target: the check
    is on the *name*, so a rejected path cannot leak content, length, or
    existence. The reason always names the offending path.

    Rejected, in this order: absolute paths (including ``~`` and drive
    letters), paths with an embedded NUL, and paths containing an empty,
    ``.`` or ``..`` segment — ``inside/../../x`` starts with a legal segment,
    so a startswith check would miss it. The surviving path is resolved and
    confirmed to stay under the resolved root, which is what catches a
    symlink (file or directory) pointing outside the tree.

    Missing files are NOT a containment error: the answer is "may this be
    read", not "does it exist", so each caller keeps its own missing-file
    path (stale join entry, unlocked template, missing affected file).

    Deliberately duplicated with ``hub/coherence/manifest.py:check_safe``:
    the shipped service must not import dev-gate scripts, and routing the
    service through ``scripts/`` would make the tooling a runtime dependency.
    Both copies are covered by tests (tests/test_gate_containment.py,
    tests/test_hub_coherence_containment.py) — the duplication is pinned, not
    assumed.
    """
    if not isinstance(rel, str) or not rel:
        return None, f"path is not a non-empty string: {rel!r}"
    if "\x00" in rel:
        return None, f"embedded NUL in path: {rel!r}"
    if rel.startswith("/") or rel.startswith("~") or Path(rel).is_absolute():
        return None, f"absolute path not allowed: {rel!r}"
    parts = rel.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None, f"path traversal or empty segment: {rel!r}"
    base = Path(root).resolve()
    try:
        resolved = (base / rel).resolve()
    except (OSError, ValueError):
        return None, f"path cannot be resolved: {rel!r}"
    if resolved != base and base not in resolved.parents:
        return None, f"path escapes root: {rel!r}"
    return resolved, None


def _check_walk_root(root: Path, name: str, scope_path: Path,
                     field: str) -> Path:
    """Contain a declared walk root (coh-sec-01).

    ``source_dirs``/``extra_source_dirs`` come from ``.guardrails/scope.json``
    — repository-supplied input. A walk root of ``../elsewhere`` would make the
    size gate enumerate a tree it does not own (the file *contents* are skipped
    by the relative-path guard downstream, but the listing is not). ``.`` is
    the repository root itself and is allowed.
    """
    if name == ".":
        return Path(root)
    p, err = contained_path(root, name)
    if err:
        raise ValueError(f"{scope_path}: {field} entry refused: {err}")
    return p


def load_source_dirs(devgate_root_: Path | str | None = None) -> list[str]:
    """Source directories the size gate walks (fw-scope-01).

    Candidates that exist under the project root, then scope.json
    ``extra_source_dirs`` (overlay extension), then ``source_dirs`` (explicit
    replacement). Falls back to ``["."]`` when nothing matches. Submodule
    checkouts (a directory containing ``.git``) are never first-party scope.
    """
    data, _path = _load_scope(devgate_root_)
    root = project_root(devgate_root_)
    skip = {str(d) for d in data.get("skip_dirs", [])}

    explicit = data.get("source_dirs")
    if explicit is not None:
        if not isinstance(explicit, list):
            raise ValueError(f"{_path}: source_dirs must be a list")
        for d in explicit:
            _check_walk_root(root, str(d), _path, "source_dirs")
        return [str(d) for d in explicit] or ["."]

    found: list[str] = []
    for candidate in DEFAULT_SOURCE_DIR_CANDIDATES:
        p = root / candidate
        if p.is_dir() and (p / ".git").exists() is False:
            found.append(candidate)

    extra = data.get("extra_source_dirs")
    if extra is not None:
        if not isinstance(extra, list):
            raise ValueError(f"{_path}: extra_source_dirs must be a list")
        for d in extra:
            name = str(d)
            walk_root = _check_walk_root(root, name, _path, "extra_source_dirs")
            if name not in found and name not in skip and walk_root.is_dir():
                found.append(name)

    return found or ["."]


def load_size_overrides(devgate_root_: Path | str | None = None) -> dict[str, dict]:
    """Per-file size-limit overrides from ``.guardrails/scope.json``.

    Shape: ``{"web/render3d.js": {"hard": 1600, "soft": 800, "reason": "..."}}``.
    ``reason`` is required and must be non-empty — the same contract as
    ``guardrails-allow`` (FAIL-9231181d). ``hard`` is required. Paths are
    posix repo-relative. Unknown keys are rejected so a typo cannot silently
    widen a limit.
    """
    data, path = _load_scope(devgate_root_)
    raw = data.get("size_overrides")
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: size_overrides must be an object")
    allowed = {"hard", "soft", "reason"}
    out: dict[str, dict] = {}
    for rel, spec in raw.items():
        if not isinstance(spec, dict):
            raise ValueError(f"{path}: size_overrides[{rel!r}] must be an object")
        unknown = set(spec) - allowed
        if unknown:
            raise ValueError(f"{path}: size_overrides[{rel!r}] unknown keys {sorted(unknown)}")
        reason = spec.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"{path}: size_overrides[{rel!r}] requires a non-empty reason")
        hard = spec.get("hard")
        if not isinstance(hard, int) or hard <= 0:
            raise ValueError(f"{path}: size_overrides[{rel!r}] requires a positive int hard")
        entry = {"hard": hard, "reason": reason.strip()}
        if "soft" in spec:
            soft = spec["soft"]
            if not isinstance(soft, int) or soft < 0:
                raise ValueError(f"{path}: size_overrides[{rel!r}] soft must be a non-negative int")
            entry["soft"] = soft
        out[str(rel).replace("\\", "/")] = entry
    return out


def load_skip_dirs_at(root: Path | str) -> frozenset[str]:
    """SKIP_DIRS for an EXPLICIT tree root (fw-scope-02).

    ``load_skip_dirs`` resolves the scope through the layout contract, which
    is right for a gate that scans its own project and wrong for a gate told
    ``--root <elsewhere>`` (a fixture, a sibling tree, a verification run).
    This resolves against the root it was actually pointed at:

      1. ``<root>/.guardrails/scope.json``    the tree's own declaration
      2. ``<devgate>/.guardrails/scope.json`` the shipped baseline
      3. raise — an undeclared tree is never scanned silently

    Step 2 is what keeps a fixture tree (no scope.json of its own) honest: it
    inherits the shipped baseline instead of scanning every byte beneath it.
    """
    root_p = Path(root)
    own = root_p / _SCOPE
    if own.is_file():
        data, path = json.loads(own.read_text(encoding="utf-8")), own
    else:
        shipped = devgate_root() / _SCOPE
        if not shipped.is_file():
            raise FileNotFoundError(
                f"scope contract missing: {own} and {shipped}")
        data, path = json.loads(shipped.read_text(encoding="utf-8")), shipped
    dirs = data.get("skip_dirs")
    if not isinstance(dirs, list):
        raise ValueError(f"{path}: skip_dirs must be a list")
    return frozenset(str(d) for d in dirs)


def scoped_files(root: Path | str, skip_dirs: frozenset[str] | set[str] | None = None,
                 accept=None):
    """Every first-party file beneath ``root``, skipping the scope contract
    (fw-scope-02), yielded as ``(path, repo-relative-posix)``.

    The walk PRUNES skipped directories instead of listing them and filtering
    afterwards. That is the whole point: a Rust repo's ``target/`` held 146,786
    files / 88 GB at 2026-12-13, and a gate that enumerated + hashed them spent
    2-10 minutes per run (38 s without). Pruning is also the correctness fix —
    a build artifact is not part of the tree a gate evaluated, so it must not
    reach the verdict or the subject commitment.

    Symlinked directories are never followed (a symlink out of the tree is not
    first-party scope), and an unreadable directory is skipped rather than
    ending the walk. Missing scope contract raises — see ``load_skip_dirs_at``.
    """
    root_p = Path(root)
    skip = (frozenset(skip_dirs) if skip_dirs is not None
            else load_skip_dirs_at(root_p))
    stack = [root_p]
    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        for entry in entries:
            name = entry.name
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                is_file = entry.is_file(follow_symlinks=False)
            except OSError:
                continue
            if is_dir:
                if name in skip or entry.is_symlink():
                    continue
                stack.append(Path(entry.path))
                continue
            if not is_file:
                continue
            path = Path(entry.path)
            rel = path.relative_to(root_p).as_posix()
            if accept is not None and not accept(rel, name):
                continue
            yield path, rel

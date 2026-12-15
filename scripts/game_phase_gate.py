#!/usr/bin/env python3
# spec: game-matrix-01, game-matrix-02, game-matrix-03
"""game_phase_gate.py — the manifest-driven phase gate (game-type-phase-matrix).

The gate reads the current game type and phase from the project manifest
(`game-manifest.json` — `type` and `phase`), requires every gate named by
that phase's matrix row PLUS all gates to its left (all prior rows), and
fails closed on a game type with no matrix row (game-matrix-03).

The release gate (game-matrix-02) reads the project's current phase from its
manifest: at the Release phase the contract is ALL gates green + the
<=500-line rule.

The reference matrix — Roguelike (Sword of Hope), per
scripts/game-framework-README.md:

| Phase      | Gates                                  |
|------------|----------------------------------------|
| Prototype  | per-screen smoke, determinism          |
| Pre-Alpha  | + button validation, demo-loop         |
| Alpha      | + save round-trip, perf budget         |
| Beta       | + regression, input/focus, demo-loop clean |
| Release    | ALL gates green; <=500-line rule       |

Usage:
  scripts/game_phase_gate.py --manifest <root>/game-manifest.json
  scripts/game_phase_gate.py --manifest ... --game-version v1.2.0
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# spec: game-phase-report-01
NO_MANIFEST = "no game manifest supplied (--manifest) owner:framework-maintainer"
PHASE_ORDER = ("prototype", "pre-alpha", "alpha", "beta", "release")

# The reference matrix: game type -> phase -> the row (gates; the screens and
# systems the phase requires are carried for the consuming repo's own checks).
MATRIX: dict[str, dict[str, dict]] = {
    "roguelike": {
        "prototype": {
            "screens": ["core loop screen"],
            "systems": ["seeded RNG", "single run"],
            "gates": ["per-screen smoke", "determinism"],
        },
        "pre-alpha": {
            "screens": ["map", "battle"],
            "systems": ["procedural gen", "permadeath"],
            "gates": ["button validation", "demo-loop"],
        },
        "alpha": {
            "screens": ["shop", "meta-progression"],
            "systems": ["economy lock", "save/load"],
            "gates": ["save round-trip", "perf budget"],
        },
        "beta": {
            "screens": ["everything + codex/achievements"],
            "systems": ["content complete", "balance lock"],
            "gates": ["regression", "input/focus", "demo-loop clean"],
        },
        "release": {
            "screens": ["all live screens"],
            "systems": ["zero SCRIPT errors"],
            "gates": ["ALL gates green", "<=500-line rule"],
        },
    },
}


class PhaseGateError(Exception):
    pass


def load_manifest(manifest_path: Path) -> dict:
    if not manifest_path.is_file():
        raise PhaseGateError(f"no game-manifest.json at {manifest_path}")
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise PhaseGateError(f"game-manifest.json unreadable: {e}") from e
    if not isinstance(data, dict):
        raise PhaseGateError("game-manifest.json is not a JSON object")
    return data


def required_gates(game_type: str, phase: str) -> list[str]:
    """The row's gates plus every gate to its left (all prior rows) —
    game-matrix-01. An unknown game type fails closed (game-matrix-03)."""
    rows = MATRIX.get(game_type)
    if rows is None:
        raise PhaseGateError(
            f"game type {game_type!r} has no matrix row — fails closed "
            f"(known types: {', '.join(sorted(MATRIX))})")
    if phase not in rows:
        raise PhaseGateError(
            f"phase {phase!r} has no matrix row for game type {game_type!r} "
            f"(phases: {', '.join(rows)})")
    gates: list[str] = []
    for p in PHASE_ORDER:
        if p not in rows:
            continue
        gates.extend(rows[p]["gates"])
        if p == phase:
            break
    return gates


def evaluate(manifest_path: Path, game_version: str | None = None) -> dict:
    """The phase-gate evaluation (game-matrix-01/02/03)."""
    data = load_manifest(manifest_path)
    game_type = str(data.get("type", "")).strip()
    phase = str(data.get("phase", "")).strip()
    if not game_type:
        raise PhaseGateError("the manifest names no game type")
    if not phase:
        raise PhaseGateError("the manifest names no phase")
    gates = required_gates(game_type, phase)
    result = {
        "game_type": game_type,
        "phase": phase,
        "required_gates": gates,
        "release": phase == "release",
    }
    if game_version:
        result["game_version"] = game_version
    if phase == "release":
        # game-matrix-02: the release gate — ALL gates green + the
        # <=500-line rule (the consuming repo's gate results bind).
        result["release_contract"] = {
            "all_gates_green": True,
            "line_rule": "<=500 lines per source file",
        }
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", default=None,
                    help="path to game-manifest.json (or its root)")
    ap.add_argument("--game-version", default=None,
                    help="the game version under evaluation")
    args = ap.parse_args(argv)
    if not args.manifest:
        print(f"game-phase-gate: NOT_RUN — {NO_MANIFEST}", file=sys.stderr)
        return 3
    path = Path(args.manifest)
    if path.is_dir():
        path = path / "game-manifest.json"
    try:
        result = evaluate(path, args.game_version)
    except PhaseGateError as e:
        print(f"game-phase-gate: FAIL — {e}", file=sys.stderr)
        return 1
    print(f"game-phase-gate: OK — {result['game_type']} / "
          f"{result['phase']}: required gates "
          f"[{', '.join(result['required_gates'])}]")
    if result.get("release"):
        print("game-phase-gate: release contract — ALL gates green + "
              "the <=500-line rule")
    return 0


if __name__ == "__main__":
    import gate_report
    _rc = main()
    # NOT_RUN means zero inputs were evaluated — say that, do not borrow the
    # tree's file count (the vacuity rule requires the honest number).
    sys.exit(gate_report.finish("game-phase", _rc, standard=[__file__],
                                checked=0 if _rc == 3 else None,
                                details=NO_MANIFEST if _rc == 3 else ""))

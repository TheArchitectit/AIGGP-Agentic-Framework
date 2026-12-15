#!/usr/bin/env python3
"""tests/test_game_phase_gate.py — the manifest-driven phase gate
(game-matrix-01/02/03). Behavioral: real manifests, real matrix rows."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.game_phase_gate import (  # noqa: E402
    PhaseGateError,
    evaluate,
    load_manifest,
    main,
    required_gates,
)


def manifest(root: Path, game_type: str = "roguelike",
             phase: str = "prototype") -> Path:
    p = root / "game-manifest.json"
    p.write_text(json.dumps({"type": game_type, "phase": phase,
                             "determinism": {"enabled": True}}) + "\n")
    return p


class MatrixRowTests(unittest.TestCase):
    """game-matrix-01: the row + every gate to its left."""

    def test_prototype_requires_its_row(self):
        gates = required_gates("roguelike", "prototype")
        self.assertEqual(gates, ["per-screen smoke", "determinism"])

    def test_beta_accumulates_every_prior_row(self):
        gates = required_gates("roguelike", "beta")
        self.assertEqual(gates[:2], ["per-screen smoke", "determinism"])
        self.assertIn("button validation", gates)
        self.assertIn("save round-trip", gates)
        self.assertEqual(gates[-3:], ["regression", "input/focus",
                                      "demo-loop clean"])

    def test_unknown_game_type_fails_closed(self):
        """game-matrix-03."""
        with self.assertRaises(PhaseGateError) as ctx:
            required_gates("metroidvania", "prototype")
        self.assertIn("no matrix row", str(ctx.exception))

    def test_unknown_phase_fails_closed(self):
        with self.assertRaises(PhaseGateError):
            required_gates("roguelike", "golden-master")


class ManifestTests(unittest.TestCase):
    """The manifest reader (game type + phase from game-manifest.json)."""

    def test_reads_type_and_phase(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = manifest(Path(tmp), "roguelike", "alpha")
            data = load_manifest(p)
            self.assertEqual(data["type"], "roguelike")
            self.assertEqual(data["phase"], "alpha")

    def test_missing_manifest_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PhaseGateError):
                load_manifest(Path(tmp) / "game-manifest.json")


class ReportingTests(unittest.TestCase):
    """game-phase-report-01: exercise the actual gate-to-monitor boundary."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "verdicts.log"

    def cli(self, script, *args):
        path = Path(__file__).resolve().parents[1] / "scripts" / script
        return subprocess.run([sys.executable, str(path), *args], cwd=self.root,
                              env={**os.environ, "GATE_REPORT_LOG": str(self.log)},
                              text=True, capture_output=True, check=False)

    def test_no_manifest_is_owned_but_not_green(self):
        gate = self.cli("game_phase_gate.py")
        self.assertEqual(gate.returncode, 3, gate.stderr)
        self.assertIn("game-phase NOT_RUN — 0 checked", gate.stdout)
        row = self.log.read_text(encoding="utf-8")
        self.assertEqual(row, "gate-report: game-phase NOT_RUN — no game manifest "
                              "supplied (--manifest) owner:framework-maintainer\n")
        monitor = ("not_run_monitor.py", "--report", self.log,
                   "--strict-report", "--require-owner")
        result = self.cli(*monitor)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1/1 NOT_RUN", result.stdout)

        self.log.write_text(row.replace(" owner:framework-maintainer", ""), encoding="utf-8")
        rejected = self.cli(*monitor)
        self.assertEqual(rejected.returncode, 1, rejected.stdout + rejected.stderr)
        self.assertIn("no owner", rejected.stdout)

    def test_explicit_missing_manifest_is_a_failure_not_a_skip(self):
        gate = self.cli("game_phase_gate.py", "--manifest", "missing.json")
        self.assertEqual(gate.returncode, 1, gate.stderr)
        self.assertIn("no game-manifest.json at missing.json", gate.stderr)
        self.assertIn("gate-report: game-phase FAIL", self.log.read_text(encoding="utf-8"))
        self.assertNotIn("owner:", gate.stdout)


class EvaluationTests(unittest.TestCase):
    """The end-to-end evaluation + the release contract."""

    def test_evaluation_of_a_known_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = evaluate(manifest(Path(tmp), "roguelike", "pre-alpha"))
            self.assertEqual(result["game_type"], "roguelike")
            self.assertEqual(result["phase"], "pre-alpha")
            self.assertIn("button validation", result["required_gates"])
            self.assertFalse(result["release"])

    def test_release_phase_carries_the_release_contract(self):
        """game-matrix-02: the release gate reads the phase from the
        manifest; at Release the contract is ALL gates green + the
        <=500-line rule."""
        with tempfile.TemporaryDirectory() as tmp:
            result = evaluate(manifest(Path(tmp), "roguelike", "release"))
            self.assertTrue(result["release"])
            self.assertEqual(result["release_contract"]["all_gates_green"],
                             True)
            self.assertIn("500", result["release_contract"]["line_rule"])

    def test_manifest_without_type_or_phase_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "game-manifest.json"
            p.write_text(json.dumps({"determinism": {"enabled": True}}) + "\n")
            with self.assertRaises(PhaseGateError):
                evaluate(p)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = manifest(Path(tmp))
            self.assertEqual(main(["--manifest", str(good)]), 0)
            bad = manifest(Path(tmp), "roguelike", "prototype")
            sub = Path(tmp) / "sub"
            sub.mkdir(parents=True, exist_ok=True)
            bad.write_text(json.dumps({"type": "unknown-type",
                                       "phase": "prototype"}) + "\n")
            self.assertEqual(main(["--manifest", str(bad)]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)

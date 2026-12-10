#!/usr/bin/env python3
"""tests/test_hub_monitor_recovery.py — the monitor local-state + recovery
contract (mon-local-02, mon-recovery-01..05). Behavioral: a real state
directory, a real staging dir, a real lock."""
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.monitor_recovery import MonitorRecovery  # noqa: E402


def state_fixture(root: Path) -> MonitorRecovery:
    (root / "runner-registry.json").write_text(json.dumps({
        "runners": [
            {"id": "runner-a", "state": "known", "credentials": "env:FLEET_A"},
            {"id": "runner-b", "state": "known", "credentials": "env:FLEET_B"},
        ]
    }) + "\n")
    (root / "service-map.json").write_text(json.dumps({
        "services": {"monitor": {"port": 8090}}
    }) + "\n")
    (root / "alert-records.jsonl").write_text(
        json.dumps({"alert": "runner-a offline", "at": "2026-12-10T00:00:00Z"}) + "\n"
        + json.dumps({"alert": "queue stalled", "at": "2026-12-10T01:00:00Z"}) + "\n")
    return MonitorRecovery(root, local_ranges=("100.64.0.0/10", "192.168.1.0/24"))


class ListenerAddressTests(unittest.TestCase):
    """mon-local-02: the address gate before the socket opens."""

    def test_loopback_passes(self):
        rec = MonitorRecovery(Path(tempfile.mkdtemp()), local_ranges=())
        for addr in ("127.0.0.1", "127.0.0.5", "::1", "[::1]:8090",
                     "127.0.0.1:8090"):
            self.assertTrue(rec.validate_listener_address(addr), addr)

    def test_configured_range_passes(self):
        rec = MonitorRecovery(Path(tempfile.mkdtemp()),
                              local_ranges=("100.64.0.0/10",))
        self.assertTrue(rec.validate_listener_address("100.99.1.1"))
        self.assertFalse(rec.validate_listener_address("100.128.0.1"))

    def test_public_and_garbage_fail(self):
        rec = MonitorRecovery(Path(tempfile.mkdtemp()),
                              local_ranges=("100.64.0.0/10",))
        self.assertFalse(rec.validate_listener_address("0.0.0.0"))
        self.assertFalse(rec.validate_listener_address("203.0.113.9"))
        self.assertFalse(rec.validate_listener_address("not-an-address"))
        self.assertFalse(rec.validate_listener_address(""))


class ManifestTests(unittest.TestCase):
    """mon-recovery-01: one consistent generation."""

    def test_manifest_covers_the_three_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = state_fixture(Path(tmp))
            manifest = rec.build_manifest()
            paths = sorted(m.path for m in manifest.members)
            self.assertEqual(paths, ["alert-records.jsonl", "runner-registry.json",
                                     "service-map.json"])
            for m in manifest.members:
                self.assertGreater(m.bytes, 0)
                self.assertEqual(len(m.digest), 64)
            self.assertTrue(manifest.generation.startswith("gen-"))
            self.assertEqual(manifest.schema_version, 1)
            # The manifest is durable in the state dir.
            self.assertTrue((Path(tmp) / "recovery-manifest.json").is_file())


class BackupTests(unittest.TestCase):
    """mon-recovery-02: private instance artifacts."""

    def test_backup_is_private_and_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "state"
            root.mkdir()
            rec = state_fixture(root)
            dest = Path(tmp) / "backup"
            rec.backup(dest)
            self.assertTrue((dest / "recovery-manifest.json").is_file())
            for name in ("runner-registry.json", "service-map.json",
                         "alert-records.jsonl"):
                mode = stat.S_IMODE((dest / name).stat().st_mode)
                self.assertEqual(mode, 0o600, name)

    def test_secret_shaped_member_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "state"
            root.mkdir()
            rec = state_fixture(root)
            (root / "alert-records.jsonl").write_text(
                json.dumps({"alert": "x", "token": "ghp_" + "A" * 36}) + "\n")
            with self.assertRaises(ValueError):
                rec.backup(Path(tmp) / "backup")


class RestoreTests(unittest.TestCase):
    """mon-recovery-03: verify in staging, then replace live."""

    def _staged(self, tmp: str) -> tuple[MonitorRecovery, Path]:
        root = Path(tmp) / "state"
        root.mkdir()
        rec = state_fixture(root)
        backup_dir = Path(tmp) / "backup"
        rec.backup(backup_dir)
        # Mutate the live registry after the backup (drift scenario).
        (root / "runner-registry.json").write_text(json.dumps({"runners": []}) + "\n")
        return rec, backup_dir

    def test_restore_replaces_live_after_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec, backup_dir = self._staged(tmp)
            rec.restore(backup_dir)
            registry = json.loads(
                (Path(tmp) / "state" / "runner-registry.json").read_text())
            self.assertEqual(len(registry["runners"]), 2)
            self.assertTrue((Path(tmp) / "state" / "recovery-receipt.json").is_file())

    def test_digest_drift_fails_and_live_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec, backup_dir = self._staged(tmp)
            live_before = (Path(tmp) / "state" / "runner-registry.json").read_text()
            (backup_dir / "service-map.json").write_text('{"services": {}}\n')
            with self.assertRaises(ValueError):
                rec.restore(backup_dir)
            live_after = (Path(tmp) / "state" / "runner-registry.json").read_text()
            self.assertEqual(live_before, live_after)

    def test_missing_manifest_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec, backup_dir = self._staged(tmp)
            (backup_dir / "recovery-manifest.json").unlink()
            with self.assertRaises(ValueError):
                rec.restore(backup_dir)


class ReconciliationTests(unittest.TestCase):
    """mon-recovery-04: unknown until authenticated reconciliation."""

    def test_unverified_records_stay_unknown_and_credentialless_re_enroll(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "state"
            root.mkdir()
            rec = state_fixture(root)
            (root / "runner-registry.json").write_text(json.dumps({
                "runners": [
                    {"id": "runner-a", "state": "known", "credentials": "env:X"},
                    {"id": "runner-b", "state": "known"},  # no credentials
                ]
            }) + "\n")
            result = rec.reconcile_heartbeats(frozenset({"runner-a"}))
            self.assertEqual(result["known"], ["runner-a"])
            self.assertEqual(result["unknown"], ["runner-b"])
            self.assertEqual(result["re_enroll"], ["runner-b"])
            registry = json.loads((root / "runner-registry.json").read_text())
            states = {r["id"]: r["state"] for r in registry["runners"]}
            self.assertEqual(states, {"runner-a": "known", "runner-b": "unknown"})


class StateLockTests(unittest.TestCase):
    """mon-recovery-05: the exclusive lock + the writer generation."""

    def test_restore_advances_the_writer_generation_and_records_the_fence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "state"
            root.mkdir()
            rec = state_fixture(root)
            self.assertEqual(rec.writer_generation(), 0)
            backup_dir = Path(tmp) / "backup"
            rec.backup(backup_dir)
            rec.restore(backup_dir)
            self.assertEqual(rec.writer_generation(), 1)
            receipt = json.loads(
                (root / "recovery-receipt.json").read_text())
            self.assertEqual(receipt["fenced_writer_generation"], 0)

    def test_a_second_lock_is_refused_while_held(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "state"
            root.mkdir()
            rec = state_fixture(root)
            with rec.state_lock():
                other = MonitorRecovery(root)
                with self.assertRaises(RuntimeError):
                    with other.state_lock():
                        pass


if __name__ == "__main__":
    unittest.main(verbosity=2)

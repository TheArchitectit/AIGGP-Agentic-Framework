# spec: fleet-004-01
"""DG-02 qualification controls for the no-outbound-channel boundary.

fleet-004-01 says the manager never initiates contact with a host: the channel
is documents the manager receives and checks, the module imports no transport
and no network library, and a test reads its imports to enforce that. Row
DG02-U-120's outstanding proof is "prove the host-initiated path and runtime
boundary", so these controls cover three layers:

1. the guard itself, by feeding the REAL structural test a channel source with
   a network import added (extracted copy, one mutation at a time) and
   requiring the failure to name the import;
2. runtime behavior, by running a real enroll -> report -> accept round trip
   in a subprocess under a socket audit hook that fails on any network event;
3. the call-in shape, by reading the real public API: no parameter and no
   attribute names a network locator — the agent brings the document, the
   manager only answers.

No adapter or channel method is mocked anywhere; the audit hook observes and
refuses, it does not replace anything under test.
"""
import inspect
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG_ROOT.parent
sys.path.insert(0, str(PKG_ROOT))
sys.path.insert(0, str(PKG_ROOT / "scripts"))  # extraction_rehearsal (build inputs)

import fleet_manager.channel as channel_module  # noqa: E402
from extraction_rehearsal import DECLARED_BUILD_INPUTS, IGNORE  # noqa: E402

EXPECTED_TEST_COUNT = 4

NODE = ("TestTheChannelHasNoTransport"
        "::test_the_module_imports_only_what_it_declares")

# Top-level names the structural test's allowlist must refuse. The mutation
# writes each one into a copy of the real channel source.
NETWORK_IMPORTS = (
    ("import socket\n", "socket"),
    ("import urllib.request\n", "urllib"),
    ("from http.client import HTTPConnection\n", "http"),
    ("import ftplib\n", "ftplib"),
)

# A name that would mean the module carries a network locator. Identity names
# (host_id, key_id) are not locators and are deliberately absent.
LOCATOR_NAMES = frozenset({
    "address", "addr", "url", "uri", "endpoint", "port", "socket",
    "dial", "resolve", "connect",
})

# The runtime probe: one real round trip under an audit hook that records (and
# is asserted empty afterwards) every socket-family audit event.
PROBE = r'''
import hashlib, json, sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone

sys.path.insert(0, sys.argv[1])
# The package __init__ pulls in modules that import `hub` from the
# repo root; the child gets both roots explicitly so it does not
# depend on the parent's PYTHONPATH.
sys.path.insert(0, sys.argv[2])

events = []
def _hook(event, args):
    if event.startswith("socket."):
        events.append(event)
sys.addaudithook(_hook)

from fleet_manager.channel import (
    AgentChannel, ChannelEnvelope, signed_bytes,
)

T0 = datetime(2026, 10, 24, 6, 0, tzinfo=timezone.utc)


def _key(seed):
    return bytes([seed]) * 32


def _sign(public_key, message):
    return hashlib.sha512(public_key + message).digest()


def _verifier(public_key, message, signature):
    return signature == _sign(public_key, message)


def _stamp(instant):
    return instant.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


channel = AgentChannel()
token = channel.issue_token("ci-host-a", ("phase1-linux",), at=T0, token_id="t1")
credential = channel.enroll(token.token_id, _key(1), at=T0)
body = json.dumps({"observed_at": _stamp(T0)}, sort_keys=True,
                  separators=(",", ":"), ensure_ascii=False)
unsigned = ChannelEnvelope(
    host_id=credential.host_id,
    key_id=credential.key_id,
    sequence=1,
    nonce="nonce-0001",
    issued_at=_stamp(T0),
    expires_at=_stamp(T0 + timedelta(seconds=300)),
    body_json=body,
    signature=bytes(64),
)
envelope = replace(
    unsigned, signature=_sign(credential.public_key, signed_bytes(unsigned)))
accepted = channel.accept(envelope, at=T0, verifier=_verifier)
print(json.dumps({
    "socket_events": events,
    "host_id": accepted.host_id,
    "sequence": accepted.sequence,
    "body": accepted.body(),
}))
'''


class TestNetworkImportIsNamedByTheStructuralTest(unittest.TestCase):
    def test_a_network_import_added_to_the_channel_fails_the_guard_naming_it(self) -> None:
        # The extraction shape (REPO-005): the boundary package plus its
        # declared build inputs, nothing from the rest of the repository, so
        # the guard is measured against the copy that would actually ship.
        workspace = Path(tempfile.mkdtemp(prefix="dg02-channel-import-"))
        self.addCleanup(shutil.rmtree, workspace, ignore_errors=True)
        shutil.copytree(PKG_ROOT, workspace / "fleet-manager", ignore=IGNORE)
        for rel in DECLARED_BUILD_INPUTS:
            target = workspace / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / rel, target)
        target = workspace / "fleet-manager" / "fleet_manager" / "channel.py"
        original = target.read_text(encoding="utf-8")

        def run_node() -> subprocess.CompletedProcess:
            env = dict(os.environ)
            # The extraction rehearsal's own environment (REPO-005 phase A):
            # the extracted package plus the workspace holding its declared
            # build inputs, and nothing else from open core.
            env["PYTHONPATH"] = os.pathsep.join(
                [str(workspace / "fleet-manager"), str(workspace)])
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            return subprocess.run(
                [sys.executable, "-m", "pytest",
                 "fleet-manager/tests/test_channel_v1.py::" + NODE,
                 "-p", "no:cacheprovider", "-q"],
                cwd=str(workspace), env=env,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=180,
            )

        baseline = run_node()
        self.assertIn("1 passed", baseline.stdout + baseline.stderr,
                      f"the unmutated copy must pass first: "
                      f"{baseline.stdout}{baseline.stderr}")
        self.assertEqual(
            0, baseline.returncode,
            f"the unmutated copy must pass first: {baseline.stdout}"
            f"{baseline.stderr}",
        )
        for line, top_level in NETWORK_IMPORTS:
            with self.subTest(imported=top_level):
                try:
                    target.write_text(original + "\n" + line, encoding="utf-8")
                    mutated = run_node()
                finally:
                    target.write_text(original, encoding="utf-8")
                output = mutated.stdout + mutated.stderr
                self.assertNotEqual(
                    0, mutated.returncode,
                    f"the guard accepted an added {top_level} import",
                )
                self.assertIn(
                    top_level, output,
                    f"the failure does not name the unexpected import "
                    f"{top_level!r}: {output[-2000:]}",
                )


class TestRuntimeBoundary(unittest.TestCase):
    def test_the_host_initiated_round_trip_touches_no_socket_at_runtime(self) -> None:
        with tempfile.TemporaryDirectory(prefix="dg02-channel-runtime-") as td:
            probe = Path(td) / "probe.py"
            probe.write_text(PROBE, encoding="utf-8")
            run = subprocess.run(
                [sys.executable, str(probe), str(PKG_ROOT), str(REPO_ROOT)],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120,
            )
        self.assertEqual(0, run.returncode, run.stderr)
        record = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertEqual([], record["socket_events"])
        self.assertEqual("ci-host-a", record["host_id"])
        self.assertEqual(1, record["sequence"])
        self.assertEqual({"observed_at": "2026-10-24T06:00:00Z"}, record["body"])

    def test_the_public_api_names_no_network_locator(self) -> None:
        inspected = []
        for name, member in sorted(vars(channel_module).items()):
            if name.startswith("_"):
                continue
            if inspect.isclass(member) or inspect.isfunction(member):
                try:
                    signature = inspect.signature(member)
                except (TypeError, ValueError):
                    continue
                inspected.append((name, set(signature.parameters)))
                for inner_name, inner in sorted(vars(member).items()):
                    if inner_name.startswith("_") or not callable(inner):
                        continue
                    try:
                        inner_signature = inspect.signature(inner)
                    except (TypeError, ValueError):
                        continue
                    inspected.append(
                        (f"{name}.{inner_name}", set(inner_signature.parameters)))
        self.assertTrue(inspected, "the module exposes no public callables")
        for label, parameters in inspected:
            for parameter in parameters:
                with self.subTest(member=label, parameter=parameter):
                    lowered = parameter.lower()
                    self.assertNotIn(lowered, LOCATOR_NAMES)
                    self.assertFalse(
                        any(lowered.endswith(suffix)
                            for suffix in ("_address", "_url", "_uri",
                                           "_endpoint", "_port")),
                        f"{label}: parameter {parameter!r} names a locator",
                    )


class TestSuiteFloor(unittest.TestCase):
    def test_this_suite_runs_all_of_its_tests(self) -> None:
        discovered = unittest.defaultTestLoader.loadTestsFromModule(
            sys.modules[__name__])
        self.assertEqual(EXPECTED_TEST_COUNT, discovered.countTestCases())


if __name__ == "__main__":
    unittest.main()

# // spec: mon-sec-01, mon-sec-02
"""Qualification controls for the hub's enrollment and token security.

DG02-U-106 / DG02-U-107 (batch 009) recorded two measured gaps:

  * the concurrency test permitted HTTP 401 as well as the specified
    `already_enrolled` result for the losing duplicate-enrollment request —
    the sealed scenario says the loser receives `already_enrolled`, full
    stop;
  * "a local stubbed harness does not establish CI-log behavior" — the
    existing enroll-output control ran against a stub whose token was
    invented by the stub, not issued by a hub.

These controls bind the sealed clauses exactly: the losing race request
receives `already_enrolled` (never a token error) across real races with one
and with two distinct valid tokens, and real `scripts/runner-enroll.sh` runs
against a REAL hub process (real HTTP, real response) with its stdout+stderr
— the bytes a CI log captures — carrying no substring of the issued token,
while the 0600 env file holds it and the registry keeps only a salted hash.

Body-cap and idle-SIGTERM behavior (the other two mon-sec-01 scenarios) are
pinned by tests/test_hub_hardening.py and cited in evidence.md.

Real components throughout: hub.server.create_server, hub.registry, the real
enroll script and real curl. Only systemctl is stubbed (a unit manager is a
host side effect, not the behavior under test) and only the GitHub API is
absent (not touched by these paths).
"""
import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from tests.fixtures.runner_spoke import Spoke  # noqa: E402
from hub.config import Config  # noqa: E402
from hub.server import create_server  # noqa: E402

SCRIPT = REPO / "scripts" / "runner-enroll.sh"


def _hub(tmp_path, **over):
    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    for key, value in over.items():
        setattr(config, key, value)
    server = create_server(config, bind=("127.0.0.1", 0))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _post(port, path, body):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request("POST", path, body=json.dumps(body).encode(),
                 headers={"Content-Type": "application/json"})
    resp = conn.getresponse()
    data = json.loads(resp.read().decode())
    conn.close()
    return resp.status, data


def _race(server, payload_a, payload_b):
    """Two real concurrent /enroll requests; returns their (status, body)."""
    port = server.server_address[1]
    barrier = threading.Barrier(2)
    results = []

    def enroll(payload):
        barrier.wait()
        results.append(_post(port, "/enroll", payload))

    threads = [threading.Thread(target=enroll, args=(p,))
               for p in (payload_a, payload_b)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert len(results) == 2, results
    return results


def _assert_exact_loser_contract(results):
    statuses = sorted(r[0] for r in results)
    assert statuses == [200, 409], f"one 200 and one 409, got {results}"
    loser = [body for status, body in results if status == 409][0]
    assert loser == {"ok": False, "error": "already_enrolled"}, \
        f"the loser's exact contract is already_enrolled: {loser}"


# --- mon-sec-01: concurrent duplicate enrollment ----------------------------


def test_the_losing_duplicate_enrollment_receives_already_enrolled_never_a_token_error(tmp_path):
    """The sealed scenario, exactly: two enrollments with the same runner_name
    race — exactly one succeeds and the other receives `already_enrolled`.

    The losing response is asserted byte-exact and NEVER a 401: a 401 means
    token consumption decided the loser, which is not the contract. Real
    races over real HTTP, repeated to make the interleaving real.
    """
    server = _hub(tmp_path)
    try:
        for round_no in range(8):
            name = f"dup-{round_no}"
            token = f"tok-{round_no}"
            server.hub_state.registry.add_enrollment_token(token)
            server.hub_state.registry.save()
            payload = {"runner_name": name, "repo": "o/r",
                       "enrollment_token": token}
            results = _race(server, payload, dict(payload))
            _assert_exact_loser_contract(results)
            rows = [r for r in server.hub_state.registry.runners()
                    if r["name"] == name]
            assert len(rows) == 1, f"exactly one registry row per name: {rows}"
    finally:
        server.shutdown()
        server.server_close()


def test_the_loser_is_already_enrolled_even_with_two_distinct_valid_tokens(tmp_path):
    """Two DIFFERENT valid one-time tokens, same runner_name: the loser still
    receives `already_enrolled`, not a token error. Name-uniqueness is decided
    atomically with token consumption — if token consumption decided the race,
    the second token would succeed and the first request's failure mode would
    be a token error."""
    server = _hub(tmp_path)
    try:
        registry = server.hub_state.registry
        registry.add_enrollment_token("tok-a")
        registry.add_enrollment_token("tok-b")
        registry.save()
        results = _race(server,
                        {"runner_name": "dup", "repo": "o/r",
                         "enrollment_token": "tok-a"},
                        {"runner_name": "dup", "repo": "o/r",
                         "enrollment_token": "tok-b"})
        _assert_exact_loser_contract(results)
    finally:
        server.shutdown()
        server.server_close()


# --- mon-sec-02: token material never in output -----------------------------


def _real_enroll(tmp_path, server):
    """Real scripts/runner-enroll.sh against the real hub, real curl.

    systemctl stays stubbed (a host side effect); the curl stub the shared
    fixture installs is REMOVED so the response is the real hub's — the
    batch-009 gap was precisely that a stub invented the token.
    """
    spoke = Spoke(tmp_path)
    stub = Path(spoke.env["PATH"].split(os.pathsep)[0]) / "curl"
    stub.unlink()
    real_curl = shutil.which("curl", path=spoke.env["PATH"])
    if real_curl is None:
        pytest.skip("no curl on PATH: the real enroll script needs it")
    # The hub issues the one-time enrollment token the script redeems.
    server.hub_state.registry.add_enrollment_token("enroll-secret")
    server.hub_state.registry.save()
    hub_url = f"http://127.0.0.1:{server.server_address[1]}"
    proc = subprocess.run(
        ["bash", str(SCRIPT), hub_url, "enroll-secret",
         "--repo", "owner/repo", "--runner-name", "ci-real"],
        env=spoke.env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=60)
    return spoke, proc


def test_a_real_enrollment_prints_no_token_material_to_its_output_streams(tmp_path):
    """mon-sec-02's 'enroll output' scenario against the REAL hub response:
    the script's stdout+stderr — the exact bytes a CI log captures — carry no
    substring of the issued heartbeat token, while the 0600 env file holds it
    and the run still reports success.

    Hosted CI logs are deployment evidence and are NOT_RUN on this host; the
    tool's output stream is the surface a CI log is made of, and it is proven
    here end to end. The Windows spoke (runner-enroll.ps1) is NOT_RUN on this
    platform.
    """
    server = _hub(tmp_path)
    try:
        spoke, proc = _real_enroll(tmp_path, server)
    finally:
        server.shutdown()
        server.server_close()

    assert proc.returncode == 0, (proc.returncode, proc.stdout, proc.stderr)
    token = spoke.token_of("ci-real")
    assert token, "the real hub response must have issued a token"

    output = proc.stdout + proc.stderr
    assert token not in proc.stdout, "the issued token reached stdout"
    assert token not in proc.stderr, "the issued token reached stderr"
    assert "Enrolled successfully" in proc.stdout, \
        f"the output path must be the success path: {output}"
    # The redaction path ran: a non-secret summary is printed, the token is not.
    assert "Hub response" in output, output

    env = spoke.env_file("ci-real")
    mode = oct(env.stat().st_mode & 0o777)
    assert mode == "0o600", f"token file is {mode}, expected 0o600"
    assert f"HEARTBEAT_TOKEN={token}" in env.read_text(encoding="utf-8")

    # "written only to the 0600 env file": no other file under the host tree
    # may carry the token value.
    holders = []
    for path in Path(spoke.home).rglob("*"):
        if not path.is_file():
            continue
        try:
            if token.encode() in path.read_bytes():
                holders.append(path)
        except OSError:
            continue
    assert holders == [env], f"the token leaked beyond the env file: {holders}"


def test_the_registry_at_rest_holds_a_salted_hash_not_the_token(tmp_path):
    """Volume-read scenario: the saved registry carries no usable token value
    — only a salted hash that verifies the real token and nothing else."""
    server = _hub(tmp_path)
    try:
        spoke, proc = _real_enroll(tmp_path, server)
        assert proc.returncode == 0, (proc.stdout, proc.stderr)
        token = spoke.token_of("ci-real")
        registry = server.hub_state.registry
        assert registry.verify_heartbeat_token("ci-real", token), \
            "the hash must verify the issued token"
        assert not registry.verify_heartbeat_token("ci-real", token + "x"), \
            "a near-miss must not verify (constant-time compare, not prefix)"
        raw = Path(server.hub_state.config.registry_path).read_bytes()
        assert token.encode() not in raw, "the registry holds the plaintext token"
        doc = json.loads(raw.decode())
        runner = [r for r in doc["runners"] if r["name"] == "ci-real"][0]
        assert runner.get("heartbeat_token_hash"), "no verifier is stored"
        assert doc.get("token_salt"), "the hash is unsalted"
    finally:
        server.shutdown()
        server.server_close()


def test_revocation_removes_the_stored_verifier(tmp_path):
    server = _hub(tmp_path)
    try:
        spoke, proc = _real_enroll(tmp_path, server)
        assert proc.returncode == 0, (proc.stdout, proc.stderr)
        token = spoke.token_of("ci-real")
        registry = server.hub_state.registry
        assert registry.revoke("ci-real"), "revocation must succeed"
        assert not registry.verify_heartbeat_token("ci-real", token), \
            "a revoked verifier must stop verifying"
        registry.save()
        doc = json.loads(Path(server.hub_state.config.registry_path).read_text())
        runner = [r for r in doc["runners"] if r["name"] == "ci-real"][0]
        assert runner.get("heartbeat_token_hash") is None, \
            "revocation must remove the stored verifier"
    finally:
        server.shutdown()
        server.server_close()

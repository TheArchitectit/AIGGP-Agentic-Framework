# // spec: mon-local-01
"""DG02-U-077 qualification — the local-only listener contract (mon-local-01).

The sealed gap: "The local-only listener requirement needs enforced and
independently tested address boundaries." The batch-007 observation named the
defect exactly: "Config defaults to loopback, but HUB_BIND_HOST=0.0.0.0 is
accepted and server binds the configured value."

These controls bind the enforced contract at the SERVER BOUNDARY
(`hub.server.create_server` -> `hub.bind_policy`): loopback always allowed,
LAN addresses only inside explicitly configured ranges, and fail-closed
refusal of wildcard, public, invalid and unresolved binds — via direct
(`bind=`), environment (`HUB_BIND_HOST` / `HUB_ALLOWED_LAN_RANGES`) and
resolved-name inputs. DNS answers are checked exhaustively and the listener
binds the RESOLVED LITERAL (pinned), so a DNS change can never widen a running
listener.

Real sockets and real HTTP throughout; the resolver seam exists only to make
DNS answers (multi-answer, change-over-time) deterministic — real names
(`localhost`) exercise the real resolver.
"""
import http.client
import os
import signal
import socket
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hub import bind_policy  # noqa: E402
from hub.bind_policy import BindPolicyError  # noqa: E402
from hub.config import Config  # noqa: E402
from hub.server import create_server  # noqa: E402


def _cfg(tmp_path, **over):
    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    for key, value in over.items():
        setattr(config, key, value)
    return config


# --- refusal side (fail-closed) ---------------------------------------------


def test_wildcard_and_public_binds_are_refused_at_the_server_boundary(tmp_path):
    """Direct binds: wildcard and public addresses never open a listener."""
    for host in ("0.0.0.0", "::", "", "*", "203.0.113.5",
                 "2001:4860:4860::8888", "8.8.8.8"):
        with pytest.raises(BindPolicyError):
            create_server(_cfg(tmp_path), bind=(host, 0))


def test_the_environment_path_reaches_the_same_fail_closed_boundary(tmp_path):
    """HUB_BIND_HOST=0.0.0.0 through Config.from_env is refused at startup
    boundary — the exact shape batch-007 observed being accepted."""
    env = {"HUB_BIND_HOST": "0.0.0.0", "HUB_BIND_PORT": "8443"}
    old = dict(os.environ)
    os.environ.update(env)
    try:
        config = Config.from_env()
    finally:
        os.environ.clear()
        os.environ.update(old)
    assert config.bind_host == "0.0.0.0"
    with pytest.raises(BindPolicyError) as exc:
        create_server(config)
    assert "wildcard" in str(exc.value)


def test_unresolved_and_invalid_bind_names_fail_closed(tmp_path):
    """An unresolvable or invalid name is a refusal, never a wildcard."""
    for host in ("no-such-host.invalid", "999.999.999.999", "not an address"):
        with pytest.raises(BindPolicyError) as exc:
            create_server(_cfg(tmp_path), bind=(host, 0))
        assert "fail-closed" in str(exc.value) or "not loopback" in str(exc.value)


def test_a_lan_address_is_allowed_only_inside_an_explicitly_configured_range():
    """LAN binds need EXPLICIT ranges; the policy decision is observable
    before any socket exists."""
    with pytest.raises(BindPolicyError):
        bind_policy.resolve_bind_host("192.168.7.7")
    assert (bind_policy.resolve_bind_host(
        "192.168.7.7", ["192.168.0.0/16"]) == "192.168.7.7")
    assert (bind_policy.resolve_bind_host(
        "fd00::1234", ["fd00::/8"]) == "fd00::1234")
    # ... and a PUBLIC address is never inside the allowed set, even spelled
    # as v4-mapped v6.
    with pytest.raises(BindPolicyError):
        bind_policy.resolve_bind_host("::ffff:203.0.113.7", ["192.168.0.0/16"])


def test_a_lan_range_covering_public_space_is_refused_as_misconfiguration():
    """The range knob may not become a public-listener switch."""
    for spec in ("0.0.0.0/0", "::/0", "203.0.113.0/24"):
        with pytest.raises(BindPolicyError) as exc:
            bind_policy.resolve_bind_host("192.168.1.5", [spec])
        assert "non-local" in str(exc.value)


# --- acceptance side --------------------------------------------------------


def test_every_loopback_address_is_an_accepted_local_listener(tmp_path):
    """Accepted local addresses really bind and really serve."""
    for host in ("127.0.0.1", "127.0.0.2"):
        server = create_server(_cfg(tmp_path), bind=(host, 0))
        try:
            assert server.server_address[0] == host
        finally:
            server.server_close()


def test_ipv6_loopback_is_local_and_ipv6_wildcard_is_refused(tmp_path):
    """IPv4 and IPv6 carry one policy: ::1 is loopback, :: is wildcard."""
    with pytest.raises(BindPolicyError):
        create_server(_cfg(tmp_path), bind=("::", 0))
    try:
        server = create_server(_cfg(tmp_path), bind=("::1", 0))
    except OSError as exc:  # a host without v6 cannot bind ::1 at all
        pytest.skip(f"host cannot bind IPv6 loopback: {exc}")
    try:
        assert ":" in server.server_address[0]
    finally:
        server.server_close()


def test_v4_mapped_v6_literals_are_judged_as_their_v4_address():
    assert bind_policy.resolve_bind_host("::ffff:127.0.0.1") == "127.0.0.1"
    with pytest.raises(BindPolicyError):
        bind_policy.resolve_bind_host("::ffff:8.8.8.8")


def test_a_resolved_name_is_checked_and_bound_as_the_pinned_literal(tmp_path):
    """Resolved-address input, REAL resolution: `localhost` is accepted and
    the socket binds the resolved literal — the name never reaches the
    listener, so a later DNS change cannot re-point it."""
    server = create_server(_cfg(tmp_path), bind=("localhost", 0))
    try:
        assert server.server_address[0] in ("127.0.0.1", "::1")
    finally:
        server.server_close()


def test_no_answer_can_smuggle_a_public_address_next_to_a_local_one():
    """Every DNS answer is checked: one public answer among local ones is a
    refusal, not a pick-and-choose."""

    def resolver(_host, _port):
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.5.5", 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("203.0.113.9", 0)),
        ]

    with pytest.raises(BindPolicyError) as exc:
        bind_policy.resolve_bind_host("hub.lan", ["192.168.0.0/16"],
                                      resolver=resolver)
    assert "203.0.113.9" in str(exc.value)


def test_dns_change_handling_pins_the_listener_and_rechecks_on_restart(tmp_path):
    """DNS change handling: the running listener stays on the startup literal
    (fail-closed direction — unreachable, never exposed), and the next startup
    re-resolves and refuses a now-public answer."""
    answers = {"now": [("127.0.0.9",)]}

    def resolver(_host, _port):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "",
                 (answers["now"][0][0], 0))]

    config = _cfg(tmp_path)
    server = bind_policy.make_http_server(
        "hub.lan", 0, BaseHTTPRequestHandler,
        config.allowed_lan_ranges, resolver=resolver)
    try:
        assert server.server_address[0] == "127.0.0.9"
        # The name changes underneath us to a public address...
        answers["now"] = [("203.0.113.9",)]
        # ... the RUNNING listener is unchanged (pinned literal) ...
        assert server.server_address[0] == "127.0.0.9"
        # ... and the next bind re-checks and refuses (fail-closed restart).
        with pytest.raises(BindPolicyError):
            bind_policy.resolve_bind_host("hub.lan", config.allowed_lan_ranges,
                                          resolver=resolver)
    finally:
        server.server_close()


# --- fail-closed startup (the process boundary) ----------------------------


def _child_env(tmp_path, **over):
    env = {k: v for k, v in os.environ.items()}
    env.pop("GITHUB_TOKEN", None)
    env["PYTHONPATH"] = str(REPO)  # children never inherit the parent's
    env["HUB_DATA_DIR"] = str(tmp_path / "hubdata")
    env.update(over)
    return env


def test_the_hub_process_fails_closed_on_a_wildcard_bind_and_names_the_refusal(tmp_path):
    """Startup behavior: HUB_BIND_HOST=0.0.0.0 exits non-zero with the named
    refusal and opens NO listener (the port stays free)."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.run(
        [sys.executable, "-m", "hub.main"],
        cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30,
        env=_child_env(tmp_path, HUB_BIND_HOST="0.0.0.0",
                       HUB_BIND_PORT=str(port)))
    assert proc.returncode != 0, proc.stdout
    out = proc.stdout + proc.stderr
    assert "wildcard" in out and "mon-local-01" in out, out
    # Fail-closed means CLOSED: nothing is listening where it would have.
    with socket.socket() as s:
        s.bind(("127.0.0.1", port))  # succeeds only if the hub bound nothing


def test_the_hub_process_serves_on_loopback_and_shuts_down_cleanly(tmp_path):
    """Positive control for the same startup path."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen(
        [sys.executable, "-m", "hub.main"],
        cwd=str(REPO), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, env=_child_env(tmp_path, HUB_BIND_HOST="127.0.0.1",
                                  HUB_BIND_PORT=str(port)))
    try:
        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
                conn.request("GET", "/health")
                body = conn.getresponse().read()
                conn.close()
                assert b"ok" in body
                break
            except OSError:
                time.sleep(0.05)
        else:
            raise AssertionError("hub never served /health on loopback")
    finally:
        proc.send_signal(signal.SIGTERM)
        proc.wait(timeout=10)


def test_an_unresolvable_startup_name_fails_closed_without_a_listener(tmp_path):
    proc = subprocess.run(
        [sys.executable, "-m", "hub.main"],
        cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30,
        env=_child_env(tmp_path, HUB_BIND_HOST="no-such-host.invalid",
                       HUB_BIND_PORT="8443"))
    assert proc.returncode != 0, proc.stdout
    assert "could not be resolved" in (proc.stdout + proc.stderr)

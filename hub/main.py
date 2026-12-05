"""hub.main — entry point for the DevGate runner-monitor hub.

Usage:
    python3 -m hub.main [--config-from-env]

Environment (see hub/config.py): HUB_BIND_HOST (default 127.0.0.1 — never
0.0.0.0 by default, D7 firewall step), HUB_BIND_PORT (default 8443),
HUB_DATA_DIR (hub volume; runners.json + alerts/ live here), GITHUB_TOKEN
(fine-grained PAT for the polling loop), HUB_ENROLLMENT_TOKENS
(comma-separated one-time tokens loaded into the registry at startup).

Exit codes: 0 clean shutdown (SIGTERM/SIGINT), 1 fatal startup error,
2 usage error. The poll loop starts only when GITHUB_TOKEN is present;
without it the hub serves enrollment/heartbeat/health and logs that polling
is disabled — a monitor with no evidence channel must say so loudly, not
pass vacuously (mon-channels-01).

// spec: mon-hub-01
"""

from __future__ import annotations

import argparse
import os
import re
import signal
import sys
import threading
import time

from .config import Config
from .server import create_server


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="hub.main",
        description="DevGate runner-monitor hub (hub-and-spoke fleet monitoring).",
    )
    parser.add_argument("--bind-host", default=None, help="override HUB_BIND_HOST")
    parser.add_argument("--bind-port", type=int, default=None, help="override HUB_BIND_PORT")
    parser.add_argument("--data-dir", default=None, help="override HUB_DATA_DIR")
    return parser.parse_args(argv)


_TOKEN_SHAPE = re.compile(r"^[A-Za-z0-9_-]{16,}$")


def load_enrollment_tokens(registry, env_value: str) -> list[str]:
    """Load HUB_ENROLLMENT_TOKENS into the registry, refusing shapes that
    cannot be minted. The env value is passed explicitly (not read from
    os.environ) so the load rule is testable without a subprocess.

    Also PRUNES already-stored non-mint-shaped tokens: this rule only
    guarding the env path would leave a hub that loaded a placeholder under
    the old code carrying it forever — the live registry measured
    '$NEW' exactly so. Pruning happens on every startup, so a restart heals.
    Refusals are loud but value-free (a near-miss may still be a secret).
    """
    accepted = []
    for raw in filter(None, env_value.split(",")):
        tok = raw.strip()
        if not _TOKEN_SHAPE.match(tok):
            print("[hub] REJECTED enrollment token: not mint-shaped "
                  "(unexpanded $variable or placeholder?); refusing to make "
                  "it a live credential", file=sys.stderr)
            continue
        registry.add_enrollment_token(tok)
        accepted.append(tok)
    pruned = registry.prune_enrollment_tokens(_TOKEN_SHAPE.match)
    if pruned:
        print(f"[hub] PRUNED {pruned} stored enrollment token(s) that are "
              "not mint-shaped (placeholder loaded by an older hub?); they "
              "were usable credentials", file=sys.stderr)
    return accepted


def _read_env_file_value(path: str, key: str) -> str:
    """Read one non-secret configuration value without echoing its value."""
    try:
        for line in open(path, encoding="utf-8"):
            if line.startswith(f"{key}="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except (OSError, UnicodeError):
        return ""
    return ""


def main() -> int:
    args = parse_args(sys.argv[1:])
    config = Config.from_env()
    if args.bind_host:
        config.bind_host = args.bind_host
    if args.bind_port is not None:
        config.bind_port = args.bind_port
    if args.data_dir:
        config.data_dir = args.data_dir

    # Install shutdown handling before the socket is bound. create_server()
    # listens as soon as it returns, so a test or systemd can deliver SIGTERM
    # before a later registration would be installed; the process then dies
    # by signal instead of honoring the clean exit-0 contract.
    stop = threading.Event()

    def _shutdown(signum, _frame):
        print(f"[hub] signal {signum}, shutting down")
        stop.set()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    server = None
    try:
        server = create_server(config)
    except ValueError as exc:
        # Fail-closed startup (mon-local-01): a bind the local-only listener
        # contract refuses must exit 1 with the named reason and NO listener —
        # never a half-started hub on a public interface.
        print(f"[hub] FATAL: {exc}", file=sys.stderr)
        return 1
    state = server.hub_state  # type: ignore[attr-defined]

    # Load one-time enrollment tokens from the env drop-in (never committed),
    # refusing unexpanded placeholders on the way in.
    # // spec: mon-monitor-hub-01 — the credential half of the requirement: hub
    # secrets are env-only, so no committed file carries a token. The runbook
    # half (machine duties documented off-repo) is docs/runner-monitor-monitor-hub.md.
    enrollment_value = os.environ.get("HUB_ENROLLMENT_TOKENS", "")
    if not enrollment_value:
        token_file = os.environ.get("HUB_GITHUB_TOKEN_FILE", "").strip()
        if token_file:
            enrollment_value = _read_env_file_value(token_file, "HUB_ENROLLMENT_TOKENS")
    load_enrollment_tokens(state.registry, enrollment_value)
    state.registry.save()

    # Service-discovery map: create an empty one at startup if missing, same
    # spirit as the registry auto-init. The file is operator-managed instance
    # state (mon-svcdisco-01); we only guarantee it exists and is valid so
    # GET /services answers an empty map rather than 500s on a fresh volume.
    if not os.path.exists(config.services_path):
        state.services.save()

    poll_thread = None
    if os.environ.get("GITHUB_TOKEN") or os.environ.get("HUB_GITHUB_TOKEN_FILE"):
        from .alerts import build_notifier
        from .monitor import MonitorLoop  # imported here: polling needs ghapi
        monitor = MonitorLoop(state)
        notifier = build_notifier(config, auth_client=monitor.client)
        monitor.alert_sink = notifier
        state.set_polling_enabled(True)
        poll_thread = threading.Thread(
            target=monitor.run,
            args=(stop,), daemon=True)
        poll_thread.start()
    else:
        state.set_github_auth("degraded", "GITHUB_TOKEN not set")
        print("[hub] WARNING: GITHUB_TOKEN not set — API polling disabled; "
              "enrollment/heartbeat/health only (mon-channels-01)")

    print(f"[hub] listening on {config.bind_host}:{server.server_address[1]} "
          f"data_dir={config.data_dir} monitor_only={config.monitor_only}")
    # Signal-safe shutdown (F2): handle_request() blocks in select()
    # indefinitely, and PEP 475 retries the syscall after a handler that only
    # sets an Event — so SIGTERM left the loop waiting for the NEXT request
    # and systemd stop degraded to SIGKILL, losing the clean-shutdown exit-0
    # contract. A 1s server timeout makes the loop re-check `stop` promptly.
    server.timeout = 1.0
    try:
        # Signal-safe shutdown (F2): handle_request() blocks in select()
        # indefinitely, and PEP 475 retries the syscall after a handler that
        # only sets an Event — so SIGTERM left the loop waiting for the NEXT
        # request and systemd stop degraded to SIGKILL, losing the
        # clean-shutdown exit-0 contract. A 1s server timeout makes the loop
        # re-check `stop` promptly.
        server.timeout = 1.0
        while not stop.is_set():
            server.handle_request()
    finally:
        server.server_close()
        print("[hub] closed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

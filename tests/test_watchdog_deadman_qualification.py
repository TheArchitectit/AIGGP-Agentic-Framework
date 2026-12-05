# // spec: mon-deadman-01
"""DG02-U-076 qualification — watchdog installed failure + hosted-runner
exclusion (mon-deadman-01).

The sealed gap: "The cited window does not establish installed systemd failure
or hosted-runner exclusion."

Controls:

  * INSTALLED SYSTEMD FAILURE: the unit bytes the REAL `install_watchdog`
    generates are installed into the real user systemd manager (unique name,
    cleaned up) and the manager's own state proves the contract — a dead hub
    or an unperformable check FAILS the unit (named exit status), a hub with
    polling disabled passes with a warning.
  * HOSTED-RUNNER EXCLUSION (red-first fix in scripts/hub-watchdog.sh and
    scripts/lib/runner-units.sh): the check does not run on a GitHub-hosted
    runner (ImageOS marker) and is not installed there either.
  * disabled-polling and failure controls at the script level.

The install-time systemctl calls are captured (a host side effect, not the
behavior under test — the repo's Spoke-fixture discipline); the FAILURE
semantics below run under the real systemd user manager.
"""
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
WATCHDOG = REPO / "scripts" / "hub-watchdog.sh"
UNIT_LIB = REPO / "scripts" / "lib" / "runner-units.sh"

pytestmark = pytest.mark.skipif(sys.platform == "win32",
                                reason="requires Unix tooling and systemd")


def _iso(delta_sec: int = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_sec)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def _run_script(env_extra: dict, *args: str) -> subprocess.CompletedProcess:
    base = {k: v for k, v in os.environ.items() if k != "ImageOS"}
    return subprocess.run(["bash", str(WATCHDOG), *args],
                          env={**base, **env_extra},
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=60)


# --- hosted-runner exclusion (red-first fix) --------------------------------


def test_the_check_does_not_run_on_a_github_hosted_runner(tmp_path):
    """mon-deadman-01: "the check SHALL not run on GitHub-hosted runners".
    With the hosted-image marker set (and HUB_URL deliberately UNSET — the
    misconfiguration path must not win), the script reports a named
    NOT-APPLICABLE skip and performs no check at all."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    curl_log = tmp_path / "curl.log"
    (bindir / "curl").write_text(
        "#!/usr/bin/env bash\necho ran >> \"$CURL_LOG\"\nexit 0\n", encoding="utf-8")
    (bindir / "curl").chmod(0o755)
    proc = _run_script({
        "PATH": f"{bindir}:{os.environ['PATH']}",
        "ImageOS": "ubuntu24",
        "CURL_LOG": str(curl_log),
    })
    assert proc.returncode == 0, proc.stderr
    assert "NOT APPLICABLE" in proc.stderr, proc.stderr
    assert "mon-deadman-01" in proc.stderr, proc.stderr
    assert "did NOT run" in proc.stderr, proc.stderr
    assert not curl_log.exists(), "the check must not perform any poll on a hosted runner"


def test_the_watchdog_is_not_installed_on_a_github_hosted_runner(tmp_path):
    """The install path refuses the same host — the unit must not exist on a
    GitHub-hosted runner at all. Negative control: without the marker the
    unit IS written (the generator below relies on that)."""
    env = {
        "HOME": str(tmp_path / "home"),
        "PATH": os.environ["PATH"],
        "ImageOS": "ubuntu24",
        "XDG_RUNTIME_DIR": str(tmp_path / "run"),
    }
    (tmp_path / "home").mkdir()
    (tmp_path / "run").mkdir()
    driver = (
        'log() { echo "[test] $*"; }\n'
        'die() { log "ERROR: $1"; exit "${2:-1}"; }\n'
        f'REPO_ROOT="{REPO}"; STATE_DIR="{tmp_path / "units"}"; '
        f'ENV_DIR="{tmp_path / "env"}"\n'
        'mkdir -p "$STATE_DIR" "$ENV_DIR"\n'
        f'source "{UNIT_LIB}"\n'
        "INTERVAL=300\n"
        'set_unit_paths "dg02-hosted"\n'
        "install_watchdog\n"
    )
    proc = subprocess.run(["bash", "-c", driver], env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "NOT installing hub watchdog" in proc.stdout, proc.stdout
    assert not list((tmp_path / "units").glob("*")), \
        "no watchdog unit may be installed on a GitHub-hosted runner"


# --- installed systemd failure (the real manager) ---------------------------


def _user_systemd_or_skip():
    probe = subprocess.run(["systemctl", "--user", "daemon-reload"],
                           capture_output=True, text=True, timeout=30)
    if probe.returncode != 0:
        pytest.skip(f"no systemd user manager available: {probe.stderr.strip()[:200]}")


def _generate_unit(tmp_path, slug_name: str) -> tuple:
    """The REAL install_watchdog's unit bytes (systemctl captured at install
    time), for a unique runner slug."""
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    log_path = tmp_path / "systemctl.log"
    (bindir / "systemctl").write_text(
        "#!/usr/bin/env bash\nprintf '%s\\n' \"$*\" >> \"$STUB_SYSTEMCTL_LOG\"\nexit 0\n",
        encoding="utf-8")
    (bindir / "systemctl").chmod(0o755)
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = {
        "HOME": str(home),
        "PATH": f"{bindir}:{os.environ['PATH']}",
        "STUB_SYSTEMCTL_LOG": str(log_path),
        "XDG_RUNTIME_DIR": str(tmp_path / "run"),
    }
    (tmp_path / "run").mkdir(exist_ok=True)
    driver = (
        'log() { echo "[test] $*"; }\n'
        'die() { log "ERROR: $1"; exit "${2:-1}"; }\n'
        f'REPO_ROOT="{REPO}"; STATE_DIR="{tmp_path / "units"}"; '
        f'ENV_DIR="{tmp_path / "env"}"\n'
        'mkdir -p "$STATE_DIR" "$ENV_DIR"\n'
        f'source "{UNIT_LIB}"\n'
        "INTERVAL=300\n"
        f'set_unit_paths "{slug_name}"\n'
        "install_watchdog\n"
    )
    proc = subprocess.run(["bash", "-c", driver], env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    service = tmp_path / "units" / f"devgate-watchdog-{slug_name}.service"
    timer = tmp_path / "units" / f"devgate-watchdog-{slug_name}.timer"
    assert service.is_file() and timer.is_file(), proc.stdout
    return service, timer


def _install_real_unit(service: Path, name: str) -> Path:
    user_dir = Path.home() / ".config" / "systemd" / "user"
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / f"devgate-watchdog-{name}.service"
    shutil.copyfile(service, target)
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True,
                   capture_output=True, timeout=30)
    return target


def _unit_props(name: str) -> dict:
    out = subprocess.run(
        ["systemctl", "--user", "show", f"devgate-watchdog-{name}.service",
         "-p", "ActiveState", "-p", "Result", "-p", "ExecMainStatus"],
        capture_output=True, text=True, timeout=30).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def test_a_dead_hub_fails_the_installed_watchdog_unit(tmp_path):
    """mon-deadman-01 scenario 'hub container dies': the INSTALLED unit enters
    the failed state — real systemd, real ExecStart, dead hub."""
    _user_systemd_or_skip()
    slug_name = f"dg02q{os.getpid()}"
    service, _timer = _generate_unit(tmp_path, slug_name)
    # The generated EnvironmentFile: a ticket naming a hub that is not there.
    # The unit the real install_watchdog generated already names its ticket
    # env file; write the fixture ticket exactly there — no rewriting.
    ticket = tmp_path / "env" / f"devgate-heartbeat-{slug_name}.env"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        dead_port = s.getsockname()[1]  # closed again on with-block exit
    ticket.write_text(f"HUB_URL=http://127.0.0.1:{dead_port}\n", encoding="utf-8")
    ticket.chmod(0o600)
    target = _install_real_unit(service, slug_name)
    try:
        subprocess.run(["systemctl", "--user", "reset-failed",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=30)
        subprocess.run(["systemctl", "--user", "start",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=90)
        props = _unit_props(slug_name)
        assert props.get("ActiveState") == "failed", props
        assert props.get("Result") not in ("success",), props
        assert props.get("ExecMainStatus") != "0", props
    finally:
        subprocess.run(["systemctl", "--user", "stop",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=30)
        subprocess.run(["systemctl", "--user", "reset-failed",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=30)
        target.unlink(missing_ok=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"],
                       capture_output=True, timeout=30)


def test_polling_disabled_passes_the_installed_unit_with_a_warning(tmp_path):
    """mon-deadman-01 scenario 'hub alive but polling disabled', through the
    installed unit and the REAL hub's real /health: warn, exit 0, unit green —
    a hub that was never given a PAT is not a dead hub."""
    _user_systemd_or_skip()
    from hub.config import Config
    from hub.server import create_server

    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    server = create_server(config, bind=("127.0.0.1", 0))
    server.hub_state.set_polling_enabled(False)  # type: ignore[attr-defined]
    import threading
    threading.Thread(target=server.serve_forever, daemon=True).start()
    hub_url = f"http://127.0.0.1:{server.server_address[1]}"

    slug_name = f"dg02p{os.getpid()}"
    service, _timer = _generate_unit(tmp_path, slug_name)
    ticket = tmp_path / "env" / f"devgate-heartbeat-{slug_name}.env"
    ticket.write_text(f"HUB_URL={hub_url}\n", encoding="utf-8")
    ticket.chmod(0o600)
    target = _install_real_unit(service, slug_name)
    try:
        subprocess.run(["systemctl", "--user", "start",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=90)
        props = _unit_props(slug_name)
        assert props.get("Result") == "success", props
        assert props.get("ExecMainStatus") == "0", props
    finally:
        server.shutdown()
        subprocess.run(["systemctl", "--user", "stop",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=30)
        target.unlink(missing_ok=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"],
                       capture_output=True, timeout=30)


def test_an_unperformable_check_fails_the_installed_unit(tmp_path):
    """'exit non-zero rather than pass when it cannot perform the check at
    all' — a ticket without HUB_URL fails the installed unit (exit 2)."""
    _user_systemd_or_skip()
    slug_name = f"dg02m{os.getpid()}"
    service, _timer = _generate_unit(tmp_path, slug_name)
    ticket = tmp_path / "env" / f"devgate-heartbeat-{slug_name}.env"
    ticket.write_text("RUNNER_NAME=none\n", encoding="utf-8")
    ticket.chmod(0o600)
    target = _install_real_unit(service, slug_name)
    try:
        subprocess.run(["systemctl", "--user", "reset-failed",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=30)
        subprocess.run(["systemctl", "--user", "start",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=90)
        props = _unit_props(slug_name)
        assert props.get("ActiveState") == "failed", props
        assert props.get("ExecMainStatus") == "2", props
    finally:
        subprocess.run(["systemctl", "--user", "stop",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=30)
        subprocess.run(["systemctl", "--user", "reset-failed",
                        f"devgate-watchdog-{slug_name}.service"],
                       capture_output=True, timeout=30)
        target.unlink(missing_ok=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"],
                       capture_output=True, timeout=30)


# --- script-level failure and disabled-polling controls ---------------------


def _run_with_health(tmp_path, health: str, *args: str) -> int:
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    stub = bindir / "curl"
    stub.write_text('#!/usr/bin/env bash\necho "$STUB_HEALTH"\n', encoding="utf-8")
    stub.chmod(0o755)
    proc = _run_script({
        "PATH": f"{bindir}:{os.environ['PATH']}",
        "HUB_URL": "http://hub.invalid",
        "STUB_HEALTH": health,
    }, *args)
    return proc.returncode


def test_a_wedged_poll_loop_is_a_failure_and_polling_disabled_is_a_warning(tmp_path):
    """Disabled-polling and stale-loop controls at the script level: the two
    opposite readings of a null last_poll_at."""
    stale = (f'{{"ok":true,"last_poll_at":"{_iso(-7200)}","polling_enabled":true,'
             f'"poll_interval_sec":60,"uptime_sec":9000}}')
    assert _run_with_health(tmp_path, stale) == 1
    disabled = ('{"ok":true,"last_poll_at":null,"polling_enabled":false,'
                '"poll_interval_sec":60,"uptime_sec":9000}')
    assert _run_with_health(tmp_path, disabled) == 0


def test_unperformable_and_unparseable_checks_never_pass(tmp_path):
    """Failure controls: no HUB_URL exits 2; unparseable health exits 1."""
    # ImageOS is scrubbed like _run_script does: the hosted-runner exclusion
    # (mon-deadman-01) would otherwise turn this failure-semantics control
    # into "NOT APPLICABLE" on a runner that exports the marker.
    env = {k: v for k, v in os.environ.items()
           if k not in ("HUB_URL", "ImageOS")}
    proc = subprocess.run(["bash", str(WATCHDOG)], env=env,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=60)
    assert proc.returncode == 2, proc.stderr
    assert _run_with_health(tmp_path, "this is not json") == 1

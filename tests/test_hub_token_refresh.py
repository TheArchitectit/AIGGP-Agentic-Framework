"""Hermetic owner refresh tests: synthetic mint, real clock, filesystem."""
from __future__ import annotations

# spec: mon-auth-renewal-01

import os
import stat
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "templates/runner-monitor/hub-token-refresh.sh"
TIMER = ROOT / "templates/runner-monitor/devgate-hub-token-refresh.timer"
SERVICE = ROOT / "templates/runner-monitor/devgate-hub-token-refresh.service"
QUADLET = ROOT / "templates/runner-monitor/devgate-hub.container"
DROPIN = ROOT / "templates/runner-monitor/devgate-hub.container.d/10-token-file.mount.conf"
OLD_CREDENTIAL = "synthetic_previous_credential"
NEW_CREDENTIAL = "synthetic_successor_credential"
ENROLLMENT = "synthetic-enrollment-configuration"


@pytest.fixture
def fake_mint(tmp_path) -> Path:
    helper = tmp_path / "fake_mint.py"
    helper.write_text(
        "import json, os, sys\n"
        "scenario = os.environ.get('FAKE_MINT_SCENARIO', 'success')\n"
        "if scenario == 'fail':\n"
        "    print('synthetic-mint-diagnostic-must-not-escape', file=sys.stderr)\n"
        "    raise SystemExit(42)\n"
        "payload = {'token': 'synthetic_successor_credential'}\n"
        "expiry = os.environ.get('FAKE_MINT_EXPIRY', '__MISSING__')\n"
        "if expiry != '__MISSING__':\n"
        "    payload['expires_at'] = expiry\n"
        "print(json.dumps(payload))\n",
        encoding="utf-8")
    return helper


@pytest.fixture
def old_file(tmp_path) -> Path:
    path = tmp_path / "10-secrets.conf"
    path.write_text(
        "# synthetic fixture\n"
        f"GITHUB_TOKEN={OLD_CREDENTIAL}\n"
        f"HUB_ENROLLMENT_TOKENS={ENROLLMENT}\n",
        encoding="utf-8")
    path.chmod(0o600)
    return path


@pytest.fixture
def replace_failure_sitecustomize(tmp_path) -> Path:
    module_dir = tmp_path / "sitecustomize"
    module_dir.mkdir()
    (module_dir / "sitecustomize.py").write_text(
        "import os\n"
        "_real_replace = os.replace\n"
        "def _fail_replace(source, destination):\n"
        "    if os.environ.get('TEST_FAIL_OS_REPLACE') == '1':\n"
        "        raise OSError('synthetic os.replace failure')\n"
        "    return _real_replace(source, destination)\n"
        "os.replace = _fail_replace\n",
        encoding="utf-8")
    return module_dir


def run_refresh(old_file: Path, fake_mint: Path, *, expiry=None,
                scenario="success", obsolete_clock=None, mint_command=None,
                replace_failure_sitecustomize: Path | None = None) -> subprocess.CompletedProcess:
    if expiry is None:
        expiry = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat().replace("+00:00", "Z")
    env = os.environ.copy()
    env.update({
        "HUB_TOKEN_REFRESH_DROP": str(old_file),
        "HUB_TOKEN_REFRESH_MINT_COMMAND": mint_command or f"{sys.executable} {fake_mint}",
        "FAKE_MINT_EXPIRY": expiry,
        "FAKE_MINT_SCENARIO": scenario,
    })
    if replace_failure_sitecustomize is not None:
        existing_pythonpath = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(replace_failure_sitecustomize) + (
            os.pathsep + existing_pythonpath if existing_pythonpath else "")
        env["TEST_FAIL_OS_REPLACE"] = "1"
    if obsolete_clock is not None:
        env["HUB_TOKEN_REFRESH_NOW"] = obsolete_clock
    else:
        env.pop("HUB_TOKEN_REFRESH_NOW", None)
    env.pop("HUB_TOKEN_REFRESH_OWNER", None)
    return subprocess.run(["bash", str(SCRIPT)], env=env, text=True,
                          capture_output=True, timeout=10, check=False)


def assert_secret_free(result: subprocess.CompletedProcess) -> None:
    output = result.stdout + result.stderr
    assert OLD_CREDENTIAL not in output
    assert NEW_CREDENTIAL not in output
    assert ENROLLMENT not in output
    assert "synthetic-mint-diagnostic-must-not-escape" not in output


def test_successful_atomic_refresh_preserves_enrollment_and_mode(old_file, fake_mint):
    before_inode = old_file.stat().st_ino
    result = run_refresh(old_file, fake_mint)

    assert result.returncode == 0, result.stderr
    text = old_file.read_text(encoding="utf-8")
    assert f"GITHUB_TOKEN={NEW_CREDENTIAL}" in text
    assert "GITHUB_TOKEN_EXPIRES_AT=" in text
    assert f"HUB_ENROLLMENT_TOKENS={ENROLLMENT}" in text
    assert "# synthetic fixture" in text
    assert stat.S_IMODE(old_file.stat().st_mode) == 0o600
    assert old_file.stat().st_ino != before_inode, "file was truncated instead of renamed"
    assert list(old_file.parent.glob(".10-secrets.conf.*")) == []
    assert_secret_free(result)


def test_mint_failure_leaves_old_file_byte_identical(old_file, fake_mint):
    before = old_file.read_bytes()
    before_stat = old_file.stat()
    result = run_refresh(old_file, fake_mint, scenario="fail")

    assert result.returncode != 0
    assert "ERROR: mint failed" in result.stderr
    assert old_file.read_bytes() == before
    assert old_file.stat().st_ino == before_stat.st_ino
    assert old_file.stat().st_mtime_ns == before_stat.st_mtime_ns
    assert list(old_file.parent.glob(".10-secrets.conf.*")) == []
    assert_secret_free(result)


@pytest.mark.parametrize("expiry", ["__MISSING__", "not-a-time",
                                    "2020-01-01T00:00:00Z",
                                    "2026-11-30T13:00:00",
                                    "2026-11-30\nT13:00:00Z"])
def test_missing_invalid_or_expired_metadata_preserves_old_file(old_file, fake_mint, expiry):
    before = old_file.read_bytes()
    result = run_refresh(old_file, fake_mint, expiry=expiry)

    assert result.returncode != 0
    assert "expires_at" in result.stderr or "expired" in result.stderr
    assert old_file.read_bytes() == before
    assert list(old_file.parent.glob(".10-secrets.conf.*")) == []
    assert_secret_free(result)


@pytest.mark.parametrize("expiry", [
    "2099-01-01T00:00:00+00:99",
    "2099-01-01T00:00:00+24:00",
    "9999-12-31T23:59:59-23:59",
])
def test_invalid_or_unrepresentable_offsets_preserve_old_file(old_file, fake_mint, expiry):
    before = old_file.read_bytes()
    result = run_refresh(old_file, fake_mint, expiry=expiry)

    assert result.returncode != 0
    assert "expires_at" in result.stderr
    assert old_file.read_bytes() == before
    assert list(old_file.parent.glob(".10-secrets.conf.*")) == []
    assert_secret_free(result)


def test_expiry_is_canonicalized_to_utc_without_secret_output(old_file, fake_mint):
    future = (datetime.now(timezone.utc) + timedelta(minutes=5)).replace(microsecond=123456)
    source = future.astimezone(timezone(timedelta(hours=1))).isoformat()
    result = run_refresh(old_file, fake_mint, expiry=source,
                         obsolete_clock="0")

    assert result.returncode == 0, result.stderr
    expected = future.isoformat().replace("+00:00", "Z")
    assert f"GITHUB_TOKEN_EXPIRES_AT={expected}" in old_file.read_text()
    assert_secret_free(result)


def test_obsolete_clock_override_cannot_make_expired_successor_usable(old_file, fake_mint):
    expired = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    before = old_file.read_bytes()
    result = run_refresh(old_file, fake_mint, expiry=expired, obsolete_clock="0")
    assert result.returncode != 0
    assert "expired" in result.stderr
    assert old_file.read_bytes() == before
    assert_secret_free(result)


def test_invalid_utf8_mint_output_fails_without_raw_output(old_file, tmp_path):
    helper = tmp_path / "invalid_mint.py"
    helper.write_bytes(b"import sys\nsys.stdout.buffer.write(b'\\xff\\xfe')\n")
    before = old_file.read_bytes()
    result = run_refresh(old_file, helper)
    assert result.returncode != 0
    assert "malformed JSON" in result.stderr
    assert old_file.read_bytes() == before
    assert_secret_free(result)


def test_whitespace_only_mint_command_fails_without_debug_trace(old_file, fake_mint):
    before = old_file.read_bytes()
    result = run_refresh(old_file, fake_mint, mint_command="   \t")
    assert result.returncode != 0
    assert "mint command not configured" in result.stderr
    assert old_file.read_bytes() == before
    assert_secret_free(result)


def test_injected_replace_failure_preserves_old_complete_file(
    old_file, fake_mint, replace_failure_sitecustomize
):
    before = old_file.read_bytes()
    before_stat = old_file.stat()
    result = run_refresh(
        old_file, fake_mint,
        replace_failure_sitecustomize=replace_failure_sitecustomize,
    )

    assert result.returncode != 0
    assert "atomic replacement failed" in result.stderr
    assert old_file.read_bytes() == before
    assert old_file.stat().st_ino == before_stat.st_ino
    assert old_file.stat().st_mtime_ns == before_stat.st_mtime_ns
    assert list(old_file.parent.glob(".10-secrets.conf.*")) == []
    assert_secret_free(result)


def test_timer_has_a_successor_at_thirty_minutes_within_one_hour_lifetime():
    timer = TIMER.read_text(encoding="utf-8")
    match = __import__("re").search(r"^OnCalendar=\*:(\d{2}),(\d{2})$", timer,
                                    __import__("re").MULTILINE)
    assert match, "timer must declare two explicit half-hour calendar triggers"
    minutes = sorted(int(value) for value in match.groups())
    intervals = [((minutes[1] - minutes[0]) * 60),
                 ((60 - minutes[1] + minutes[0]) * 60)]
    token_lifetime = 3600
    assert intervals == [1800, 1800]
    assert max(intervals) < token_lifetime
    assert minutes[0] == 10, "first renewal after a :40 mint is :10, not expiry at :40"
    service = SERVICE.read_text(encoding="utf-8")
    assert "podman unshare" in service
    assert "restart" not in service.lower(), "successful refresh must not restart the hub"


def test_quadlet_directory_mount_exposes_atomic_successors():
    """A directory mount keeps atomic successor renames visible to the hub."""
    quadlet = DROPIN.read_text(encoding="utf-8")
    assert (".config/devgate-hub/credentials:/run/secrets/devgate-hub:ro,Z"
            in quadlet)
    assert ("HUB_GITHUB_TOKEN_FILE=/run/secrets/devgate-hub/token.env"
            in quadlet)
    assert "10-secrets.conf:/run/secrets" not in quadlet

"""Fail-closed, secret-safe diagnostics for the protected-store smoke."""
from contextlib import redirect_stderr
from io import StringIO
import os
import subprocess
from unittest.mock import patch

from tests import protected_store_smoke as smoke


def test_rootless_failure_reports_safe_runtime_diagnostics_only():
    stderr = StringIO()
    info = subprocess.CompletedProcess(
        args=["podman", "info"], returncode=125, stdout="false\n",
        stderr="rootless store unavailable; token=DO_NOT_PRINT_THIS_SECRET\n",
    )
    with (
        patch.object(smoke.shutil, "which", return_value="/usr/bin/podman"),
        patch.object(smoke, "run", return_value=info),
        patch.dict(os.environ, {"CONTAINER_HOST": "", "DOCKER_HOST": ""}, clear=False),
        redirect_stderr(stderr),
    ):
        assert smoke.host_smoke() == 2

    text = stderr.getvalue()
    assert "FAIL - podman must be rootless" in text
    assert f"euid={os.geteuid()}" in text
    assert "podman_bin=podman" in text
    assert "/usr/bin/" not in text
    assert "CONTAINER_HOST_set=False" in text
    assert "DOCKER_HOST_set=False" in text
    assert "info_exit=125" in text
    assert "rootless_result='false'" in text
    assert "rootless store unavailable" not in text
    assert "DO_NOT_PRINT_THIS_SECRET" not in text
    assert "stderr present" in text and "content redacted" in text

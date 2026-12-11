"""Execute each workflow's real credential resolver with synthetic inputs.

# spec: tier-01, tier-02
"""
from __future__ import annotations

import os
import re
import subprocess
import textwrap
from pathlib import Path

from tests.workflow_read import WorkflowReadError, read_workflow

ROOT = Path(__file__).parents[1]
SITES = {
    ".github/workflows/ci.yml": ("auth", "workflow"),
    ".github/workflows/spec-fleet.yml": ("auth", "workflow"),
    ".github/workflows/release.yml": ("auth", "workflow"),
    ".github/workflows/secret-fleet.yml": ("sweep-token", "default-only"),
}


def _step_shell(path: Path, step_id: str) -> str:
    text = path.read_text(encoding="utf-8")
    try:
        workflow = read_workflow(text)
    except WorkflowReadError:
        # release.yml has a scalar tag item (`- 'v*'`) outside the job section;
        # the shared reader intentionally rejects that unsupported trigger
        # shape. This test only needs the real job and step tree.
        jobs = text.split("\njobs:", 1)
        assert len(jobs) == 2
        workflow = read_workflow("jobs:" + jobs[1])
    for job in workflow.jobs.values():
        for step in job.get("steps", []) if isinstance(job, dict) else []:
            if isinstance(step, dict) and step.get("id") == step_id:
                run = step.get("run")
                assert isinstance(run, str), f"{path} {step_id} has no shell resolver"
                return textwrap.dedent(run)
    raise AssertionError(f"{path} has no {step_id} step")


def _clean_env(tmp_path: Path, token: str, output: Path, app_id: str = ""):
    # Do not inherit credentials, Git config selectors, proxy settings, or
    # arbitrary host state into a workflow simulation.
    home = tmp_path / "home"
    xdg = tmp_path / "xdg"
    home.mkdir(parents=True, exist_ok=True)
    xdg.mkdir(parents=True, exist_ok=True)
    return {"PATH": os.defpath, "HOME": str(home),
            "XDG_CONFIG_HOME": str(xdg),
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"),
            "APP_TOKEN": token, "APP_ID_SET": app_id,
            "DEFAULT_TOKEN": "synthetic-workflow", "WORKFLOW_TOKEN": "synthetic-workflow",
            "GITHUB_OUTPUT": str(output), "RUNNER_TEMP": str(tmp_path)}


def _run_block(path: Path, step_id: str, token: str, output: Path, tmp_path: Path, app_id: str = ""):
    shell = _step_shell(path, step_id)
    return subprocess.run(
        ["bash", "-euo", "pipefail", "-c", shell],
        env=_clean_env(tmp_path, token, output, app_id),
        # The step's cwd is the REPO ROOT, not the fixture: a promoted step
        # (`bash scripts/lane/credentialed-clone.sh`) resolves its script
        # relative to the workspace, exactly as Actions runs it. The
        # simulation's writable state is the whitelisted HOME/GITHUB_OUTPUT
        # under tmp_path — nothing writes to the cwd (FAIL-9C44A21B).
        cwd=ROOT,
        text=True, capture_output=True, check=False,
    )


def test_each_site_reports_deliberate_app_and_fallback_without_secret_bytes(tmp_path):
    for relative, (step_id, fallback_mode) in SITES.items():
        workflow = ROOT / relative
        app_out = tmp_path / (workflow.stem + "-app.out")
        result = _run_block(workflow, step_id, "synthetic-app", app_out, tmp_path)
        assert result.returncode == 0, (relative, result.stderr)
        assert "token_mode=app selection=deliberate tier=T1" in result.stdout
        app_output = app_out.read_text(encoding="utf-8")
        assert "token_mode=app" in app_output
        if relative.endswith("secret-fleet.yml"):
            assert "token=" not in app_output
            credentials = tmp_path / "home" / ".git-credentials"
            assert credentials.read_text(encoding="utf-8") == "https://x-access-token:synthetic-app@github.com\n"
            assert credentials.stat().st_mode & 0o777 == 0o600
        else:
            assert "token=synthetic-app" in app_output
        readback = "\n".join(line for line in result.stdout.splitlines()
                                if "::add-mask::" not in line)
        assert "synthetic-app" not in readback

        fallback_out = tmp_path / (workflow.stem + "-fallback.out")
        result = _run_block(workflow, step_id, "", fallback_out, tmp_path)
        assert result.returncode == 0, (relative, result.stderr)
        expected_mode = "workflow" if fallback_mode == "default-only" else fallback_mode
        assert f"token_mode={expected_mode} selection=fallback tier=T2" in result.stdout
        fallback_output = fallback_out.read_text(encoding="utf-8")
        assert f"token_mode={fallback_mode}" in fallback_output
        if relative.endswith("secret-fleet.yml"):
            assert "token=" not in fallback_output
            credentials = tmp_path / "home" / ".git-credentials"
            assert credentials.read_text(encoding="utf-8") == "https://x-access-token:synthetic-workflow@github.com\n"
            assert credentials.stat().st_mode & 0o777 == 0o600
        else:
            assert "token=synthetic-workflow" in fallback_output
        readback = "\n".join(line for line in result.stdout.splitlines()
                                if "::add-mask::" not in line)
        assert "synthetic-workflow" not in readback


def test_workflows_remove_unsupported_fixed_quota_claims_and_keep_fail_closed_contract():
    for relative in SITES:
        text = (ROOT / relative).read_text(encoding="utf-8")
        # The v1.7.1 promotion moved part of the fail-closed contract into the
        # lane scripts the workflow invokes: the contract is read where it
        # lives now — the workflow AND every lane script it calls.
        for lane in sorted(set(re.findall(r"scripts/lane/[A-Za-z0-9_-]+\.sh", text))):
            text += "\n" + (ROOT / lane).read_text(encoding="utf-8")
        assert "5,000 req/h" not in text and "1,000 req/h" not in text
        assert "DEVGATE_SWEEP_APP_ID is set but" in text
        assert "Failing closed" in text
        assert "configured App mint returned no token; refusing fallback" in text


def test_configured_app_with_empty_mint_fails_closed_at_each_site(tmp_path):
    for relative, (step_id, _fallback_mode) in SITES.items():
        result = _run_block(ROOT / relative, step_id, "", tmp_path / (Path(relative).stem + "-empty.out"), tmp_path, "configured")
        assert result.returncode != 0, relative
        assert "configured App mint returned no token" in result.stderr or "configured App mint returned no token" in result.stdout


def test_empty_workflow_token_fails_closed_at_each_site(tmp_path):
    for relative, (step_id, _fallback_mode) in SITES.items():
        path = ROOT / relative
        output = tmp_path / (Path(relative).stem + "-workflow-empty.out")
        env_token = ""  # _run_block's synthetic workflow token is replaced below
        shell = _step_shell(path, step_id)
        result = subprocess.run(["bash", "-euo", "pipefail", "-c", shell],
                                env={**_clean_env(tmp_path, "", output),
                                     "DEFAULT_TOKEN": "", "WORKFLOW_TOKEN": ""},
                                cwd=ROOT,  # the promoted lane script resolves from the workspace root
                                text=True, capture_output=True, check=False)
        assert result.returncode != 0, relative
        assert "workflow token is empty" in result.stderr or "workflow token is empty" in result.stdout


def test_spec_fleet_clean_report_cannot_be_green_on_t2(tmp_path):
    text = (ROOT / ".github/workflows/spec-fleet.yml").read_text(encoding="utf-8")
    tail = text.split("      - name: Fail loudly and route", 1)[1]
    match = re.search(r"python3 - \"\$REPORT\" <<'PY' \|\| rc=\$\?\n(?P<body>.*?)\n          PY", tail, re.S)
    assert match
    script = textwrap.dedent(match.group("body"))
    report = tmp_path / "report.json"
    report.write_text('{"states": {}, "repos": []}', encoding="utf-8")
    result = subprocess.run(["python3", "-", str(report)], input=script,
                            text=True, capture_output=True,
                            env=_clean_env(tmp_path, "", tmp_path / "out") | {"TOKEN_MODE": "workflow"},
                            cwd=tmp_path, check=False)
    assert result.returncode == 1
    assert "T2 repository-only token cannot claim full fleet reach" in result.stdout


def test_secret_fleet_t2_clean_scope_refusal_runs_before_route_api(tmp_path):
    shell = _step_shell(ROOT / ".github/workflows/secret-fleet.yml", "fail-route")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "hub_alert.py").write_text(
        "import sys\nprint('synthetic alert', sys.argv[1:])\n", encoding="utf-8")
    report = tmp_path / "fleet-report.json"
    report.write_text('{"coverage_complete": true, "drift": false, "advisory": false}', encoding="utf-8")
    shell = (shell.replace("${{ steps.generate.outcome }}", '"$GENERATE_RC"')
                  .replace("${{ steps.parity.outcome }}", '"$PARITY_RC"'))
    result = subprocess.run(["bash", "-euo", "pipefail", "-c", shell],
                            env={**_clean_env(tmp_path, "", tmp_path / "out"),
                                 "PATH": f"{os.defpath}:{scripts}",
                                 "MODE": "workflow", "APP_ID_SET": "",
                                 "GH_TOKEN": "synthetic-workflow",
                                 "SWEEP_RC": "0", "DRIFT_RC": "success",
                                 "GENERATE_RC": "success", "PARITY_RC": "success",
                                 "REPORT": str(report)},
                            cwd=tmp_path,
                            text=True, capture_output=True, check=False)
    assert result.returncode == 1
    assert "the full fleet was NOT covered" in result.stdout
    assert "synthetic alert" in result.stdout


def test_all_always_run_guards_reject_missing_selected_auth(tmp_path):
    sites = [
        (".github/workflows/spec-fleet.yml", "route-drift", 'echo "[auth] this step spends'),
        (".github/workflows/spec-fleet.yml", "route-fail", 'echo "[auth] this step spends'),
        (".github/workflows/secret-fleet.yml", "drift", '# Fills the report'),
        (".github/workflows/secret-fleet.yml", "commit-report", 'echo "[auth] this step spends'),
        (".github/workflows/secret-fleet.yml", "fail-route", 'echo "[fail] token_mode='),
    ]
    for index, (relative, step_id, boundary) in enumerate(sites):
        shell = _step_shell(ROOT / relative, step_id)
        guard = shell.split(boundary, 1)[0]
        for mode, token in (("", ""), ("workflow", "")):
            result = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", guard],
                env={**_clean_env(tmp_path / str(index), token, tmp_path / f"guard-{index}.out"),
                     "TOKEN_MODE": mode, "MODE": mode, "GH_TOKEN": token},
                cwd=tmp_path, text=True, capture_output=True, check=False)
            assert result.returncode != 0, (relative, step_id, mode)
            assert "auth unavailable" in result.stdout or "selected token is empty" in result.stdout

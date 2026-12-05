# // spec: rel-audit-01
"""DG02-U-094 qualification — runtime vulnerability classification through
the REAL `regression_check.py --pre-commit` exit path (batch-008 gap: "the
cited historical claim lacks a sealed row-bound receipt for the required
pre-commit exit behavior").

The npm registry is an isolated FAKE tool on PATH (`npm audit --json` emits a
scripted advisory document); every line of classification and exit-code
decision under test is the shipped code (`scripts/regression_audit.py`,
`scripts/regression_check.py`, `scripts/gate_common.exit_code_for`). The
scenario contract:

  direct runtime HIGH  -> blocking, --pre-commit exits 1
  dev-only path        -> warning, does not block (exit 0)
  effects chain into a runtime dependency -> blocking
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REGRESSION_CHECK = "scripts/regression_check.py"

_IGNORE = shutil.ignore_patterns(".git", "__pycache__", "node_modules",
                                 ".pytest_cache", "*.pyc")

_NPM_SHIM = r"""#!/usr/bin/env bash
# Isolated fake npm registry: `npm audit --json` emits the scripted advisory
# document; anything else is a no-op success.
if [ "$1" = "audit" ]; then
    cat "$FAKE_AUDIT_JSON"
    exit 0
fi
echo "npm $*" >> "$FAKE_REGISTRY_LOG"
exit 0
"""


def _vuln(name, severity, *, is_direct, effects, in_deps, in_dev):
    return {"name": name, "severity": severity, "isDirect": is_direct,
            "effects": effects, "via": [f"fake advisory for {name}"],
            "fixAvailable": False}


class AuditSandbox:
    """Consumer project (npm) with the framework vendored at .devgate/."""

    def __init__(self, td: Path, *, dependencies: dict, dev_dependencies: dict):
        self.td = td
        self.proj = td / "project"
        self.proj.mkdir()
        self.audit_json = td / "audit.json"
        self.log = td / "registry.log"
        self.log.write_text("")
        shutil.copytree(REPO, self.proj / ".devgate", ignore=_IGNORE,
                        dirs_exist_ok=True)
        (self.proj / "package.json").write_text(_dumps({
            "name": "consumer", "version": "1.0.0",
            "dependencies": dependencies,
            "devDependencies": dev_dependencies,
        }) + "\n")
        (self.proj / "README.md").write_text("audit sandbox\n")
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        self._git("add", ".")
        self._git("commit", "-qm", "init")
        self._git("tag", "-a", "v0.0.1", "-m", "base")
        (self.proj / "feature.txt").write_text("the change under review\n")
        self._git("add", ".")
        self._git("commit", "-qm", "feature")
        shim = td / "shim"
        shim.mkdir()
        (shim / "npm").write_text(_NPM_SHIM)
        (shim / "npm").chmod(0o755)
        self.shim = shim

    def _git(self, *args):
        return subprocess.run(["git", "-C", str(self.proj), *args],
                              check=True, capture_output=True)

    def set_advisories(self, vulnerabilities: dict):
        self.audit_json.write_text(
            '{"vulnerabilities": ' + _dumps(vulnerabilities) + "}\n")

    def run_pre_commit(self) -> subprocess.CompletedProcess:
        # The exact gate invocation deploy.sh's release path uses.
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)  # restricted env; roots resolve by layout
        env["PATH"] = f"{self.shim}{os.pathsep}{env.get('PATH', '')}"
        env["FAKE_AUDIT_JSON"] = str(self.audit_json)
        env["FAKE_REGISTRY_LOG"] = str(self.log)
        return subprocess.run(
            [sys.executable,
             str(self.proj / ".devgate" / REGRESSION_CHECK),
             "--all", "--pre-commit"],
            capture_output=True, text=True, timeout=300, env=env)


def _dumps(obj) -> str:
    import json
    return json.dumps(obj)


def _deps(*names) -> dict:
    return {n: "^1.0.0" for n in names}


class TestRelAudit01PreCommitExitPath(unittest.TestCase):
    def test_a_direct_runtime_high_is_blocking_and_exits_1(self):
        # Scenario "direct runtime HIGH": a HIGH advisory on a direct entry
        # in `dependencies` counts blocking and --pre-commit exits 1.
        with tempfile.TemporaryDirectory() as td:
            sb = AuditSandbox(Path(td), dependencies=_deps("lodash"),
                              dev_dependencies={})
            sb.set_advisories({"lodash": _vuln("lodash", "high", is_direct=True,
                                               effects=[], in_deps=True,
                                               in_dev=False)})
            proc = sb.run_pre_commit()
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("blocking", proc.stdout)
            self.assertIn("RUNTIME", proc.stdout)

    def test_a_dev_only_high_warns_and_does_not_block(self):
        # Scenario "dev-only path": reachable only through devDependencies —
        # a warning that does not block (exit 0).
        with tempfile.TemporaryDirectory() as td:
            sb = AuditSandbox(Path(td), dependencies={},
                              dev_dependencies=_deps("vite"))
            sb.set_advisories({"vite": _vuln("vite", "high", is_direct=True,
                                             effects=[], in_deps=False,
                                             in_dev=True)})
            proc = sb.run_pre_commit()
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("dev-only", proc.stdout)
            self.assertIn("0 blocking", proc.stdout)

    def test_an_effects_chain_into_a_runtime_dependency_is_blocking(self):
        # The requirement's dependent-in-effects clause: the vulnerable
        # package itself is transitive, but a dependent in `effects` is a
        # runtime dependency — runtime-reachable, blocking.
        with tempfile.TemporaryDirectory() as td:
            sb = AuditSandbox(Path(td), dependencies=_deps("express"),
                              dev_dependencies={})
            sb.set_advisories({
                "express": _vuln("express", "low", is_direct=True,
                                 effects=[], in_deps=True, in_dev=False),
                "leftpad": _vuln("leftpad", "high", is_direct=False,
                                 effects=["express"], in_deps=False,
                                 in_dev=False),
            })
            proc = sb.run_pre_commit()
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("blocking", proc.stdout)

    def test_a_dev_only_chain_never_blocks(self):
        # The counterpart: an effects chain that reaches ONLY devDependencies
        # stays a warning.
        with tempfile.TemporaryDirectory() as td:
            sb = AuditSandbox(Path(td), dependencies={},
                              dev_dependencies=_deps("vite"))
            sb.set_advisories({
                "vite": _vuln("vite", "low", is_direct=True, effects=[],
                              in_deps=False, in_dev=True),
                "esbuild": _vuln("esbuild", "high", is_direct=False,
                                 effects=["vite"], in_deps=False, in_dev=False),
            })
            proc = sb.run_pre_commit()
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("0 blocking", proc.stdout)

    def test_blocking_and_warning_outcomes_are_reported_together(self):
        # Both classes in one run: the blocking class dominates the exit code
        # and both are visible in the report.
        with tempfile.TemporaryDirectory() as td:
            sb = AuditSandbox(Path(td), dependencies=_deps("lodash"),
                              dev_dependencies=_deps("vite"))
            sb.set_advisories({
                "lodash": _vuln("lodash", "high", is_direct=True, effects=[],
                                in_deps=True, in_dev=False),
                "vite": _vuln("vite", "high", is_direct=True, effects=[],
                              in_deps=False, in_dev=True),
            })
            proc = sb.run_pre_commit()
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("1 blocking | 1 warning(s)", proc.stdout)
            self.assertIn("RUNTIME", proc.stdout)
            self.assertIn("dev-only", proc.stdout)


if __name__ == "__main__":
    unittest.main()

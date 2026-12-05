# // spec: rel-upload-01, rel-artifact-01, rel-target-01
"""DG02-U-090/091/093 qualification — publish leg, artifact contract and
release-gate targeting (batch-008 gaps).

Every control drives the REAL `scripts/deploy.sh` entry point in an isolated
sandbox (real git repos, real bare origin, real subprocesses). The registry
legs are isolated FAKE registry tools on PATH (a `python3` shim that owns
`-m twine` / `-m build`, a `gh` shim) — the client-side pipeline code under
test is real and the remote is scripted per scenario. Nothing here publishes
anything.

Row-bound to the sealed conjuncts:

  rel-upload-01   the failed-upload ABORT contract vs the observed retry;
                  one successful upload, failed upload, build failure,
                  partial/unknown remote outcomes, post-publish errors;
                  limits of what the client can prove are recorded in
                  evidence.md;
  rel-artifact-01 empty, missing-field and absent-contract cases, no vacuous
                  success;
  rel-target-01   every gate evaluates the CONSUMER diff (violations block
                  and name the project's file) and a dirty DevGate submodule
                  is irrelevant to the clean-tree check — independently.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEPLOY = "scripts/deploy.sh"

_IGNORE = shutil.ignore_patterns(".git", "__pycache__", "node_modules",
                                 ".pytest_cache", "*.pyc")

_PYTHON_SHIM = r"""#!/usr/bin/env bash
# Isolated fake registry tools: python3 owns `-m twine` and `-m build` here;
# every other python3 invocation passes through to the real interpreter.
if [ "$1" = "-m" ] && [ "$2" = "twine" ]; then
    shift 2
    SUB="$1"
    shift
    echo "twine $SUB $*" >> "$FAKE_REGISTRY_LOG"
    # Real twine fails when its file arguments do not exist ("No such file").
    for arg in "$@"; do
        if [ ! -e "$arg" ]; then
            echo "fake-registry: no such file: $arg" >&2
            exit 1
        fi
    done
    case "$FAKE_TWINE_MODE" in
        success)
            echo "fake-registry: accepted $*" >> "$FAKE_REGISTRY_LOG"
            exit 0 ;;
        fail)
            echo "fake-registry: upload rejected" >&2
            exit 1 ;;
        partial)
            # Bytes may already be on the remote: the client cannot know.
            echo "remote-received-bytes" > "$FAKE_REMOTE_STATE"
            echo "fake-registry: connection lost mid-upload" >&2
            exit 1 ;;
    esac
    exit 1
fi
if [ "$1" = "-m" ] && [ "$2" = "build" ]; then
    echo "build" >> "$FAKE_REGISTRY_LOG"
    if [ "$FAKE_BUILD_MODE" = "fail" ]; then
        echo "fake build failure" >&2
        exit 1
    fi
    mkdir -p dist
    printf 'fake wheel payload\n' > "dist/widget-$FAKE_VERSION.whl"
    tar -czf "dist/widget-$FAKE_VERSION.tar.gz" -C "$FAKE_PAYLOAD_DIR" widget
    exit 0
fi
exec "__REAL_PYTHON__" "$@"
"""

_GH_SHIM = r"""#!/usr/bin/env bash
echo "gh $*" >> "$FAKE_REGISTRY_LOG"
if [ "$FAKE_GH_MODE" = "fail" ]; then
    echo "fake gh failure" >&2
    exit 1
fi
echo "https://fake.invalid/release/$TAG"
exit 0
"""


class DeploySandbox:
    """A consumer project with the framework vendored at .devgate/ — the
    layout contract deploy.sh resolves its PROJECT_ROOT from."""

    def __init__(self, td: Path, *, with_contract: str = None,
                 consumer_files: dict = None, submodule: bool = False):
        self.td = td
        self.proj = td / "project"
        self.proj.mkdir()
        self.remote = td / "remote.git"
        self.log = td / "registry.log"
        self.remote_state = td / "remote-state.txt"
        self.payload = td / "payload"
        (self.payload / "widget").mkdir(parents=True)
        (self.payload / "widget" / "__init__.py").write_text("# widget\n")
        self.log.write_text("")
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "t@t")
        self._git("config", "user.name", "t")
        self._git("config", "maintenance.auto", "false")
        self._git("config", "gc.auto", "0")
        if submodule:
            self._install_devgate_submodule()
        else:
            self._install_devgate_copy()
        (self.proj / "README.md").write_text("sandbox consumer project\n")
        (self.proj / ".gitignore").write_text("__pycache__/\ndist/\n")
        (self.proj / "pyproject.toml").write_text(
            '[project]\nname = "widget"\nversion = "1.0.0"\n\n'
            '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
        (self.proj / "tests").mkdir()
        (self.proj / "tests" / "test_smoke.py").write_text(
            "def test_ok():\n    assert True\n")
        (self.proj / "scripts").mkdir()
        (self.proj / "scripts" / "release_preflight.sh").write_text(
            "#!/usr/bin/env bash\nexit 0\n")
        if with_contract is not None:
            contract = self.proj / ".devgate" / ".guardrails" / \
                "release-artifact-contract.json"
            contract.write_text(with_contract, encoding="utf-8")
        for rel, data in (consumer_files or {}).items():
            fp = self.proj / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(data, encoding="utf-8")
        self._git("add", ".")
        self._git("commit", "-qm", "init")
        # Base tag: deploy's regression gate scopes to changes since the last
        # tag, so the sandbox's release change is the only scanned scope.
        self._git("tag", "-a", "v0.0.1", "-m", "base")
        subprocess.run(["git", "init", "--bare", "-q", str(self.remote)],
                       check=True, capture_output=True)
        self._git("remote", "add", "origin", str(self.remote))
        self._git("push", "-q", "-u", "origin", "main", "--tags")
        self._make_shims()

    def _git(self, *args):
        return subprocess.run(["git", "-C", str(self.proj), *args],
                              check=True, capture_output=True)

    def _install_devgate_copy(self):
        shutil.copytree(REPO, self.proj / ".devgate", ignore=_IGNORE,
                        dirs_exist_ok=True)

    def _install_devgate_submodule(self):
        # The real consumer layout: DevGate is a SUBMODULE of the project.
        src = self.td / "devgate-src"
        shutil.copytree(REPO, src, ignore=_IGNORE, dirs_exist_ok=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(src)],
                       check=True, capture_output=True)
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        subprocess.run(["git", "-C", str(src), "add", "."], check=True,
                       capture_output=True, env=env)
        subprocess.run(["git", "-C", str(src), "commit", "-qm", "vendor"],
                       check=True, capture_output=True, env=env)
        subprocess.run(["git", "-c", "protocol.file.allow=always", "-C",
                        str(self.proj), "submodule", "add", "-q",
                        str(src), ".devgate"], check=True,
                       capture_output=True, env=env)

    def _make_shims(self):
        shim = self.td / "shim"
        shim.mkdir()
        real_python = sys.executable
        (shim / "python3").write_text(
            _PYTHON_SHIM.replace("__REAL_PYTHON__", real_python))
        (shim / "gh").write_text(_GH_SHIM)
        for name in ("python3", "gh"):
            (shim / name).chmod(0o755)
        self.shim = shim

    def commit_release_change(self, files: dict = None):
        for rel, data in (files or {}).items():
            fp = self.proj / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(data, encoding="utf-8")
        self._git("add", ".")
        self._git("commit", "-qm", "release change")

    def deploy(self, *, twine="success", build="ok", gh="ok",
               version="1.2.3") -> subprocess.CompletedProcess:
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)  # restricted env; roots passed explicitly
        env["PATH"] = f"{self.shim}{os.pathsep}{env.get('PATH', '')}"
        env.update({
            "FAKE_REGISTRY_LOG": str(self.log),
            "FAKE_REMOTE_STATE": str(self.remote_state),
            "FAKE_PAYLOAD_DIR": str(self.payload),
            "FAKE_TWINE_MODE": twine, "FAKE_BUILD_MODE": build,
            "FAKE_GH_MODE": gh, "FAKE_VERSION": version,
        })
        return subprocess.run(
            ["bash", str(self.proj / ".devgate" / DEPLOY), version],
            capture_output=True, text=True, timeout=300, env=env)

    def registry_log(self) -> str:
        return self.log.read_text(encoding="utf-8")

    def upload_count(self) -> int:
        return sum(1 for line in self.registry_log().splitlines()
                   if line.startswith("twine upload"))

    def pyproject_version(self) -> str:
        for line in (self.proj / "pyproject.toml").read_text().splitlines():
            if line.startswith("version"):
                return line.split("=", 1)[1].strip().strip('"')
        return ""


def _pip_sandbox(td: Path, **kw) -> DeploySandbox:
    return DeploySandbox(td, **kw)


# --- rel-upload-01 ----------------------------------------------------------

class TestRelUpload01(unittest.TestCase):
    def test_a_successful_publish_uploads_exactly_once(self):
        # Scenario "successful PyPI publish": one upload attempt, no second
        # upload of the same artifact, and the pipeline continues to the
        # release step (exit 0 only when every post-publish step succeeded).
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy(twine="success", gh="ok")
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)
            self.assertEqual(sb.upload_count(), 1, sb.registry_log())
            self.assertIn("PUBLISHED v1.2.3", proc.stdout)
            self.assertIn("gh release", sb.registry_log())

    def test_a_failed_upload_aborts_the_pipeline_without_a_retry(self):
        # The failed-upload abort contract: a failed upload aborts the
        # pipeline — no build-and-retry second upload attempt.
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy(twine="fail", gh="ok")
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(sb.upload_count(), 1, sb.registry_log())
            self.assertNotIn("PUBLISHED", proc.stdout)

    def test_a_build_failure_publishes_nothing(self):
        # Scenario "failed build": no upload is attempted and the pipeline
        # exits non-zero.
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy(twine="success", build="fail", gh="ok")
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(sb.upload_count(), 0, sb.registry_log())
            self.assertNotIn("PUBLISHED", proc.stdout)

    def test_a_partial_remote_outcome_is_aborted_and_never_claimed_clean(self):
        # Ambiguous remote outcome: the fake registry received bytes and then
        # failed. The client cannot prove the remote state — it must abort,
        # attempt no second upload, and not claim that nothing was published.
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy(twine="partial", gh="ok")
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(sb.upload_count(), 1, sb.registry_log())
            self.assertTrue(Path(td, "remote-state.txt").exists())
            combined = proc.stdout + proc.stderr
            self.assertRegex(combined, r"(?i)(unknown|partial)")
            self.assertNotIn("PUBLISHED", proc.stdout)

    def test_a_post_publish_error_exits_non_zero(self):
        # Exit status 0 ONLY when the publish fully succeeded AND every
        # post-publish step succeeded: a GitHub-release failure after a
        # successful upload must be fatal.
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy(twine="success", gh="fail")
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(sb.upload_count(), 1, sb.registry_log())
            self.assertNotIn("PUBLISHED", proc.stdout)


# --- rel-artifact-01 --------------------------------------------------------

class TestRelArtifact01(unittest.TestCase):
    def test_an_empty_must_contain_fails_as_misconfigured(self):
        # Scenario "empty contract": deploy.sh exits 1 naming the contract.
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td), with_contract=(
                '{"artifact_glob": "*.tar.gz", "must_contain": []}\n'))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy()
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("release-artifact-contract.json",
                          proc.stdout + proc.stderr)
            self.assertIn("misconfigured", proc.stdout + proc.stderr)
            self.assertEqual(sb.upload_count(), 0, sb.registry_log())

    def test_a_missing_must_contain_field_fails_as_misconfigured(self):
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td), with_contract=(
                '{"artifact_glob": "*.tar.gz"}\n'))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy()
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            combined = proc.stdout + proc.stderr
            self.assertIn("release-artifact-contract.json", combined)
            self.assertIn("misconfigured", combined)
            self.assertEqual(sb.upload_count(), 0, sb.registry_log())

    def test_an_absent_contract_prints_the_skip_notice_and_continues(self):
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy()
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("no release-artifact-contract.json — skipping "
                          "artifact verify", proc.stdout)
            self.assertEqual(sb.upload_count(), 1, sb.registry_log())

    def test_a_contract_with_a_missing_entry_refuses_to_publish(self):
        # No vacuous success: the artifact verify must actually verify.
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td), with_contract=(
                '{"artifact_glob": "dist/*.tar.gz", "entry_prefix": "", '
                '"must_contain": ["widget/NOT-THERE.py"]}\n'))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy()
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("MISSING", proc.stdout + proc.stderr)
            self.assertEqual(sb.upload_count(), 0, sb.registry_log())

    def test_a_satisfied_contract_publishes_once(self):
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td), with_contract=(
                '{"artifact_glob": "dist/*.tar.gz", "entry_prefix": "", '
                '"must_contain": ["widget/__init__.py"]}\n'))
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy()
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("artifact verify OK.", proc.stdout)
            self.assertEqual(sb.upload_count(), 1, sb.registry_log())


# --- rel-target-01 ----------------------------------------------------------

class TestRelTarget01(unittest.TestCase):
    def test_a_consumer_violation_blocks_the_deploy_naming_the_projects_file(self):
        # Scenario "consumer violation blocks deploy": a blocking finding in
        # the CONSUMER's tree aborts before the version bump and names the
        # project's file, even though the DevGate submodule is clean. The
        # violation lands in the release diff — the gate must evaluate the
        # consumer's DIFF.
        big = "\n".join(f"VALUE_{i} = {i}" for i in range(520)) + "\n"
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td))
            sb.commit_release_change({"feature.txt": "the release\n",
                                      "src/big.py": big})
            proc = sb.deploy()
            combined = proc.stdout + proc.stderr
            self.assertEqual(proc.returncode, 1, combined)
            self.assertIn("src/big.py", combined)
            self.assertIn("aborting deploy", combined)
            self.assertEqual(sb.pyproject_version(), "1.0.0", combined)
            self.assertEqual(sb.upload_count(), 0, sb.registry_log())

    def test_a_consumer_pattern_violation_blocks_the_scan_gate(self):
        # The tree-scan gate also targets the CONSUMER's tree: the violation
        # is in the consumer's committed source (outside the release diff, so
        # the diff-scoped regression gate sees only feature.txt).
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td), consumer_files={
                "src/danger.js": 'export const x = eval("rm -rf " + x);\n'})
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy()
            combined = proc.stdout + proc.stderr
            self.assertEqual(proc.returncode, 1, combined)
            self.assertIn("guardrails scan failed", combined)
            self.assertEqual(sb.upload_count(), 0, sb.registry_log())

    def test_dirty_submodule_state_is_irrelevant_to_the_clean_tree_check(self):
        # Scenario "submodule state is irrelevant": the DevGate SUBMODULE has
        # uncommitted changes while the project is clean — the clean-tree
        # check evaluates the project and proceeds. The run continues through
        # every gate to the publish leg (the fake registry records the one
        # upload; nothing real is published) and stops at the failed GitHub
        # release step.
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td), submodule=True)
            dirty = sb.proj / ".devgate" / "README.md"
            dirty.write_text(dirty.read_text(encoding="utf-8") +
                             "\ndirty submodule content\n", encoding="utf-8")
            sb.commit_release_change({"feature.txt": "the release\n"})
            proc = sb.deploy(gh="fail")
            combined = proc.stdout + proc.stderr
            self.assertIn("git tree clean.", combined)
            self.assertIn("running gate: regression", combined)
            self.assertNotIn("unstaged changes", combined)
            self.assertEqual(sb.upload_count(), 1, sb.registry_log())

    def test_a_dirty_submodule_does_not_mask_a_consumer_violation(self):
        # The submodule cases are exercised independently — its dirt is
        # irrelevant in BOTH directions: the project's own violation still
        # blocks.
        big = "\n".join(f"VALUE_{i} = {i}" for i in range(520)) + "\n"
        with tempfile.TemporaryDirectory() as td:
            sb = _pip_sandbox(Path(td), submodule=True)
            dirty = sb.proj / ".devgate" / "README.md"
            dirty.write_text(dirty.read_text(encoding="utf-8") +
                             "\ndirty submodule content\n", encoding="utf-8")
            sb.commit_release_change({"feature.txt": "the release\n",
                                      "src/big.py": big})
            proc = sb.deploy()
            combined = proc.stdout + proc.stderr
            self.assertEqual(proc.returncode, 1, combined)
            self.assertIn("src/big.py", combined)
            self.assertEqual(sb.upload_count(), 0, sb.registry_log())


# --- rel-target-01: every gate evaluates the consumer's DIFF -----------------

class TestRelTarget01DiffScope(unittest.TestCase):
    """The regression gate's per-file channels (prevention patterns, known-bug
    paths) must evaluate the CONSUMER's release diff — the committed range
    deploy.sh's `regression_check --all --pre-commit` scopes to — not just the
    index/worktree remainder."""

    def _repo_with(self, files: dict) -> Path:
        td = Path(tempfile.mkdtemp(prefix="dg-diffscope-"))
        self.addCleanup(lambda: shutil.rmtree(td, ignore_errors=True))
        proj = td / "project"
        shutil.copytree(REPO, proj / ".devgate", ignore=_IGNORE,
                        dirs_exist_ok=True)
        (proj / "README.md").write_text("consumer\n")
        subprocess.run(["git", "init", "-q", "-b", "main", str(proj)],
                       check=True, capture_output=True)
        for args in (("config", "user.email", "t@t"), ("config", "user.name", "t")):
            subprocess.run(["git", "-C", str(proj), *args], check=True,
                           capture_output=True)
        subprocess.run(["git", "-C", str(proj), "add", "."], check=True,
                       capture_output=True)
        subprocess.run(["git", "-C", str(proj), "commit", "-qm", "init"],
                       check=True, capture_output=True)
        subprocess.run(["git", "-C", str(proj), "tag", "-a", "v0.0.1", "-m", "base"],
                       check=True, capture_output=True)
        for rel, data in files.items():
            fp = proj / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(data, encoding="utf-8")
        subprocess.run(["git", "-C", str(proj), "add", "."], check=True,
                       capture_output=True)
        subprocess.run(["git", "-C", str(proj), "commit", "-qm", "release change"],
                       check=True, capture_output=True)
        return proj

    def _run_regression(self, proj: Path) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)  # restricted env; roots resolve by layout
        return subprocess.run(
            [sys.executable, str(proj / ".devgate" / "scripts" /
                                  "regression_check.py"), "--all", "--pre-commit"],
            capture_output=True, text=True, timeout=300, env=env)

    def test_a_pattern_violation_in_the_release_diff_blocks_the_gate(self):
        # A Dockerfile is not in the tree scanner's source set, so the DIFF
        # channel is its only enforcement path — and the release diff is
        # committed. If the gate does not evaluate that diff it prints a
        # clean pass over nothing (vacuous green).
        proj = self._repo_with({"Dockerfile": "FROM node:latest\n"})
        proc = self._run_regression(proj)
        combined = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 1, combined)
        self.assertIn("Docker: latest tag in production", combined)
        self.assertIn("Dockerfile", combined)

    def test_a_clean_release_diff_passes_the_same_gate(self):
        proj = self._repo_with({"docs/notes.md": "plain prose release note\n"})
        proc = self._run_regression(proj)
        combined = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, combined)

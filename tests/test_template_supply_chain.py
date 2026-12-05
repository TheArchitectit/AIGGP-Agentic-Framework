# // spec: ci-sec-01, mon-sec-02, fleet-add-01, ci-run-01, ci-match-01, ci-self-01, doc-version-01, doc-overlay-01, fw-ci-01, fw-ci-02, fw-ci-03, rule-behavior-01
"""Supply-chain audit tests for shipped templates (audit C-layer):

- every `uses:` in templates/ and the framework's own workflows is pinned to a
  40-hex commit SHA (mutable tags are rejected);
- Containerfile FROM lines are digest-pinned; no `:latest` image references;
- the two quadlets declare the canonical secrets mechanism
  (`EnvironmentFile=`), and no doc instructs a raw env file inside a
  `.container.d/` drop-in (the unparseable form).
"""
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATES = REPO / "templates"
WORKFLOWS = REPO / ".github" / "workflows"

USES_RE = re.compile(r"uses:\s*(\S+)")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class TestActionPinning(unittest.TestCase):
    def _uses_lines(self):
        files = list(TEMPLATES.rglob("*.yml")) + list(WORKFLOWS.glob("*.yml")) \
            + list(WORKFLOWS.glob("*.yaml"))
        for f in files:
            for i, line in enumerate(f.read_text().splitlines(), 1):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                m = USES_RE.search(line)
                if m:
                    yield f, i, m.group(1)

    def test_every_uses_is_sha_pinned(self):
        offenders = []
        for f, i, ref in self._uses_lines():
            if "@" not in ref:
                offenders.append(f"{f.relative_to(REPO)}:{i} {ref} (no ref)")
                continue
            _, _, rev = ref.rpartition("@")
            if not SHA_RE.match(rev):
                offenders.append(f"{f.relative_to(REPO)}:{i} {ref} (mutable ref)")
        self.assertEqual(offenders, [],
                         "actions must be pinned by 40-hex SHA:\n" +
                         "\n".join(offenders))


class TestImagePinning(unittest.TestCase):
    def test_no_latest_tags_in_templates(self):
        offenders = []
        for f in list(TEMPLATES.rglob("*.container")) + \
                list(TEMPLATES.rglob("Containerfile")) + \
                list(TEMPLATES.rglob("*.yml")):
            for i, line in enumerate(f.read_text().splitlines(), 1):
                s = line.strip()
                if s.startswith("#"):
                    continue
                if s.startswith("Image=") or s.startswith("FROM "):
                    if ":latest" in s:
                        offenders.append(f"{f.relative_to(REPO)}:{i} {s}")
        self.assertEqual(offenders, [], "no :latest image refs:\n" +
                         "\n".join(offenders))

    def test_containerfile_froms_are_digest_pinned(self):
        offenders = []
        for f in TEMPLATES.rglob("Containerfile"):
            for i, line in enumerate(f.read_text().splitlines(), 1):
                if line.strip().startswith("FROM "):
                    if "@sha256:" not in line:
                        offenders.append(f"{f.relative_to(REPO)}:{i} {line.strip()}")
        self.assertEqual(offenders, [], "FROMs must be digest-pinned:\n" +
                         "\n".join(offenders))


class TestCanonicalSecretsMechanism(unittest.TestCase):
    def test_quadlets_declare_environment_file(self):
        for name in ("runner/self-hosted-runner.container",
                     "runner-monitor/devgate-hub.container"):
            text = (TEMPLATES / name).read_text()
            self.assertIn("EnvironmentFile=", text,
                          f"{name} must declare the secrets env file")

    def test_docs_do_not_instruct_raw_env_in_container_d(self):
        """The old instructions wrote a bare `RUNNER_TOKEN=` file into
        `.container.d/` — a quadlet drop-in is INI, so the file never parsed.
        The canonical form is the quadlet's EnvironmentFile=."""
        offenders = []
        for f in Path(REPO / "docs").rglob("*.md"):
            text = f.read_text()
            for i, line in enumerate(text.splitlines(), 1):
                if ".container.d" in line and "drop-in" in line:
                    if "not a" in line or "NOT a" in line or "expects" in line:
                        continue  # explanatory mention, not an instruction
                    offenders.append(f"{f.relative_to(REPO)}:{i} {line.strip()}")
        self.assertEqual(offenders, [],
                         "docs must not instruct raw env files in drop-ins:\n" +
                         "\n".join(offenders))


class TestFleetAddRunnerWalkthrough(unittest.TestCase):
    """fleet-add-01: documented N+1th runner procedure."""

    def test_add_a_runner_walkthrough_and_discoverability(self):
        walkthrough = TEMPLATES / "runner" / "add-a-runner.md"
        readme = TEMPLATES / "runner" / "README.md"
        self.assertTrue(walkthrough.is_file(), "templates/runner/add-a-runner.md missing")
        self.assertIn("add-a-runner.md", readme.read_text(encoding="utf-8"),
                      "templates/runner/README.md must link to add-a-runner.md")
        text = walkthrough.read_text(encoding="utf-8")
        self.assertIn("https://", text)
        self.assertIn("SSH", text)
        self.assertIn("EnvironmentFile", text)
        self.assertIsNone(
            re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text),
            "add-a-runner.md must not contain literal IPv4 addresses")


class TestCiTemplateAndFrameworkContracts(unittest.TestCase):
    """ci-run-01, ci-match-01, ci-self-01, fw-ci-01, fw-ci-02, fw-ci-03."""

    def test_drift_scan_and_gates_templates_run_named_gates(self):
        drift = (TEMPLATES / "github-workflows" / "drift-scan.yml").read_text(encoding="utf-8")
        self.assertIn("fetch-depth: 0", drift)
        self.assertIn("typescript@5", drift)
        self.assertIn("NOT_RUN", drift)
        compliance = (TEMPLATES / "github-workflows" / "guardrails-compliance.yml").read_text(encoding="utf-8")
        self.assertIn("environment.yml", compliance)
        self.assertIn(".env.example", compliance)

    def test_framework_ci_runs_suite_and_gates(self):
        ci = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
        for needle in ("pytest", "run-tests.mjs", "guardrails-scan.mjs",
                       "semantic-scan.mjs", "failure_registry_check.py",
                       "regression_check.py", "--fail-if-empty"):
            self.assertIn(needle, ci, f"ci.yml missing {needle}")


# === DG02-U-023 / DG02-U-024 — ci-run-01 and ci-match-01, behavioral ========
#
# The sealed DG-02 disposition recorded for both rows: "current templates and
# shared test file exist, but the invalid citation does not connect them to
# this row" (citation provenance — the lead's closure bundle) and "aggregate
# test result is not isolated row-specific behavior proof". The shared test
# file's earlier nodes are presence checks; these controls execute the SHIPPED
# template step bodies against fixture trees, so the row's clauses rest on
# behavior, not substrings.

import os  # noqa: E402
import tempfile  # noqa: E402


def _step_run_block(template: Path, step_name: str) -> str:
    """Extract one step's `run: |` body verbatim from a workflow template."""
    lines = template.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.strip() == f"- name: {step_name}":
            for run_index in range(index, len(lines)):
                if lines[run_index].strip() == "run: |":
                    indent = len(lines[run_index]) - len(lines[run_index].lstrip()) + 2
                    body = []
                    for raw in lines[run_index + 1:]:
                        if raw.strip() and len(raw) - len(raw.lstrip()) < indent:
                            break
                        body.append(raw[indent:] if raw.strip() else "")
                    return "\n".join(body)
            break
    raise AssertionError(f"no run: | block for step {step_name!r} in {template}")


def _bash(body: str, cwd: Path, extra_env: dict | None = None):
    from tests.platform_caps import require_bash
    require_bash("the shipped template step bodies are bash blocks")
    env = os.environ.copy()
    env.update(extra_env or {})
    return subprocess.run(["bash", "-c", body], cwd=str(cwd),
                          capture_output=True, text=True, env=env, timeout=60)


def _git_fixture(root: Path, files: dict[str, str]) -> Path:
    """A committed git repo (caller owns the directory) holding the given
    path->content files."""
    for rel, content in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "baseline"], check=True)
    return root


FORBIDDEN_STEP = _step_run_block(
    TEMPLATES / "github-workflows" / "guardrails-compliance.yml",
    "Check for forbidden file changes")
GATE_SUITE_STEP = _step_run_block(
    TEMPLATES / "github-workflows" / "drift-scan.yml",
    "Run gate suite (full tree)")


class TestCiMatchForbiddenFilesBehavior(unittest.TestCase):
    """ci-match-01 (DG02-U-024): the blocking check matches what it describes,
    executed through the SHIPPED step body in templates/github-workflows/
    guardrails-compliance.yml — exact names and extensions, the documented
    exception files allowed, and unrelated paths never matched."""

    def _commit_over(self, root: Path, files: dict[str, str]):
        for rel, content in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "change"],
                       check=True)

    def test_environment_yml_is_not_env_and_does_not_fire(self):
        with tempfile.TemporaryDirectory() as td:
            root = _git_fixture(Path(td), {"README.md": "fixture\n"})
            self._commit_over(root, {"config/environment.yml": "name: conda\n"})
            result = _bash(FORBIDDEN_STEP, root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("No forbidden files in changes.", result.stdout)
            self.assertNotIn("FORBIDDEN FILES DETECTED", result.stdout)

    def test_a_tracked_env_file_fails_the_job(self):
        with tempfile.TemporaryDirectory() as td:
            root = _git_fixture(Path(td), {"README.md": "fixture\n"})
            self._commit_over(root, {".env": "SECRET=hunter2\n"})
            result = _bash(FORBIDDEN_STEP, root)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("FORBIDDEN FILES DETECTED", result.stdout)
            self.assertIn(".env", result.stdout)

    def test_the_documented_exception_files_are_allowed(self):
        for name in (".env.example", ".env.template", ".env.sample"):
            with self.subTest(name=name):
                with tempfile.TemporaryDirectory() as td:
                    root = _git_fixture(Path(td), {"README.md": "fixture\n"})
                    self._commit_over(root, {name: "KEY=value\n"})
                    result = _bash(FORBIDDEN_STEP, root)
                    self.assertEqual(result.returncode, 0,
                                     f"{name} is a documented exception: "
                                     + result.stdout + result.stderr)

    def test_the_real_name_in_a_nested_directory_still_fires(self):
        with tempfile.TemporaryDirectory() as td:
            root = _git_fixture(Path(td), {"README.md": "fixture\n"})
            self._commit_over(root, {"config/.env": "SECRET=hunter2\n"})
            result = _bash(FORBIDDEN_STEP, root)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("config/.env", result.stdout)


class TestCiRunGateSuiteBehavior(unittest.TestCase):
    """ci-run-01 (DG02-U-023): every gate the template names actually runs and
    reports in the summary, and a failing gate fails the job — executed through
    the SHIPPED drift-scan.yml step body with stub gate scripts."""

    def _fixture(self, tmp: Path) -> Path:
        (tmp / ".devgate" / "scripts").mkdir(parents=True)
        (tmp / ".devgate" / "scripts" / "guardrails-scan.mjs").write_text(
            "process.exit(process.env.DG_STUB_FAIL === 'guardrails' ? 1 : 0);\n")
        (tmp / ".devgate" / "scripts" / "semantic-scan.mjs").write_text(
            "process.exit(process.env.DG_STUB_FAIL === 'semantic' ? 1 : 0);\n")
        (tmp / ".devgate" / "scripts" / "regression_check.py").write_text(
            "import os, sys\n"
            "sys.exit(1 if os.environ.get('DG_STUB_FAIL') == 'regression' else 0)\n")
        (tmp / ".devgate" / "scripts" / "silent-success-scan.sh").write_text(
            '[ "$DG_STUB_FAIL" = "silent-success" ] && exit 1\nexit 0\n')
        return tmp

    def test_every_named_gate_reports_in_the_summary_and_a_failure_fails_the_job(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(Path(td))
            summary = root / "summary.md"
            ok = _bash(GATE_SUITE_STEP, root,
                       {"GITHUB_STEP_SUMMARY": str(summary),
                        "NEEDS_CRONS": ""})
            ok_summary = summary.read_text(encoding="utf-8")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        for gate in ("guardrails", "semantic", "regression", "silent-success"):
            self.assertRegex(ok_summary, rf"\| {gate} \| (PASS|FAIL|NOT_RUN) \|",
                             f"every named gate must report a state in the "
                             f"summary (ci-run-01): {ok_summary}")

        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(Path(td))
            summary = root / "summary.md"
            bad = _bash(GATE_SUITE_STEP, root,
                        {"GITHUB_STEP_SUMMARY": str(summary),
                         "NEEDS_CRONS": "",
                         "DG_STUB_FAIL": "semantic"})
            bad_summary = summary.read_text(encoding="utf-8")
        self.assertEqual(bad.returncode, 1,
                         "a failing named gate must fail the job: "
                         + bad.stdout + bad.stderr)
        self.assertIn("| semantic | FAIL |", bad_summary)
        self.assertIn("| guardrails | PASS |", bad_summary)
        self.assertIn("| regression | PASS |", bad_summary)
        self.assertIn("| silent-success | PASS |", bad_summary)

    def test_the_scan_job_fetches_full_history_and_installs_the_parser_before_the_gates(self):
        """Structural-semantic (parsed YAML, not substrings): the checkout
        requests the full history the real tag-window diff needs, and the
        typescript@5 install step precedes the gate-suite step."""
        try:
            import yaml
        except ImportError:  # pragma: no cover - named, never silent
            self.skipTest("NOT_RUN: PyYAML unavailable for the structural parse")
        doc = yaml.safe_load(
            (TEMPLATES / "github-workflows" / "drift-scan.yml").read_text(encoding="utf-8"))
        steps = doc["jobs"]["drift-scan"]["steps"]
        names = [s.get("name", "") for s in steps]
        checkout = next(s for s in steps if str(s.get("uses", "")).startswith("actions/checkout"))
        self.assertEqual(checkout.get("with", {}).get("fetch-depth"), 0,
                         "the regression arm diffs the real tag window")
        install_idx = next(i for i, n in enumerate(names)
                           if "typescript@5" in n)
        gates_idx = next(i for i, n in enumerate(names)
                         if "Run gate suite" in n)
        self.assertLess(install_idx, gates_idx,
                        "the semantic arm's parser is installed before the gates run")


class TestDocTruthAndBehaviorRuleContracts(unittest.TestCase):
    """doc-version-01, doc-overlay-01, rule-behavior-01."""

    def test_version_and_changelog_agreement(self):
        ver = (REPO / "VERSION").read_text(encoding="utf-8").strip()
        changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertTrue(ver, "VERSION must be non-empty")
        self.assertIn(f"## [{ver}]", changelog,
                      "VERSION must have its own CHANGELOG release section")
        self.assertNotIn("intentionally disagree", changelog,
                         "doc-version-01 forbids version artifacts that "
                         "deliberately disagree")
        gate = REPO / "scripts" / "check_version_truth.py"
        proc = subprocess.run(
            [sys.executable, str(gate), "--repo", str(REPO)],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0,
                         f"version-truth gate must pass on this tree: "
                         f"{proc.stderr}")

    def test_overlay_and_behavior_rules_contracts(self):
        agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(".guardrails/", agents)
        extracted = REPO / ".guardrails" / "prevention-rules" / "extracted-rules.json"
        self.assertFalse(extracted.exists(),
                         "extracted-rules.json must not ship in prevention-rules")
        skill_dir = TEMPLATES / "skills"
        self.assertTrue(skill_dir.is_dir(), "templates/skills must exist")


if __name__ == "__main__":
    unittest.main()

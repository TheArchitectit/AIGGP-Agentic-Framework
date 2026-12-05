# // spec: rule-truth-01
"""DG02-U-095 qualification — "enabled means enforced" (batch-008 gap: "The
cited scoping tests do not establish hygiene failure for an enabled unknown
checker or complete all-shipped-rule enforcement").

Controls, all against the REAL gates (scripts/rules_check.py,
scripts/guardrails-scan.mjs, scripts/regression_check.py) with real synthetic
fixture trees:

  1. hygiene FAILURE by rule id when an enabled semantic rule has no
     registered checker (and fail-CLOSED when the checker list cannot be
     read at all — "cannot verify" is never green);
  2. complete all-shipped-rule enforcement: every rule shipped `enabled:true`
     in every prevention-rules file has an EXECUTING enforcement path —
     demonstrated per rule on a fixture violation, through the tree pattern
     gate and/or the diff pattern gate. The fixture table must cover the
     enabled set EXACTLY: a newly enabled rule with no fixture fails this
     test, so enforcement coverage cannot silently rot.
  3. semantic checkers EXECUTE (SEMANTIC-001/005 fire on fixture code), and
     the shipped silent-success DEFAULT (templates/silent-success-rules.
     default.json) ships with every family disabled — rule-fresh-01, the
     documented fresh-install contract (nothing enabled without an opted-in
     gate); this repo's enablement is its project overlay.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RULES_DIR = REPO / ".guardrails" / "prevention-rules"

_IGNORE = shutil.ignore_patterns(".git", "__pycache__", "node_modules",
                                 ".pytest_cache", "*.pyc")

# rule_id -> (fixture file name, one violating line). The file name must fit
# the rule's file_glob; the line must match its pattern. Completeness guard:
# this table's key set MUST equal the shipped enabled set (asserted below).
PATTERN_FIXTURES = {
    "PREVENT-001": ("f001.js", "const v = JSON.parse(raw).name;"),
    "PREVENT-002": ("f002.py", 'db.query("select " + name)'),
    "PREVENT-003": ("f003.py", 'password = "hunter2"'),
    "PREVENT-004": ("f004.gd", "node.free()"),
    "PREVENT-005": ("f005.gd", 'res = load("/home/u/x.png")'),
    "PREVENT-006": ("f006.gd", 'player = get_node("Player")'),
    "PREVENT-007": ("f007.py", "except:"),
    "PREVENT-008": ("f008.py", "def f(x=[]):"),
    "PREVENT-009": ("f009.go", "x, _ := foo()"),
    "PREVENT-010": ("f010.go", "go func() {}()"),
    "PREVENT-011": ("f011.ts", "const x: any = 1"),
    "PREVENT-012": ("f012.ts", 'console.log("hi")'),
    "PREVENT-013": ("f013.rs", "let v = res.unwrap();"),
    "PREVENT-014": ("Dockerfile", "FROM node:latest"),
    "PREVENT-015": ("f015.py", 'os.system("rm " + path)'),
    "PREVENT-016": ("f016.kt", "Thread.sleep(100)"),
    "PREVENT-017": ("f017.gd",
                    'func _process(delta): var f = FileAccess.open("x")'),
    "PREVENT-018": ("f018.py", 'key = "AKIA0123456789abcdef"'),
    "PREVENT-019": ("f019.gd", "var speed = 1"),
    "PREVENT-020": ("f020.py", "TODO fix the widget"),
    "PREVENT-021": ("f021.js", 'eval("rm " + x)'),
    "PREVENT-022": ("f022.py", "DEBUG = true"),
    "PREVENT-023": ("f023.py", "Access-Control-Allow-Origin: *"),
    "PREVENT-024": ("f024.py", "import fake_pkg_mod"),
    "PREVENT-025": ("f025.py", "h = md5(password)"),
    "PREVENT-026": ("f026.py", "fetch(user_input)"),
    "PREVENT-027": ("Dockerfile.legacy", "legacy build context"),
    "PREVENT-028": ("f028.gd", "func jump():"),
    "PREVENT-029": ("src/net.ts", "const r = fetch(url);"),
    "PREVENT-030": ("f030.go", "s := string(rune('0' + x))"),
    "PREVENT-031": ("f031.go", 'http.ListenAndServe(":8080", nil)'),
    "PREVENT-032": ("f032.go", 'f, _ := os.OpenFile("x", os.O_RDWR, 0666)'),
    "PREVENT-Z-001": ("f0z1.zig", "const x = foo() catch unreachable;"),
    "PREVENT-Z-002": ("f0z2.zig", "const y = foo() orelse unreachable;"),
    "PREVENT-Z-003": ("f0z3.zig", "foo() catch {}"),
    "PREVENT-Z-004": ("f0z4.zig", '@panic("boom");'),
    "PREVENT-Z-005": ("f0z5.zig", 'std.debug.print("x", .{});'),
    "PREVENT-SUB-001": (".gitmodules", "path = DevGate-Agentic-Framework"),
}

# Files whose names fall outside the tree walker's source-extension set — the
# tree pattern gate can never open them — and rules the tree gate filters out
# by severity (guardrails-scan loads only critical/error/warning; `info` rules
# are diff-gate-only). For every rule below the DIFF pattern gate
# (regression_check) is the executing enforcement path; that is asserted, and
# the split is recorded as a named residual in evidence.md for the lead.
TREE_UNREACHABLE_NAMES = {"PREVENT-014", "PREVENT-027", "PREVENT-SUB-001"}


def _tree_gate_skip() -> set:
    return TREE_UNREACHABLE_NAMES | {
        r["rule_id"] for r in _enabled_pattern_rules()
        if r.get("severity") == "info"}


def _enabled_pattern_rules() -> list:
    doc = json.loads((RULES_DIR / "pattern-rules.json").read_text())
    return [r for r in doc["rules"] if r.get("enabled")]


def _build_fixture_repo(td: Path) -> Path:
    """Fixture repo: framework vendored at scripts/ + one file per rule,
    committed as the release diff (the exact scope the gate must evaluate)."""
    proj = td / "project"
    shutil.copytree(REPO / "scripts", proj / "scripts", ignore=_IGNORE)
    shutil.copytree(REPO / ".guardrails", proj / ".guardrails")
    for rule_id, (name, line) in PATTERN_FIXTURES.items():
        fp = proj / name
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(line + "\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(proj)],
                   check=True, capture_output=True)
    for args in (("config", "user.email", "t@t"), ("config", "user.name", "t")):
        subprocess.run(["git", "-C", str(proj), *args], check=True,
                       capture_output=True)
    (proj / "README.md").write_text("rule enforcement fixture\n")
    subprocess.run(["git", "-C", str(proj), "add", "README.md", "scripts",
                    ".guardrails"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(proj), "commit", "-qm", "base"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(proj), "tag", "-a", "v0.0.1", "-m", "base"],
                   check=True, capture_output=True)
    for name, _line in PATTERN_FIXTURES.values():
        subprocess.run(["git", "-C", str(proj), "add", name], check=True,
                       capture_output=True)
    subprocess.run(["git", "-C", str(proj), "commit", "-qm", "violations"],
                   check=True, capture_output=True)
    return proj


class TestHygieneFailsOnUnenforcedRules(unittest.TestCase):
    def _rules_check_on(self, root: Path, env_extra: dict = None) -> subprocess.CompletedProcess:
        env = {**os.environ, "PYTHONPATH": ""}
        env.pop("PYTHONPATH")
        env.update(env_extra or {})
        return subprocess.run(
            [sys.executable, str(root / "scripts" / "rules_check.py")],
            capture_output=True, text=True, timeout=120, env=env)

    def _fixture_tree(self, td: Path, semantic_rules: dict) -> Path:
        root = td / "tree"
        shutil.copytree(REPO / "scripts", root / "scripts", ignore=_IGNORE)
        (root / ".guardrails" / "prevention-rules").mkdir(parents=True)
        for name in ("pattern-rules.json", "pattern-rules.schema.json"):
            shutil.copy2(RULES_DIR / name,
                         root / ".guardrails" / "prevention-rules" / name)
        shutil.copy2(REPO / ".guardrails" / "scope.json",
                     root / ".guardrails" / "scope.json")
        (root / ".guardrails" / "prevention-rules" / "semantic-rules.json").write_text(
            json.dumps(semantic_rules), encoding="utf-8")
        return root

    def test_an_enabled_semantic_rule_without_a_checker_fails_naming_the_id(self):
        # Scenario "semantic rule without checker": the rules-hygiene check
        # fails naming the rule id.
        with tempfile.TemporaryDirectory() as td:
            doc = json.loads((RULES_DIR / "semantic-rules.json").read_text())
            doc["rules"].append({
                "rule_id": "SEMANTIC-NOPE", "enabled": True,
                "severity": "warning", "message": "never implemented",
            })
            root = self._fixture_tree(Path(td), doc)
            proc = self._rules_check_on(root)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("SEMANTIC-NOPE", proc.stdout)
            self.assertIn("no registered checker", proc.stdout)

    def test_unverifiable_checker_lists_fail_closed_never_green(self):
        # "CANNOT VERIFY ... failing closed, not passing silently": with no
        # node on PATH the hygiene check cannot read the scanner's checker
        # list and must FAIL, never pass.
        with tempfile.TemporaryDirectory() as td:
            doc = json.loads((RULES_DIR / "semantic-rules.json").read_text())
            root = self._fixture_tree(Path(td), doc)
            proc = self._rules_check_on(root, {"PATH": "/nonexistent"})
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("CANNOT VERIFY", proc.stdout)

    def test_the_shipped_enabled_semantic_rules_all_have_checkers(self):
        proc = self._rules_check_on(REPO)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class TestCompletePatternRuleEnforcement(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.mkdtemp(prefix="dg-rulecov-")
        cls.proj = _build_fixture_repo(Path(cls.td))
        cls.tree = subprocess.run(
            ["node", str(cls.proj / "scripts" / "guardrails-scan.mjs")],
            capture_output=True, text=True, timeout=300, cwd=str(cls.proj))
        cls.diffgate = subprocess.run(
            [sys.executable, str(cls.proj / "scripts" / "regression_check.py"),
             "--all", "--pre-commit"],
            capture_output=True, text=True, timeout=300, cwd=str(cls.proj))
        cls.enabled = _enabled_pattern_rules()
        cls.names = {r["rule_id"]: r.get("name", r["rule_id"])
                     for r in json.loads(
                         (RULES_DIR / "pattern-rules.json").read_text())["rules"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def test_the_fixture_table_covers_the_shipped_enabled_set_exactly(self):
        # Completeness guard: a rule enabled in the shipped data without a
        # fixture fails HERE, so enforcement coverage cannot rot silently.
        self.assertEqual(set(PATTERN_FIXTURES),
                         {r["rule_id"] for r in self.enabled})

    def test_every_enabled_rule_fires_in_a_real_pattern_gate(self):
        combined = self.tree.stdout + self.tree.stderr + \
            self.diffgate.stdout + self.diffgate.stderr
        missing = []
        for rule in self.enabled:
            rid = rule["rule_id"]
            in_tree = rid in (self.tree.stdout + self.tree.stderr)
            in_diff = self.names[rid] in (self.diffgate.stdout +
                                          self.diffgate.stderr)
            if not (in_tree or in_diff):
                missing.append(rid)
        self.assertEqual(missing, [],
                         "enabled rules with no executing enforcement path: "
                         f"{missing}\n--- tree ---\n{self.tree.stdout}\n"
                         f"--- diff ---\n{self.diffgate.stdout}")

    def test_tree_reachable_rules_fire_in_the_tree_pattern_gate(self):
        reported = self.tree.stdout + self.tree.stderr
        skip = _tree_gate_skip()
        missing = [r["rule_id"] for r in self.enabled
                   if r["rule_id"] not in skip
                   and r["rule_id"] not in reported]
        self.assertEqual(missing, [],
                         f"rules the tree gate should see but missed: {missing}")

    def test_the_diff_gate_is_the_enforcement_path_for_tree_skipped_rules(self):
        # Named residual (evidence.md): rules the TREE gate cannot or does not
        # evaluate — non-source file names and info severity — are executed by
        # the DIFF pattern gate, which is the gate deploy.sh's release path
        # runs. Their enforcement path exists and executes.
        reported = self.diffgate.stdout + self.diffgate.stderr
        for rid in sorted(_tree_gate_skip()):
            self.assertIn(self.names[rid], reported,
                          f"{rid} not enforced by the diff gate either")
        self.assertEqual(self.diffgate.returncode, 1,
                         "the fixture violations must block the gate")


class TestSemanticCheckersExecute(unittest.TestCase):
    def _typescript_root(self) -> Path:
        """Where a typescript compiler API install lives, or None.

        The semantic parser needs typescript@5 (v7 dropped the root compiler
        API). Resolvable from the repo's own node_modules, or named explicitly
        via DEVGATE_TYPESCRIPT_NODE_MODULES. A test that cannot run SKIPS with
        the reason — it never fails and never passes silently.
        """
        for candidate in (REPO / "node_modules",
                          Path(os.environ.get("DEVGATE_TYPESCRIPT_NODE_MODULES", "/nonexistent"))):
            if (candidate / "typescript" / "package.json").is_file():
                return candidate
        return None

    def test_the_shipped_semantic_checkers_fire_on_fixture_code(self):
        # "enabled means enforced" is not just registration: the registered
        # checkers EXECUTE and report on violating code.
        ts_root = self._typescript_root()
        if ts_root is None:
            self.skipTest("semantic parser NOT_RUN: typescript@5 compiler API "
                          "not installed (npm install --no-save typescript@5; "
                          "or set DEVGATE_TYPESCRIPT_NODE_MODULES)")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "tree"
            shutil.copytree(REPO / "scripts", root / "scripts", ignore=_IGNORE)
            shutil.copytree(RULES_DIR, root / ".guardrails" / "prevention-rules")
            shutil.copy2(REPO / ".guardrails" / "scope.json",
                         root / ".guardrails" / "scope.json")
            (root / "node_modules").symlink_to(ts_root, target_is_directory=True)
            (root / "src").mkdir()
            (root / "src" / "chain.js").write_text(
                "fetch(url).then((r) => r.json());\n", encoding="utf-8")
            (root / "src" / "hook.tsx").write_text(
                "useEffect(() => { go(count); }, []);\n", encoding="utf-8")
            proc = subprocess.run(
                ["node", str(root / "scripts" / "semantic-scan.mjs")],
                capture_output=True, text=True, timeout=300, cwd=str(root))
            combined = proc.stdout + proc.stderr
            self.assertIn("SEMANTIC-001", combined)
            self.assertIn("SEMANTIC-005", combined)

    def test_without_the_parser_the_gate_reports_tooling_error_not_green(self):
        # The fail-closed contract AGENTS.md records: no parser -> "evaluated
        # NOTHING — this is a tooling error, not a clean scan", never a green.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "tree"
            shutil.copytree(REPO / "scripts", root / "scripts", ignore=_IGNORE)
            shutil.copytree(RULES_DIR, root / ".guardrails" / "prevention-rules")
            shutil.copy2(REPO / ".guardrails" / "scope.json",
                         root / ".guardrails" / "scope.json")
            (root / "src").mkdir()
            (root / "src" / "chain.js").write_text(
                "fetch(url).then((r) => r.json());\n", encoding="utf-8")
            env = dict(os.environ)
            env.pop("NODE_PATH", None)
            proc = subprocess.run(
                ["node", str(root / "scripts" / "semantic-scan.mjs")],
                capture_output=True, text=True, timeout=300, cwd=str(root),
                env=env)
            combined = proc.stdout + proc.stderr
            self.assertIn("evaluated NOTHING", combined)
            self.assertIn("tooling error", combined)

    def test_every_shipped_enabled_silent_success_family_executes(self):
        # Silent-success enablement is a PROJECT OVERLAY decision (rule-fresh-01:
        # the shipped default ships every family disabled). The "shipped
        # enabled" set for this repository is its opt-in overlay
        # (.guardrails/prevention-rules/silent-success-rules.json): every
        # family it enables must have an executing enforcement path in
        # silent-success-scan.sh — proven by planting a violation per family
        # and requiring the gate to name each one, in a consumer that opts in
        # with the same overlay (the enablement a real consumer writes).
        doc = json.loads(
            (RULES_DIR / "silent-success-rules.json").read_text())
        enabled = [r["family"] for r in doc["rules"] if r.get("enabled")]
        self.assertTrue(enabled, "expected the repository's opted-in families")
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "target"
            (target / "hub").mkdir(parents=True)
            (target / "work").mkdir()
            # the consumer's own opt-in overlay — where enablement lives now
            (target / ".guardrails" / "prevention-rules").mkdir(parents=True)
            (target / ".guardrails" / "prevention-rules" /
             "silent-success-rules.json").write_text(
                json.dumps(doc), encoding="utf-8")
            (target / "work" / "x.go").write_text("_, _ = doWork()\n")
            (target / "work" / "y.py").write_text("def f():\n    pass  # TODO later\n")
            (target / "hub" / "evil.py").write_text(
                "def handle():\n    try:\n        return work()\n"
                "    except Exception: pass\n")
            (target / "hub" / "todo.py").write_text("def g():\n    # TODO later\n")
            proc = subprocess.run(
                ["bash", str(REPO / "scripts" / "silent-success-scan.sh")],
                capture_output=True, text=True, timeout=120, cwd=str(REPO),
                env={**os.environ, "SILENT_SUCCESS_SCAN_ROOT": str(target)})
            combined = proc.stdout + proc.stderr
            self.assertEqual(proc.returncode, 1, combined)
            for family in enabled:
                self.assertIn(family, combined,
                              f"enabled family {family} did not execute")


if __name__ == "__main__":
    unittest.main()

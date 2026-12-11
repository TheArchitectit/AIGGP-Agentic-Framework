# // spec: spec-fmt-01, spec-fmt-02, spec-fmt-03
"""DG-02 qualification controls for the spec platform's dual-parser and
lifecycle contracts.

Rows DG02-U-109..111 (batch 010) left three named gaps: malformed specs and
missing IDs exercised through the CI gate (spec-fmt-01), the full archive,
publication and revalidation lifecycle (spec-fmt-02), and stacked-change
dependencies with publication order recorded in both proposals (spec-fmt-03).

The CLI-dependent controls exercise the SAME pinned binary the CI gate runs
(`node_modules/.bin/openspec`, installed as `@fission-ai/openspec@1.14.3`);
they skip — loudly, naming the install command — where that binary is absent,
so a green run can never mean "the gate was not exercised". Everything else
runs against disposable copies of `scripts/` + `openspec/`, one measured
change at a time, with the unmutated baseline proven first.
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CLI = REPO / "node_modules" / ".bin" / "openspec"
HAVE_CLI = CLI.exists()
CLI_REASON = (
    "the pinned OpenSpec CLI is absent (CI installs it: npm install --no-save "
    "@fission-ai/openspec@1.14.3); this control only counts where the gate it "
    "vouches for runs"
)

MALFORMED_SPEC = REPO / "tests" / "fixtures" / "malformed-spec" / "spec.md"


def _worktree() -> Path:
    """A disposable copy of scripts/ + openspec/ — the gate's whole input.

    hub/ rides along: the uniform report's SUBJECT commitment (gate_report
    -> hub.coherence.verification.content_commitment) imports it, and a
    worktree without it reports "sha256:unavailable" — zero checked,
    NOT_RUN, exit 3: every traceability precondition in this file failed
    on the adoption's contract (the 17-red class, 2026-12-11)."""

    root = Path(tempfile.mkdtemp(prefix="dg02-specfmt-"))
    shutil.copytree(REPO / "scripts", root / "scripts")
    shutil.copytree(REPO / "openspec", root / "openspec")
    shutil.copytree(REPO / "hub", root / "hub")
    return root


def _run(command: list, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(item) for item in command], cwd=str(cwd),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=300,
    )


def _totals(output: str) -> str:
    for line in output.splitlines():
        if line.startswith("Totals:"):
            return line
    return ""


@unittest.skipUnless(HAVE_CLI, CLI_REASON)
class TestDualParserAgreement(unittest.TestCase):
    """spec-fmt-01: the CLI and the marker gate read the same tree."""

    def test_the_cli_and_marker_parsers_agree_on_every_capability(self):
        run = _run([sys.executable, "scripts/spec_id_inventory.py", CLI], REPO)
        output = run.stdout + run.stderr
        self.assertEqual(0, run.returncode, output)
        self.assertRegex(
            output,
            r"spec ID inventory: PASS \(\d+ capabilities, \d+ requirements\)",
        )

    def test_a_malformed_spec_is_refused_by_strict_validation_naming_the_defect(self):
        root = _worktree()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        baseline = _run([CLI, "validate", "--all", "--strict"], root)
        self.assertEqual(0, baseline.returncode,
                         baseline.stdout + baseline.stderr)
        broken = root / "openspec" / "specs" / "broken-probe"
        broken.mkdir()
        shutil.copy2(MALFORMED_SPEC, broken / "spec.md")
        run = _run([CLI, "validate", "--all", "--strict"], root)
        output = run.stdout + run.stderr
        self.assertNotEqual(0, run.returncode,
                            "the validator ACCEPTED a malformed spec")
        self.assertIn("Spec must have a Purpose section", output)
        self.assertNotIn("Unknown item", output,
                         "the probe was staged wrong and proves nothing")

    def test_a_dropped_id_marker_fails_the_inventory_gate_naming_the_capability(self):
        root = _worktree()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        spec = root / "openspec" / "specs" / "spec-platform" / "spec.md"
        original = spec.read_text(encoding="utf-8")
        self.assertEqual(1, original.count("<!-- id: spec-fmt-01 -->"))

        before = _run([sys.executable, "scripts/spec_traceability.py",
                       "--root", "."], root)
        self.assertEqual(0, before.returncode, before.stdout + before.stderr)

        spec.write_text(
            original.replace("<!-- id: spec-fmt-01 -->\n", "", 1),
            encoding="utf-8",
        )
        try:
            inventory = _run(
                [sys.executable, "scripts/spec_id_inventory.py", CLI], root)
            after = _run([sys.executable, "scripts/spec_traceability.py",
                          "--root", "."], root)
        finally:
            spec.write_text(original, encoding="utf-8")
        output = inventory.stdout + inventory.stderr
        self.assertNotEqual(0, inventory.returncode,
                            "the inventory gate accepted a dropped id marker")
        self.assertIn("spec-platform", output)
        self.assertIn("missing ID marker", output)
        # The marker gate alone is advisory: the requirement simply vanishes
        # from its counts. The CI inventory step is the hard catch, which is
        # exactly why spec-fmt-01 demands both parsers agree.
        self.assertEqual(0, after.returncode, after.stdout + after.stderr)
        self.assertLess(self._total_requirements(after.stdout),
                        self._total_requirements(before.stdout))

    @staticmethod
    def _total_requirements(output: str) -> int:
        for line in output.splitlines():
            if "requirements covered" in line:
                return int(line.split("/")[1].split()[0])
        raise AssertionError(f"no coverage line in:\n{output}")


# The lifecycle control's fixture change (created inside the disposable
# worktree by the control — the dg-02 tracking broke when the wave archived
# dg-02; a lifecycle control must not depend on a real change staying active).
FIXTURE_PROPOSAL = """# Fixture lifecycle change

## Why

The spec-fmt-02 lifecycle control must not track a real change into its
archive. The fixture change is created inside the disposable worktree, so the
control is durable: it exercises the full debt-visibility → archive →
publication → revalidation lifecycle on a change the control owns.

## What Changes

- Adds the fixture-lifecycle spec delta (one requirement).
"""

FIXTURE_TASKS = """# Tasks

## 1. Lifecycle

- [x] The fixture change lingers as a fully checked debt entry.
- [x] The fixture change archives with its spec delta published.
"""

FIXTURE_DELTA = """## ADDED Requirements

### Requirement: The fixture change lingers as debt, then archives with revalidation
<!-- id: fixture-lifecycle-01 -->

The fixture change SHALL be created inside the disposable worktree, appear in
the change list as a fully checked process debt, and archive with its spec
delta published; the published spec SHALL re-validate strict.

#### Scenario: The lifecycle completes
- WHEN the fixture change is archived with --yes
- THEN the change moves under changes/archive/ and the tree re-validates strict.
"""

FIXTURE_PURPOSE = """Define the spec-fmt-02 lifecycle control's own subject: a completed change lingers as process debt in the change list, archives with its spec delta published, and the published tree re-validates strict. The fixture is created inside the disposable worktree so the control never tracks a real change into its archive."""


@unittest.skipUnless(HAVE_CLI, CLI_REASON)
class TestArchivePublicationLifecycle(unittest.TestCase):
    """spec-fmt-02: debt visibility, archive, publication, revalidation."""

    def test_a_completed_change_lingers_as_debt_then_archives_with_revalidation(self):
        root = _worktree()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        change = "fixture-lifecycle-change"

        baseline = _run([CLI, "validate", "--all", "--strict"], root)
        self.assertEqual(0, baseline.returncode,
                         baseline.stdout + baseline.stderr)

        # The control's subject is a fixture, not a real change: the dg-02
        # tracking broke when the wave archived dg-02 — the premise (a
        # completed change lingering as debt) died with the archive, and a
        # lifecycle control must not depend on a real change staying active.
        # The fixture change is created INSIDE the disposable worktree.
        fixture = root / "openspec" / "changes" / change
        (fixture / "specs" / "fixture-lifecycle").mkdir(parents=True)
        (fixture / "proposal.md").write_text(FIXTURE_PROPOSAL, encoding="utf-8")
        (fixture / "tasks.md").write_text(FIXTURE_TASKS, encoding="utf-8")
        (fixture / "specs" / "fixture-lifecycle" / "spec.md").write_text(
            FIXTURE_DELTA, encoding="utf-8")

        listed = _run([CLI, "list"], root)
        self.assertEqual(0, listed.returncode, listed.stdout + listed.stderr)
        lingering = [line for line in listed.stdout.splitlines()
                     if change in line]
        self.assertEqual(1, len(lingering), listed.stdout)
        self.assertIn("Complete", lingering[0],
                      "a fully checked change must be visible as process debt")

        archived = _run([CLI, "archive", change, "--yes"], root)
        output = archived.stdout + archived.stderr
        self.assertEqual(0, archived.returncode, output)
        self.assertIn("Specs updated successfully", output)
        self.assertTrue(
            any((root / "openspec" / "changes" / "archive").glob(
                f"*-{change}")),
            "the change must move under changes/archive/",
        )

        # The archive ceremony's Purpose step: a new capability publishes with
        # a TBD Purpose placeholder ("Update Purpose after archive") and strict
        # validation fails the placeholder. The control writes the real
        # Purpose, exactly as the ceremony does.
        fixture_spec = (root / "openspec" / "specs" / "fixture-lifecycle"
                        / "spec.md")
        fixture_text = fixture_spec.read_text(encoding="utf-8")
        self.assertIn("TBD - created by archiving", fixture_text,
                      "the archive must publish the fixture delta")
        fixture_spec.write_text(
            fixture_text.replace(
                f"TBD - created by archiving change {change}. "
                "Update Purpose after archive.",
                FIXTURE_PURPOSE), encoding="utf-8")

        published = (root / "openspec" / "specs" / "spec-state-ledger"
                     / "spec.md")
        self.assertIn("spec-state-12", published.read_text(encoding="utf-8"))

        after_list = _run([CLI, "list"], root)
        self.assertNotIn(change, after_list.stdout,
                         "archiving must clear the debt entry")

        revalidated = _run([CLI, "validate", "--all", "--strict"], root)
        self.assertEqual(
            0, revalidated.returncode,
            f"the published main specs must re-validate strict:\n"
            f"{revalidated.stdout}{revalidated.stderr}")
        traced = _run([sys.executable, "scripts/spec_traceability.py",
                       "--root", "."], root)
        self.assertEqual(0, traced.returncode, traced.stdout + traced.stderr)


@unittest.skipUnless(HAVE_CLI, CLI_REASON)
class TestStackedChangeOrder(unittest.TestCase):
    """spec-fmt-03: dependency and publication order recorded in both."""

    DEP_PRE = (
        "- DEP: successor change `stack-post` depends on this unarchived "
        "predecessor.\n"
        "- DEP: publication order — archive `stack-pre` first, then "
        "`stack-post`.\n"
    )
    DEP_POST = (
        "- DEP: depends on unarchived predecessor change `stack-pre`.\n"
        "- DEP: publication order — archive `stack-pre` first, then "
        "`stack-post`.\n"
    )

    def _write_pair(self, root: Path) -> None:
        changes = root / "openspec" / "changes"
        pre = changes / "stack-pre"
        post = changes / "stack-post"
        (pre / "specs" / "stack-demo").mkdir(parents=True)
        (post / "specs" / "stack-demo").mkdir(parents=True)
        (pre / "proposal.md").write_text(
            "# Proposal\n\n## Why\n\nPredecessor of a stacked pair.\n\n"
            "## What Changes\n\n- Add `stack-demo` with one requirement.\n\n"
            "## DEP\n\n" + self.DEP_PRE, encoding="utf-8")
        (pre / "tasks.md").write_text(
            "# Tasks\n\n- [x] 1.1 Add the first requirement.\n", encoding="utf-8")
        (pre / "specs" / "stack-demo" / "spec.md").write_text(
            "# Stack demo Specification\n\n## Purpose\n\n"
            "A stacked change pair's published capability, written only so "
            "the lifecycle exercise publishes a real hand-authored purpose.\n\n"
            "## ADDED Requirements\n\n"
            "### Requirement: The first behavior\n<!-- id: stack-demo-01 -->\n"
            "The capability SHALL exist with one behavior stated here.\n\n"
            "#### Scenario: the first behavior runs\n\n"
            "- **WHEN** the capability runs\n- **THEN** it succeeds\n",
            encoding="utf-8")
        (post / "proposal.md").write_text(
            "# Proposal\n\n## Why\n\nSuccessor of a stacked pair.\n\n"
            "## What Changes\n\n- Add a second requirement to `stack-demo`.\n\n"
            "## DEP\n\n" + self.DEP_POST, encoding="utf-8")
        (post / "tasks.md").write_text(
            "# Tasks\n\n- [x] 1.1 Add the second requirement.\n", encoding="utf-8")
        (post / "specs" / "stack-demo" / "spec.md").write_text(
            "# Stack demo Specification\n\n## ADDED Requirements\n\n"
            "### Requirement: The second behavior\n<!-- id: stack-demo-02 -->\n"
            "The capability SHALL also state the second behavior.\n\n"
            "#### Scenario: the second behavior runs\n\n"
            "- **WHEN** the capability runs again\n- **THEN** it succeeds again\n",
            encoding="utf-8")

    def test_a_stacked_pair_records_its_dependency_and_publication_order_in_both_proposals(self):
        root = _worktree()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self._write_pair(root)

        for name, counterpart in (("stack-pre", "stack-post"),
                                  ("stack-post", "stack-pre")):
            with self.subTest(proposal=name):
                text = (root / "openspec" / "changes" / name
                        / "proposal.md").read_text(encoding="utf-8")
                self.assertIn("## DEP", text)
                self.assertIn(counterpart, text)
                self.assertIn("publication order", text)

        baseline = _run([CLI, "validate", "--all", "--strict"], root)
        self.assertEqual(0, baseline.returncode,
                         baseline.stdout + baseline.stderr)

        published = root / "openspec" / "specs" / "stack-demo" / "spec.md"
        first = _run([CLI, "archive", "stack-pre", "--yes"], root)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertIn("Specs updated successfully", first.stdout)
        self.assertEqual(
            1, published.read_text(encoding="utf-8").count("id: stack-demo"))
        mid = _run([CLI, "validate", "--all", "--strict"], root)
        self.assertEqual(0, mid.returncode, mid.stdout + mid.stderr)

        second = _run([CLI, "archive", "stack-post", "--yes"], root)
        self.assertEqual(0, second.returncode, second.stdout + second.stderr)
        self.assertIn("Specs updated successfully", second.stdout)
        self.assertEqual(
            2, published.read_text(encoding="utf-8").count("id: stack-demo"))
        final = _run([CLI, "validate", "--all", "--strict"], root)
        self.assertEqual(0, final.returncode, final.stdout + final.stderr)
        traced = _run([sys.executable, "scripts/spec_traceability.py",
                       "--root", "."], root)
        self.assertEqual(0, traced.returncode, traced.stdout + traced.stderr)


class TestChangeLocalAuthorityDocumentation(unittest.TestCase):
    """spec-fmt-03: the policy is documented where the convention says."""

    def test_the_authority_policy_is_documented_in_agents(self):
        agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
        for statement in (
            "authoritative draft",
            "publication",
            "archive time",
            "traceability re-run",
            "never double-counted",
            "diverging is not drift",
        ):
            with self.subTest(statement=statement):
                self.assertIn(statement, agents)


if __name__ == "__main__":
    unittest.main()

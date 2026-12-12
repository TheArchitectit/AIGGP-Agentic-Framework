# // spec: rel-fixcommit-01
"""DG02-U-092 qualification — fix_commit verification (batch-008 gaps:
"Verify 7–40 character overlay fix commits against the owner repository;
missing history is currently only a warning for bundled entries").

The requirement contract: any hex fix_commit of 7-40 characters SHALL be
verified to exist in the git history of THE REPOSITORY THAT OWNS the registry
entry; documented sentinel values are exempt. So:

  * bundled AND overlay entries are both resolved — against their own owner
    repository (bundled → the DevGate checkout, overlay → the project);
  * an owner with NO git history cannot verify anything: unverifiable is NOT
    verified, so the gate fails closed and names the reason (a documented
    sentinel like `pending` is the escape hatch for unlanded fixes).

Real calls only: the shipped `scripts/failure_registry_check.py` module runs
against real temporary git repositories.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import failure_registry_check as frc  # guardrails-allow PREVENT-024: local scripts/ module, not a registry package

GOOD_ENTRY = {
    "failure_id": "FAIL-abc12345",
    "timestamp": "2026-09-19T00:00:00Z",
    "category": "runtime", "severity": "high",
    "error_message": "x", "root_cause": "y",
    "affected_files": [], "fix_commit": "pending",
    "regression_pattern": "", "prevention_rule": "z",
    "status": "resolved",
}

_GIT_ENV = {**os.environ,
            "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}


class FixcommitQualification(unittest.TestCase):
    def _layout(self):
        base = Path(tempfile.mkdtemp(prefix="dg-fixq-"))
        dg = base / "devgate"
        proj = base / "project"
        for root in (dg, proj):
            (root / ".guardrails").mkdir(parents=True)
        return dg, proj

    def _write(self, root: Path, entry: dict):
        (root / ".guardrails" / "failure-registry.jsonl").write_text(
            json.dumps(entry) + "\n")

    def _entry(self, **over):
        entry = dict(GOOD_ENTRY)
        entry.update(over)
        return entry

    def _git_repo(self, root: Path) -> tuple:
        """Init a real repo at `root`; returns (short_sha, full_sha). Content
        is root-specific so two fixture repos never share commit hashes."""
        subprocess.run(["git", "init", "-q", str(root)], check=True,
                       env=_GIT_ENV, capture_output=True)
        (root / "tracked.txt").write_text(f"x from {root.name}\n")
        subprocess.run(["git", "-C", str(root), "add", "tracked.txt"],
                       check=True, env=_GIT_ENV, capture_output=True)
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"],
                       check=True, env=_GIT_ENV, capture_output=True)
        short = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True, env=_GIT_ENV,
        ).stdout.strip()
        full = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True, env=_GIT_ENV,
        ).stdout.strip()
        return short, full

    # --- bundled entries: verified against the bundled owner repository -----

    def test_a_bundled_short_sha_is_verified_and_accepted(self):
        dg, proj = self._layout()
        short, _full = self._git_repo(dg)
        self._write(dg, self._entry(fix_commit=short))
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 0, findings)

    def test_a_bundled_short_sha_absent_from_history_errors(self):
        # rel-fixcommit-02: the verdict is split by who can repair the row.
        # The OWNER (this checkout owns the bundled registry) must fail; a
        # consumer reports the same row NOT_RUN rather than failing another
        # repository's data.
        dg, proj = self._layout()
        self._git_repo(dg)
        self._write(dg, self._entry(fix_commit="0badc0d"))
        code, findings = frc.check(devgate_root=dg, project_root=dg)
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("not found in git history" in f for f in findings),
                        findings)
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 3, findings)
        self.assertTrue(any("bundled row" in f for f in findings), findings)

    # --- overlay entries: verified against the OVERLAY owner repository -----

    def test_an_overlay_short_sha_is_verified_against_the_owner_repository(self):
        # Positive control: a valid abbreviation that exists in the PROJECT
        # repository (the owner of the overlay entry) is accepted.
        dg, proj = self._layout()
        self._git_repo(dg)
        short, _full = self._git_repo(proj)
        self._write(dg, self._entry(failure_id="FAIL-base0001"))
        self._write(proj, self._entry(failure_id="FAIL-proj0001",
                                      fix_commit=short))
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 0, findings)

    def test_an_overlay_short_sha_absent_from_the_owner_repository_errors(self):
        # The 7-character abbreviation exists in the DEVGATE repo but NOT in
        # the owner (project) repo: the gate must reject it — proving the
        # verification targets the entry's owner repository, not some other
        # history that happens to contain the commit.
        dg, proj = self._layout()
        short, _full = self._git_repo(dg)
        self._git_repo(proj)
        self._write(dg, self._entry(failure_id="FAIL-base0002"))
        self._write(proj, self._entry(failure_id="FAIL-proj0002",
                                      fix_commit=short))
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 1, findings)
        self.assertTrue(
            any("not found in git history" in f and str(proj) in f
                for f in findings), findings)

    def test_an_overlay_full_sha_absent_from_the_owner_repository_errors(self):
        dg, proj = self._layout()
        self._git_repo(dg)
        self._git_repo(proj)
        self._write(dg, self._entry(failure_id="FAIL-base0003"))
        self._write(proj, self._entry(failure_id="FAIL-proj0003",
                                      fix_commit="0123456789abcdef" * 2 + "01234567"))
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 1, findings)
        self.assertTrue(any("not found in git history" in f for f in findings),
                        findings)

    # --- unavailable history: unverifiable is NOT verified -------------------

    def test_missing_history_never_passes_for_bundled_entries(self):
        # The old leniency ("a copy/tarball install may only warn") let the
        # gate report success for an unverified claim. Verification is
        # mandatory: no history at the owner means the gate FAILS and says
        # why. Documented sentinels remain the exemption. rel-fixcommit-02:
        # a consumer of a bundled row gets the same reason as a NOT_RUN.
        dg, proj = self._layout()  # no git history to ask
        self._write(dg, self._entry(fix_commit="0badc0d"))
        code, findings = frc.check(devgate_root=dg, project_root=dg)
        self.assertEqual(code, 1, findings)
        combined = "\n".join(findings)
        self.assertIn("CANNOT BE VERIFIED", combined)
        self.assertIn("no git history", combined)
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 3, findings)
        self.assertTrue(any("bundled row" in f for f in findings), findings)

    def test_missing_history_never_passes_for_overlay_entries(self):
        dg, proj = self._layout()
        self._git_repo(dg)          # devgate history exists
        self._write(dg, self._entry(failure_id="FAIL-base0004"))
        self._write(proj, self._entry(failure_id="FAIL-proj0004",
                                      fix_commit="0badc0d"))  # proj has no git
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 1, findings)
        combined = "\n".join(findings)
        self.assertIn("CANNOT BE VERIFIED", combined)
        self.assertIn("no git history", combined)

    # --- documented sentinels stay exempt ------------------------------------

    def test_documented_sentinels_are_exempt_without_history(self):
        for sentinel in ("pending", "a1b2c3d", "0000000"):
            with self.subTest(sentinel=sentinel):
                dg, proj = self._layout()  # no git history
                self._write(dg, self._entry(fix_commit=sentinel))
                code, findings = frc.check(devgate_root=dg, project_root=proj)
                self.assertEqual(code, 0, findings)

    def test_a_40_character_sha_is_resolved_for_overlay_entries(self):
        dg, proj = self._layout()
        self._git_repo(dg)
        _short, full = self._git_repo(proj)
        self._write(dg, self._entry(failure_id="FAIL-base0005"))
        self._write(proj, self._entry(failure_id="FAIL-proj0005",
                                      fix_commit=full))
        code, findings = frc.check(devgate_root=dg, project_root=proj)
        self.assertEqual(code, 0, findings)


if __name__ == "__main__":
    unittest.main()

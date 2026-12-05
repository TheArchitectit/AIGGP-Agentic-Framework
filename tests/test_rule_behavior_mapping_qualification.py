# // spec: rule-behavior-01
"""DG02-U-096 qualification — "behavior rules live in skills" (batch-008 gap:
"A per-former-rule mapping from documentation to a covering skill template
remains unverified").

The former behavior rules were extracted from AGENT_GUARDRAILS.md into
`.guardrails/prevention-rules/extracted-rules.json` (rules a file scanner can
never enforce) and removed at 726e065 (fix(qa-2026-09-27)). The requirement's
scenario: the change lands with extracted-rules.json ABSENT and the docs name
the skill template covering EACH former rule. These controls verify the
complete per-former-rule mapping over the historical rule set — every former
rule id is named by its covering shipped skill template, and every named
template exists.

The historical set is frozen below from the deleted file (recorded verbatim
from `git show 726e065^:.guardrails/prevention-rules/extracted-rules.json`);
a hermetic cross-check against the git object runs when history is available
and SKIPS (named) when it is not — no history is ever fabricated.
"""
import json
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "templates" / "skills"
HISTORICAL_PATH = "726e065^:.guardrails/prevention-rules/extracted-rules.json"

# The former behavior rules: id -> (name, category, covering skill template).
# Frozen from the historical extracted-rules.json (see module docstring).
FORMER_RULES = {
    "PREVENT-GIT-001": ("No Force Push", "git", "commit-validator"),
    "PREVENT-GIT-002": ("No Hard Reset", "git", "commit-validator"),
    "PREVENT-GIT-003": ("No Config Changes", "git", "commit-validator"),
    "PREVENT-GIT-004": ("No Amend Without Permission", "git", "commit-validator"),
    "PREVENT-GIT-005": ("No Skip Hooks", "git", "commit-validator"),
    "PREVENT-GIT-006": ("No Rebase on Shared Branches", "git", "commit-validator"),
    "PREVENT-SYS-001": ("No Dangerous RM-RF", "system", "four-laws"),
    "PREVENT-SEC-001": ("No Secrets in Code", "security", "commit-validator"),
    "PREVENT-SEC-002": ("No Production DB in Tests", "security", "four-laws"),
    "PREVENT-SCOPE-001": ("Check Failure Registry", "process", "scope-validator"),
}


def _skill_text(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


class TestExtractedRulesRemoval(unittest.TestCase):
    def test_extracted_rules_json_is_absent(self):
        # Scenario "extracted-rules removal": the file must not ship.
        self.assertFalse(
            (REPO / ".guardrails" / "prevention-rules" /
             "extracted-rules.json").exists(),
            "extracted-rules.json must not ship in prevention-rules")
        self.assertFalse(
            (REPO / ".guardrails" / "extracted-rules.json").exists())


class TestPerFormerRuleMapping(unittest.TestCase):
    def test_every_former_rule_is_named_by_its_covering_skill_template(self):
        # The complete mapping: each former rule id is NAMED in the docs of
        # the skill template that covers it (per rule, not per range), and
        # that template ships.
        unmapped = []
        for rule_id, (name, _cat, skill) in FORMER_RULES.items():
            skill_file = SKILLS / skill / "SKILL.md"
            if not skill_file.is_file():
                unmapped.append(f"{rule_id}: skill template {skill} does not exist")
                continue
            if rule_id not in skill_file.read_text(encoding="utf-8"):
                unmapped.append(f"{rule_id} ({name}) is not named in "
                                f"templates/skills/{skill}/SKILL.md")
        self.assertEqual(unmapped, [],
                         "former behavior rules without a documented, "
                         f"covering skill template: {unmapped}")

    def test_every_named_skill_template_ships(self):
        for skill in sorted({s for _n, _c, s in FORMER_RULES.values()}):
            self.assertTrue((SKILLS / skill / "SKILL.md").is_file(),
                            f"templates/skills/{skill}/SKILL.md missing")

    def test_the_docs_name_skills_as_the_home_of_behavior_rules(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn("Agent-behavior rules live in skills", readme)
        self.assertIn("templates/skills/", readme)


class TestHistoricalRuleSetIntegrity(unittest.TestCase):
    def test_the_frozen_former_rule_set_matches_the_historical_file(self):
        # Provenance cross-check: the frozen mapping's rule set is exactly the
        # deleted file's rule set. Runs against the real git object; SKIPS
        # with a named reason when history is unavailable (never fabricated).
        proc = subprocess.run(["git", "show", HISTORICAL_PATH],
                              capture_output=True, text=True,
                              cwd=str(REPO), timeout=30)
        if proc.returncode != 0:
            self.skipTest(f"historical file NOT_RUN: git show {HISTORICAL_PATH} "
                          "unavailable in this checkout")
        doc = json.loads(proc.stdout)
        historical = {r["rule_id"]: (r.get("name"), r.get("category"))
                      for r in doc["rules"]}
        self.assertEqual(set(historical), set(FORMER_RULES))
        for rid, (name, category) in historical.items():
            self.assertEqual(FORMER_RULES[rid][0], name, rid)
            self.assertEqual(FORMER_RULES[rid][1], category, rid)


if __name__ == "__main__":
    unittest.main()

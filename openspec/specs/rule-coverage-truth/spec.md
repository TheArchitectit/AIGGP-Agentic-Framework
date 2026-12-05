# Rule coverage truth

Status: CLOSED (3 of 3 requirements terminal 2026-12-05; ledger rows opened `383eb4dc`, landed per row in openspec/state-ledger.jsonl).

## Purpose

Keep the documented rule coverage honest: a rule listed as enabled must have a checker that enforces it, and docs must match what ships.

## Requirements

Shipped rule data is real: every rule file that ships is loaded and enforced by a named gate, every declared rule is reachable by the scanners its file_glob names, and dead rulesets do not ship in the baseline.




### Requirement: Enabled means enforced
<!-- id: rule-truth-01 -->
Every rule shipped with `enabled: true` in any prevention-rules file SHALL
have an executing enforcement path in the corresponding gate; a hygiene check
SHALL fail when an enabled rule has no implementation.

#### Scenario: semantic rule without checker
- **WHEN** semantic-rules.json enables a rule id no registered checker
  implements
- **THEN** the rules-hygiene check fails naming the rule id

#### Scenario: documented coverage matches shipped coverage
- **WHEN** the README or a script header names a rule as enforced
- **THEN** that rule is enabled and has a registered checker

### Requirement: Behavior rules live in skills
<!-- id: rule-behavior-01 -->
Rules constraining agent behavior (git operations, destructive commands,
scope discipline) SHALL be published as skill-template content, not as
prevention-rules JSON that no file scanner can enforce.

#### Scenario: extracted-rules removal
- **WHEN** the change lands
- **THEN** extracted-rules.json is absent and the docs name the skill
  template covering each former rule

### Requirement: Language-aware spec markers
<!-- id: rule-marker-01 -->
The spec-traceability gate SHALL recognize requirement markers in each
scanned language's comment syntax (`//`, `#`, `--`), and scaffolding SHALL
instruct implementers in the target file's own syntax.

#### Scenario: Python marker
- **WHEN** a requirement id appears as `# spec: <id>` in a .py source file
- **THEN** the gate counts the requirement covered in blocking mode

## Requirement Closure

| Requirement | Status | Implementation | Verification |
|---|---|---|---|
| `rule-truth-01` (Enabled means enforced) | **EXERCISED** | `scripts/rules_check.py` | `tests/test_rule_scoping.py` |
| `rule-behavior-01` (Behavior rules live in skills) | **EXERCISED** | `scripts/rules_check.py` | `tests/test_template_supply_chain.py` |
| `rule-marker-01` (Language-aware spec markers) | **EXERCISED** | `scripts/findings_to_spec.py`, `scripts/lib/spec_discovery.py`, `scripts/spec_traceability.py` | `tests/test_spec_traceability.py` |

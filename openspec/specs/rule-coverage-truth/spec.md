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

### Requirement: The coverage summary counts statements on both sides
<!-- id: rule-denominator-01 -->
The coverage summary SHALL count requirement statements in both numerator and
denominator, including every restatement covered in the detailed report.
When an ID occurs more than once, the summary SHALL give the number of reused
IDs. An uncovered statement in a blocking capability SHALL still fail the
gate.

#### Scenario: a delta restates a sealed, covered requirement

- **GIVEN** a sealed spec and a change package under a different capability
  name, both carrying `<!-- id: game-daily-04 -->`
- **AND** a source marker covers `game-daily-04`
- **WHEN** the gate runs
- **THEN** the summary reports `2/2 requirements covered`
- **AND** names that one id is stated by more than one spec
- **AND** no advisory "uncovered" line is printed

#### Scenario: a restated uncovered id still blocks

- **GIVEN** the same two statements of one id in a blocking capability
- **AND** no marker covers it
- **WHEN** the gate runs
- **THEN** the gate exits 1
- **AND** the failure list names that id once

### Requirement: The checker listing is a query, not a scan
<!-- id: rule-truth-02 -->
`--list-checkers` SHALL answer from the scanner's static checker registry:
it SHALL NOT walk or hash the project tree, SHALL NOT require the compiler
API, and SHALL print the JSON payload alone on stdout with its report line on
stderr. Its evaluated-input count SHALL be the checkers it enumerated.
`rules_check.py` SHALL bound the listing and name the cause it hit — node
absent, a timeout, or an unusable payload.

#### Scenario: a consumer with an 88 GB build tree
- **WHEN** `--list-checkers` runs on a tree holding 150,582 files
- **THEN** it answers in interactive time from the registry, its report counts
  the checkers, and `rules_check.py` reports OK instead of CANNOT VERIFY

#### Scenario: the machine interface
- **WHEN** a caller reads the listing's stdout
- **THEN** it parses as a JSON array with no report line mixed in

#### Scenario: a broken environment
- **WHEN** node is not on PATH, or the listing exceeds the budget
- **THEN** the hygiene gate fails closed with the cause it actually hit named
  in the finding

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `rule-truth-01` (Enabled means enforced) | **EXERCISED** | `scripts/rules_check.py` | `tests/test_rule_enforcement_qualification.py` |
| `rule-behavior-01` (Behavior rules live in skills) | **EXERCISED** | `scripts/rules_check.py` | `tests/test_rule_behavior_mapping_qualification.py`, `tests/test_rule_enforcement_qualification.py`, `tests/test_template_supply_chain.py` |
| `rule-marker-01` (Language-aware spec markers) | **EXERCISED** | `scripts/findings_to_spec.py`, `scripts/lib/spec_discovery.py`, `scripts/spec_traceability.py` | `tests/test_rule_marker_qualification.py`, `tests/test_spec_traceability.py` |
| `rule-denominator-01` (The coverage summary counts statements on both sides) | **EXERCISED** | `scripts/spec_traceability.py` | `tests/test_spec_traceability.py` |
| `rule-truth-02` (The checker listing is a query, not a scan) | **EXERCISED** | `scripts/rules_check.py`, `scripts/semantic-scan.mjs`, `scripts/lib/semantic-checkers.mjs` | `tests/test_scope_honoring_gates.py` |

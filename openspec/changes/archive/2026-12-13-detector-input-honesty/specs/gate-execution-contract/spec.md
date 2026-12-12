# gate-execution-contract Specification

## ADDED Requirements

### Requirement: The tree subject is the scoped tree
<!-- id: gate-report-04 -->
The report's tree subject SHALL be the tree the gate evaluated: the walk
SHALL prune the directories `.guardrails/scope.json` declares out of scope and
SHALL NOT hash their contents. A tree declaring no contract SHALL be committed
whole, and the report SHALL say so on stderr; a contract that cannot be parsed
SHALL evaluate nothing. A FAIL verdict SHALL NOT be rewritten as NOT_RUN when
the commitment is unavailable.

#### Scenario: a build artifact tree
- **WHEN** the report is produced for a tree whose `target/` holds 146,786
  generated files and whose `skip_dirs` declares `target`
- **THEN** the subject counts only the first-party files, the commitment does
  not change when a file under `target/` is rewritten, and it does change when
  a source file is edited

#### Scenario: a tree with no scope contract
- **WHEN** the reporter runs against a partial checkout with no
  `.guardrails/scope.json` in the tree or beside the reporter
- **THEN** the subject is the whole tree and a stderr line names the missing
  contract, rather than the report binding a tree it silently scoped

#### Scenario: an unusable scope contract
- **WHEN** `.guardrails/scope.json` does not parse
- **THEN** the report evaluates nothing (NOT_RUN), because a gate that cannot
  read the scope must not pick one

### Requirement: A verification the runner cannot evaluate is NOT_RUN
<!-- id: audit-impl-06 -->
A verification the runner cannot evaluate SHALL be reported as
`TEST-NOT-RUN` with the runner's own message. It SHALL NOT be reported as
`TEST-MISSING`, and SHALL NOT be charged to the unbacked-claim ratchet. A run
whose only outcome is `TEST-NOT-RUN` SHALL exit 3, and CI SHALL fail naming
the count, because the ratchet was then not fully measured.

#### Scenario: pytest is not installed
- **WHEN** the audit encounters a verification file whose collection fails
  because the runner is unavailable
- **THEN** the finding is `TEST-NOT-RUN` with the runner's message, the ratchet
  count is unchanged, and the gate does not exit 0

#### Scenario: a working runner
- **WHEN** the same file is collected by an installed runner
- **THEN** the audit records the collected test count and reports no
  `TEST-MISSING` or `TEST-NOT-RUN` for it

# rule-coverage-truth Specification

## ADDED Requirements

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

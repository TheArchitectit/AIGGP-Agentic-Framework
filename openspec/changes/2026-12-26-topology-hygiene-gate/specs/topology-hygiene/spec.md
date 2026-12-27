# topology-hygiene

## ADDED Requirements

### Requirement: an organization-owned deny-list drives the gate
<!-- id: topology-deny-01 -->
The topology gate SHALL match committed content against literal, regular
expression, CIDR and DNS suffix rules read from a deny-list the organization
supplies, and SHALL refuse an in-tree deny-list in external-only mode.

#### Scenario: a listed name is committed
- **WHEN** a tracked file contains text matched by a rule
- **THEN** the gate fails and names the rule, path and line

### Requirement: every place a name can be committed is scannable
<!-- id: topology-scan-01 -->
The gate SHALL scan, on request, tracked files, staged additions, a commit
message, every commit of a pushed range, and every commit and annotated tag
message reachable from any ref.

#### Scenario: a name is added and removed inside one push
- **WHEN** the range is scanned
- **THEN** the gate fails on the commit that added it

### Requirement: an unevaluated scan is never a pass
<!-- id: topology-fail-closed-01 -->
The gate SHALL exit non-zero when the deny-list is missing, empty or invalid,
when a regular expression does not match its examples, when history is shallow,
or when no input was scanned.

#### Scenario: a regular expression compiles but never fires
- **WHEN** a pattern matches none of its examples
- **THEN** the gate reports the list unusable and exits 2

### Requirement: matched values are not republished
<!-- id: topology-redact-01 -->
The gate SHALL NOT print a matched value, including one that is part of a path.

#### Scenario: a file name carries a listed name
- **WHEN** the gate reports it
- **THEN** that part of the path is redacted

### Requirement: exceptions are exact and reasoned
<!-- id: topology-allow-01 -->
An exception SHALL name one rule, one exact path and a non-empty reason.

#### Scenario: the same value appears in another file
- **WHEN** only a different path is excepted
- **THEN** the finding stands

### Requirement: the gate is part of the uniform suite
<!-- id: topology-suite-01 -->
The uniform gate suite SHALL list the topology gate, and a suite run SHALL
report NOT_RUN with a named blocker when no deny-list is configured, while a
deny-list that is named but missing or invalid SHALL still fail.

#### Scenario: a repository without a deny-list runs the suite
- **WHEN** the gate runs in suite mode and no list is configured
- **THEN** it reports NOT_RUN, names the blocker and exits 3

States stay WIRED until an independent audit seals the evidence (task 3.1); the named tests run in CI.

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `topology-deny-01` | **WIRED** | `scripts/topology_hygiene.py` | `tests/test_topology_hygiene.py` |
| `topology-scan-01` | **WIRED** | `scripts/topology_hygiene.py` | `tests/test_topology_hygiene.py` |
| `topology-fail-closed-01` | **WIRED** | `scripts/topology_hygiene.py` | `tests/test_topology_hygiene.py` |
| `topology-redact-01` | **WIRED** | `scripts/topology_hygiene.py` | `tests/test_topology_hygiene.py` |
| `topology-allow-01` | **WIRED** | `scripts/topology_hygiene.py` | `tests/test_topology_hygiene.py` |
| `topology-suite-01` | **WIRED** | `scripts/topology_hygiene.py` | `tests/test_topology_hygiene.py` |

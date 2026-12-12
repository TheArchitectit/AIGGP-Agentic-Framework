# spec-state-ledger Specification

## Purpose
Spec state as an append-only ledger: transitions are derived from the diff, not from prose; bounding commits resolve and order; work lands at the requirement's declared location; terminal closure requires verifiable evidence.

## Requirements

### Requirement: State transitions are recorded in an append-only ledger
<!-- id: spec-state-01 -->
Every lifecycle-state change MUST carry, in the same commit, exactly one row in
`openspec/state-ledger.jsonl` naming the spec, requirement, `from`/`to` states,
opening and landing commits, tests exercised, and a sealed evidence reference.
The `to` value MUST be one of `EXERCISED`, `WIRED`, `ABSENT`, `NOT_RUN`, or
`DIFFERS`; no new vocabulary. Rows are append-only: a correction is a new row,
never a rewrite.

#### Scenario: closure cell edited without a ledger row
- **WHEN** a closure cell changes from `WIRED` to `EXERCISED` between a base and `HEAD` and no ledger row is added in that range
- **THEN** the gate fails, naming the requirement and stating that the transition has no recorded authority

#### Scenario: ledger row added without a state edit
- **WHEN** a ledger row is added in the range but the corresponding requirement's state is unchanged between base and `HEAD`
- **THEN** the gate fails, because the two records disagree and neither can be trusted alone

### Requirement: The gate derives transitions from the diff, not from prose
<!-- id: spec-state-02 -->
The gate MUST compute the set of changed requirements by diffing the spec tree
between a base revision and `HEAD`, and MUST reconcile that set against ledger
rows added in the same range. A free-text edit to a `Status:` line or closure
cell MUST NOT by itself establish a transition. Both the changed set and the
ledgered set MUST agree exactly; either direction of disagreement is a failure.

#### Scenario: status line edited by hand
- **WHEN** a spec's `Status:` line is edited to `Closed` with no closure table, no ledger row, and no bounding commits
- **THEN** the gate fails rather than accepting the prose as state

### Requirement: Bounding commits resolve, are ordered, and are distinct
<!-- id: spec-state-03 -->
For every transition to a terminal state, the opening commit MUST resolve in
reachable history and be a strict ancestor of the landing commit; the landing
commit MUST resolve and be an ancestor of `HEAD`; and the two commits MUST be
distinct. A commit identifier that does not resolve MUST NOT be accepted as
evidence, and MUST NOT be promoted into a ledger row by migration.

#### Scenario: single-commit declaration
- **WHEN** a requirement is declared terminal with `opened_commit` and `landed_commit` naming the same commit
- **THEN** the gate rejects the transition, because it cannot distinguish planned-then-delivered from declared-at-write

#### Scenario: unresolvable citation
- **WHEN** a ledger row cites a commit that does not resolve in reachable history
- **THEN** the gate fails closed and the requirement cannot be terminal

### Requirement: Work must land at the requirement's declared location
<!-- id: spec-state-04 -->
The diff between the opening and landing commits MUST touch at least one file
carrying the requirement's own `// spec: <id>` or `# spec: <id>` marker, using
the marker contract already defined for requirement traceability, and that file
MUST still exist at `HEAD`. This proves that code changed at the declared
location; it does not prove semantic implementation, and MUST NOT be described
as if it did.

#### Scenario: unrelated commit cited
- **WHEN** the landing window touches only files that carry no marker for the requirement being closed
- **THEN** the gate fails, naming the requirement and the empty marker intersection

### Requirement: Terminal closure requires verifiable evidence
<!-- id: spec-state-05 -->
A transition to a terminal state MUST reference a sealed evidence bundle that
the existing evidence validator accepts with exit code `0`, and every test named
in the row MUST have a passing record in that bundle. Integrity and claim
consistency MUST be verified by that validator rather than by a parallel
mechanism introduced for spec state.

#### Scenario: asserted but unexercised
- **WHEN** a terminal row references a missing bundle, an invalid bundle, or a bundle with no passing record for a named test
- **THEN** the gate fails closed and does not downgrade the failure to a warning

### Requirement: A spec is terminal only when every requirement is exercised
<!-- id: spec-state-06 -->
A spec MUST NOT be reported terminal while any of its requirements is `WIRED`,
`ABSENT`, `NOT_RUN`, or `DIFFERS`. The requirement set MUST be derived from
`<!-- id: ... -->` markers rather than from closure-table rows, so a table that
omits a requirement cannot hide it. A spec yielding zero requirement identifiers
MUST be reported as unsupported format, never as having nothing to check.

#### Scenario: partial closure declared complete
- **WHEN** `Status: CLOSED` appears on a spec whose closure table still carries one `WIRED` requirement
- **THEN** the gate fails and names the non-terminal requirement

#### Scenario: heading-only spec
- **WHEN** a spec contains no requirement identifiers in the supported format
- **THEN** the gate reports unsupported format rather than passing vacuously

### Requirement: The published index is generated, and drift fails
<!-- id: spec-state-07 -->
`openspec/INDEX.md` MUST be rendered from the ledger and closure tables by a
generator in the tree. A check mode MUST regenerate to a temporary path and fail
when the committed file differs. The file's own claim about being generated MUST
match how it is actually produced; a hand-maintained index that describes itself
as generated is a defect.

#### Scenario: hand-edited index
- **WHEN** a status is changed in `INDEX.md` without a corresponding spec or ledger change
- **THEN** the drift check fails and the divergence is reported

### Requirement: Migration proves what is provable and marks the rest
<!-- id: spec-state-08 -->
Backfilled rows MUST be accepted only where the cited implementation path exists
at `HEAD`, a requirement marker appears in a file changed within a resolvable
commit window, and both commits resolve. Rows that cannot meet that standard
MUST be recorded as unproven, stay visible in the index, and MUST NOT be
promoted by editing the spec. A ledgered spec MUST NOT revert to free-text
status.

#### Scenario: history merged from another repository
- **WHEN** a spec cites a commit that belonged to a fork merged into this repository and does not resolve here
- **THEN** migration records the row as unproven rather than fabricating provenance

### Requirement: Enforcement placement is stated honestly
<!-- id: spec-state-09 -->
The enforcement disposition SHALL state the actual prevention or detection
role, workflow event and timing, and local hook behavior. Host-policy claims
SHALL cite the default branch, readback source, and observation time.
Unavailable host-policy evidence SHALL be recorded as UNKNOWN/NOT_RUN.

#### Scenario: overclaimed enforcement
- **WHEN** the repository accepts direct pushes to its default branch and the
  workflow runs after the ref moves
- **THEN** the disposition describes the workflow as detection after the push

#### Scenario: reviewed remote protection
- **WHEN** the enforcement disposition claims a host-managed branch rule
- **THEN** it cites an authorized read-only readback, the target default branch, and inspection time

#### Scenario: host configuration is unavailable
- **WHEN** no authorized remote branch-protection evidence is available
- **THEN** the record states UNKNOWN/NOT_RUN and does not infer protection from local CI configuration

#### Scenario: local hook is bypassable
- **WHEN** a local hook is cited as prevention
- **THEN** the disposition names its bypass path and the independent audit that can detect a bypassed transition

### Requirement: Unproven requirements receive an immutable evidence disposition
<!-- id: spec-state-12 -->
Every row in the unproven roster reviewed for reconciliation SHALL receive a separate disposition record identifying the requirement, reviewed evidence, each proof condition met or missing, reviewer, review time, and final decision. The report SHALL be sealed and content-addressed using the existing evidence validator. The disposition SHALL NOT itself alter lifecycle state or replace an append-only state-ledger transition.

#### Scenario: required evidence is missing
- **WHEN** a reviewed row lacks a valid sealed bundle, passing named test, resolvable commit bound, or changed enforcement location
- **THEN** the disposition names that missing condition, remains sealed, and the requirement stays UNPROVEN

#### Scenario: proof conditions are all met
- **WHEN** a row has all proof conditions accepted by the existing state gate and evidence validator
- **THEN** its report links to the evidence and any state change occurs only through a matching append-only ledger row and closure update

#### Scenario: roster tampering
- **WHEN** a disposition record or its evidence reference changes after sealing
- **THEN** evidence validation fails and the report cannot be accepted as a reconciliation result

### Requirement: The regeneration discovers specs in both layouts
<!-- id: spec-state-15 -->
`regenerate_openspec.py` SHALL discover spec files through the same discovery
the traceability, proof and spec-state gates use: the standard layout
(`openspec/specs/...` plus active change deltas) and the docs-tree layout
(`docs/openspec/specs/...`). A tree whose specs live only under
`docs/openspec/specs/` SHALL NOT be reported as having nothing to regenerate.
The tool SHALL name the discovered count; an empty tree SHALL still exit 3.

#### Scenario: a docs-tree repo runs the ceremony
- **WHEN** `regenerate_openspec.py --root <repo>` runs against a repository whose published specs are under `docs/openspec/specs/`
- **THEN** the tool discovers those spec files and does not report NOT_RUN

#### Scenario: an empty tree
- **WHEN** the tree carries no spec files in either layout
- **THEN** the tool exits 3 and says the scan was empty, never that the tree is regenerated

#### Scenario: an active change delta
- **WHEN** a capability exists only as an active change's spec delta
- **THEN** the discovery includes it, and archived change specs are excluded

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `spec-state-01` (State transitions are recorded in an append-only ledger) | **EXERCISED** | `scripts/spec-state-validate-negative-control.sh` | `tests/test_spec_state_gate_controls.py` |
| `spec-state-02` (The gate derives transitions from the diff, not from prose) | **EXERCISED** | `scripts/spec-state-validate-negative-control.sh` | `tests/test_spec_state_gate_controls.py` |
| `spec-state-03` (Bounding commits resolve, are ordered, and are distinct) | **EXERCISED** | `scripts/spec-state-validate-negative-control.sh` | `tests/test_spec_state_gate_controls.py` |
| `spec-state-04` (Work must land at the requirement's declared location) | **EXERCISED** | `scripts/spec-state-validate-negative-control.sh` | `tests/test_spec_state_gate_controls.py` |
| `spec-state-05` (Terminal closure requires verifiable evidence) | **EXERCISED** | `scripts/spec-state-validate-negative-control.sh` | `tests/test_spec_state_gate_controls.py` |
| `spec-state-06` (A spec is terminal only when every requirement is exercised) | **EXERCISED** | `scripts/spec-state-validate-negative-control.sh` | `tests/test_spec_state_gate_controls.py` |
| `spec-state-07` (The published index is generated, and drift fails) | **EXERCISED** | `scripts/lib/spec_catalog.py`, `scripts/spec_index.py` | `tests/test_spec_state_gate_controls.py` |
| `spec-state-08` (Migration proves what is provable and marks the rest) | **EXERCISED** | `scripts/spec_state_backfill.py` | `tests/test_spec_state_backfill_control.py` |
| `spec-state-09` (Enforcement placement is stated honestly) | **EXERCISED** | `docs/spec-state-dispositions.md` | `docs/spec-state-dispositions.md`, `tests/test_record_deliverables.py` |
| `spec-state-12` (Unproven requirements receive an immutable evidence disposit) | **EXERCISED** | `docs/spec-state-dispositions.md` | `docs/spec-state-dispositions.md`, `tests/test_record_deliverables.py` |
| `spec-state-15` (The regeneration discovers specs in both layouts) | **EXERCISED** | `scripts/regenerate_openspec.py` | `tests/test_regenerate_discovery.py` |

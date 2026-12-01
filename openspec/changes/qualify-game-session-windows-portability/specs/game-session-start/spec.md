# game-session-start Specification

## MODIFIED Requirements

### Requirement: One manifest describes every session
<!-- id: session-01 -->
Every session SHALL be described by one `aiggp.session/v1` manifest, validated
against `.guardrails/prevention-rules/session-manifest.schema.json`. Unknown
fields SHALL be refused, and `kind` SHALL be the single enum `play`|`work`.
Two rules SHALL be enforced by the brain because the static subset cannot
express them: a declared `capture` block SHALL carry a non-empty `stream_id`,
and a `play` session under determinism SHALL carry a non-empty `seed`.
The shell and OpenCode carriers SHALL invoke the existing brain with `python3`
by default and SHALL accept an explicit `AIGGP_PYTHON` executable override
where that alias is unavailable; the override SHALL affect process selection
only, not manifest validation, policy, refusal, or exit-code behavior.

#### Scenario: the required fields, both kinds

- **WHEN** a manifest is validated
- **THEN** `schema`, `kind`, `game`, `opened_at` and `opened_by` are required
  of a `work` session and of a `play` session alike; `seed`, `scene` and
  `build` are play-side fields and `agent` is a work-side field, and declaring
  none of them is not an error

#### Scenario: an unknown field is refused, and nothing is logged

- **WHEN** a manifest carries a field the schema does not declare
- **THEN** the brain exits 2 naming the field, and the session log is not
  written

#### Scenario: the capture rule is a conditional, not a blanket requirement

- **WHEN** a manifest declares `capture` without a `stream_id`
- **THEN** it is refused naming `stream_id`
- **AND WHEN** a manifest declares no `capture` block at all
- **THEN** it validates - the rule fires only when the block is present

#### Scenario: `opened_at` is RFC 3339 UTC

- **WHEN** `opened_at` carries a numeric offset (`+02:00`) or no zone
- **THEN** the manifest is refused by the schema pattern; only the `Z` form is
  accepted

#### Scenario: reading the schema alone does not look complete

- **WHEN** a reader opens the schema
- **THEN** its description names both conditionals, the brain that enforces
  them and this spec, so the schema is never mistaken for the whole contract

#### Scenario: Native Windows carrier uses configured tools

- **WHEN** a carrier runs with Git Bash and `AIGGP_PYTHON` set to an installed native Python executable
- **THEN** accepted work SHALL produce the normal advisory and append one row
- **AND WHEN** deterministic play has no seed
- **THEN** the existing refusal exit code 2 and no-append behavior SHALL remain

### Requirement: The advisory block is kind-filtered and honest-empty
<!-- id: session-03 -->
The brain SHALL return one advisory block as both human lines and machine
JSON. `work` SHALL carry the phase and its gates, registry hits, the
pre-work-check pointer and the gap line; `play` SHALL carry registry hits and a
screen-inventory block. Both SHALL carry the determinism banner and the capture
pointer, or an honest-empty `capture: none`. Any block that could not be
evaluated SHALL say so explicitly and SHALL NOT render as a clean or zero
result. Repository-relative report, pre-work-check, evidence, and session-log
paths SHALL use `/` separators on Windows and Unix; normalization SHALL
identify the same real file and SHALL not change evaluation, logging, refusal,
or exit-code behavior.

#### Scenario: a block that was not evaluated says so

- **WHEN** a `work` session names no phase
- **THEN** the block prints `phase: unknown - no phase claimed, no gates
  listed` and lists no gates
- **AND WHEN** it names a phase
- **THEN** the gate list is `unknown` because the phase matrix is planned
  (game-matrix-01) and no gate in this repository may claim it
- **AND WHEN** `.guardrails/pre-work-check.md` is absent
- **THEN** the pointer reads `absent`, not a path that does not exist

#### Scenario: kind filtering

- **WHEN** the session is `work`
- **THEN** no scene or screen-inventory line is printed
- **AND WHEN** the session is `play`
- **THEN** no phase-gate list and no gap line is printed

#### Scenario: capture is named or honestly absent

- **WHEN** `capture` is declared
- **THEN** the block names the `stream_id` and the inspection surface
  (`get_frame`, `semantic_diff`, the gate report)
- **AND WHEN** it is not declared
- **THEN** the block prints `capture: none` - never silence, and never an
  implied stream

#### Scenario: registry advice is scoped, and ignored entries are not asserted

- **WHEN** the session declares `scope`
- **THEN** only unresolved registry entries overlapping that scope are listed,
  with the scope named in the line
- **AND** `.guardrailsignore` SHALL filter this advice only - never the hard
  rule
- **AND WHEN** the merged registry cannot be read
- **THEN** the block reads `registry hits: unknown`, not `0`

#### Scenario: Windows work output is portable
- **WHEN** an accepted work session has a pre-work check and scanner evidence
- **THEN** human output SHALL print repository-relative paths with `/` separators
- **AND** machine output SHALL report `.guardrails/sessions.jsonl` with `/` separators

#### Scenario: Windows scope configuration remains repository-relative
- **WHEN** `.guardrails/scope.json` declares an inventory directory using a
  rooted POSIX or Windows path, or a parent traversal in either path grammar
- **THEN** the scanner SHALL refuse the configuration as escaping the repository
  root rather than silently widening its search surface

# Gate execution contract

Status: OPEN (DG-02 2026-12-05: the unproven `EXERCISED` claims are demoted to `WIRED` pending sealed proof; the absent conjuncts are named in openspec/state-unproven.jsonl and the sealed dispositions)

## Purpose

Define how gates resolve the project they evaluate — standalone checkout versus submodule checkout — so a gate always scans the intended tree and nothing above or beside it.

## Requirements

Gates execute and report honestly: a scope that evaluated zero inputs never reads as a clean pass, severity ladders agree between report text and exit codes, undiffable bases fail loud, and blocking decisions are distinguishable from advisory ones.

### Requirement: Project-root resolution
<!-- id: gate-root-01 -->
The system SHALL resolve the project root from the scanner's own location:
the parent directory of `.devgate/` when the scanner runs inside one, and the
scanner's own repository otherwise. No gate SHALL walk upward from the
script's parent directory searching for marker files.

#### Scenario: standalone checkout
- **WHEN** semantic-scan.mjs or run-tests.mjs runs in a DevGate checkout that
  is not inside a `.devgate/` directory
- **THEN** the scan targets the checkout itself and exits 0 after evaluating
  the checkout's own files

#### Scenario: submodule checkout
- **WHEN** any gate runs from `<project>/.devgate/scripts/`
- **THEN** the scan targets `<project>/` and never a sibling or ancestor of it

### Requirement: No vacuous green
<!-- id: gate-vacuous-01 -->
A gate that evaluated zero applicable inputs SHALL NOT report the same output
as a gate that evaluated its inputs and found them clean; when zero inputs is
a configuration error (test discovery found nothing in a project that has
tests), the gate SHALL fail with a diagnostic naming what it looked for.

#### Scenario: test runner finds no files
- **WHEN** run-tests.mjs discovers zero test files in a project containing
  files matching its documented test patterns
- **THEN** it exits non-zero with the searched roots in the message

#### Scenario: cargo filter matches no tests
- **WHEN** a Rust test target runs and cargo reports "running 0 tests"
- **THEN** the file is reported as failed, not passed

### Requirement: --all diff window
<!-- id: gate-allwindow-01 -->
Under `--all`, every scan arm (pattern rules, registry patterns, added-line
checks) SHALL evaluate the same diff window: added lines of `<base>...HEAD`,
where base is the most recent tag or the documented fallback.

#### Scenario: committed violation, clean tree
- **WHEN** a critical pattern violation was committed after the last tag and
  the working tree is clean
- **THEN** `regression_check.py --all --pre-commit` reports the violation and
  exits 1

#### Scenario: per-PR scoping
- **WHEN** `--base origin/main` is supplied
- **THEN** only added lines of `origin/main...HEAD` are scanned

### Requirement: A gate prints its own scope line on every exit path
<!-- id: gate-scope-line-01 -->
A hygiene gate that reports findings only when it has them SHALL also print a
scope line naming what it evaluated, on **every** exit path including success
and its early refusals. The line SHALL precede the findings so a wrapper
requiring it cannot be satisfied by a finding that happens to mention a count.

#### Scenario: a clean registry run

- **WHEN** `failure_registry_check.py` validates a merged registry with no
  findings
- **THEN** it exits 0
- **AND** stdout begins with `failure-registry: scope:`
- **AND** the line states the merged entry count and the per-source split

#### Scenario: the named registry does not exist

- **WHEN** `FAILURE_REGISTRY_PATH` points at a missing file
- **THEN** the gate exits 1
- **AND** the scope line still prints, recording zero entries and the reason

#### Scenario: a consumer requires the line

- **WHEN** a CI step greps the step output for the tool's scope line instead of
  counting registry files itself
- **THEN** the guard passes on a green run and fails on a run that scanned
  nothing, without the workflow knowing anything about merge semantics

### Requirement: Every gate reports through the uniform report
<!-- id: gate-report-01 -->

Every gate SHALL terminate its run with the uniform report line —
`gate-report: <name> <result> — <N> checked; <surfaces> (subject sha256:…,
standard sha256:…)` — where the result is OK, FAIL or NOT_RUN and N is the
count of evaluated inputs. A gate whose terminal line is a bare echo, or
whose result vocabulary is ad-hoc, is not reporting.

#### Scenario: the gate's verdict becomes the report
- WHEN a gate finishes with a verdict
- THEN the terminal line is the uniform report naming the gate, the result,
  the evaluated-input count and the surfaces

#### Scenario: the result vocabulary is frozen
- WHEN the report names a result
- THEN the result is OK, FAIL or NOT_RUN — never an ad-hoc word

### Requirement: The report binds what was checked and what enforced
<!-- id: gate-report-02 -->

The report SHALL bind two sha256 commitments into its line: the subject —
what was checked (the tree commitment, or the named artifacts' digests) —
and the standard — what enforced (the rule or contract files' digests). A
report without both commitments is a claim about nothing and SHALL NOT be
read as proof.

#### Scenario: the subject and standard are real commitments
- WHEN the gate reports
- THEN the line carries the subject commitment of the scanned set and the
  standard commitment of the enforcing files

#### Scenario: a single artifact subject is its own digest
- WHEN the subject is one named artifact
- THEN the subject commitment is that artifact's sha256

### Requirement: A zero-input run is never green
<!-- id: gate-report-03 -->

A run whose evaluated-input count is zero SHALL report NOT_RUN and exit
nonzero — an empty scan is a failure, never a green pass. The rule binds the
caller's claimed result: a gate that reports OK over zero inputs is refused.

#### Scenario: the claimed green over zero inputs is refused
- WHEN a gate reports OK with zero evaluated inputs
- THEN the report is NOT_RUN and the run exits 3

#### Scenario: an empty subject counts as empty
- WHEN the subject set resolves to no files
- THEN the evaluated-input count is zero and the run is NOT_RUN

### Requirement: Every gate is a script
<!-- id: gate-script-01 -->

Every gate SHALL live as a scripts/ entry that reports through the uniform
report, and the workflow SHALL call that script. A gate that exists only as
an inline workflow block cannot report uniformly, cannot be run locally,
and cannot be audited outside CI. The gate's logic is byte-for-byte the step
it came from — the promotion changes its location and its reporting, never
its behavior.

#### Scenario: the inline gate becomes a script
- WHEN a gate is promoted from a workflow step
- THEN its logic lives in a scripts/ entry, the workflow calls the script,
  and the script terminates with the uniform report

#### Scenario: the enforcement never depends on the reporter
- WHEN the gate runs where the reporter is unavailable
- THEN the gate's verdict stands unchanged and the missing report is noted

### Requirement: The agent procedure is recorded in the agent instructions
<!-- id: agent-procedure-01 -->

The OpenSpec work procedure SHALL be recorded in the agent instructions
(AGENTS.md) and in a referenced document, and the agent instructions SHALL
name the rules an agent must follow to claim, bind, classify and ledger
openspec work. On a platform with no human reviewer the procedure is the
only thing standing between an agent's claim and another agent's belief.

#### Scenario: the agent reads the procedure before the work
- WHEN an agent begins openspec work
- THEN the agent instructions carry the procedure and name its rules

#### Scenario: the procedure names the honesty rules
- WHEN the procedure is read
- THEN it states that the green is a binding certificate, that closure
  states are earned, that a state change and its ledger row are one diff,
  and that the acceptance claim is the audit role's

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `gate-root-01` (Project-root resolution) | **EXERCISED** | `scripts/gate_common.py`, `scripts/lib/project_root.py` | `tests/test_bundle_size_check.mjs`, `tests/test_check_charset.py`, `tests/test_corruption_authority_modes.py`, `tests/test_detect_host_ci.py` |
| `gate-vacuous-01` (No vacuous green) | **EXERCISED** | `scripts/lib/test-runner-select.mjs` | `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_plan_apply_v1.py`, `tests/test_coherence_image_identity.py`, `tests/test_coherence_workflow_template.py` |
| `gate-allwindow-01` (--all diff window) | **EXERCISED** | `scripts/regression_check.py`, `scripts/regression_diff.py` | `tests/test_check_charset.py`, `tests/test_corruption_reviews.py`, `tests/test_diff_pattern_allow.py`, `tests/test_game_regression.py` |
| `gate-scope-line-01` (A gate prints its own scope line on every exit path) | **EXERCISED** | `scripts/failure_registry_check.py` | `fleet-manager/tests/test_adapters_qualification_v1.py`, `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_channel_boundary_qualification_v1.py`, `fleet-manager/tests/test_contracts_v1.py` |
| `gate-report-01` (Every gate reports through the uniform report) | **EXERCISED** | `scripts/gate_report.py` | `actions/stitcher-codereview/test/fixture-b-spec-diff.test.ts`, `actions/stitcher-codereview/test/fixture-f-comments.test.ts`, `fleet-manager/tests/test_lifecycle_v1.py`, `fleet-manager/tests/test_plan_apply_v1.py` |
| `gate-report-02` (The report binds what was checked and what enforced) | **EXERCISED** | `scripts/gate_report.py` | `tests/test_artifact_hygiene.py`, `tests/test_check_charset.py`, `tests/test_gate_report.py`, `tests/test_hub_coherence.py` |
| `gate-report-03` (A zero-input run is never green) | **EXERCISED** | `scripts/gate_report.py` | `fleet-manager/tests/test_contracts_v1.py`, `fleet-manager/tests/test_extraction_phase_controls_v1.py`, `fleet-manager/tests/test_plan_apply_v1.py`, `tests/test_auth_selection_readback.py` |
| `gate-script-01` (Every gate is a script) | **EXERCISED** | `scripts/lane/app-credential-pair-fleet-app-enroll.sh`, `scripts/lane/app-credential-pair-secret-fleet.sh`, `scripts/lane/app-credential-pair-spec-fleet.sh` | `tests/test_coherence_image_identity.py`, `tests/test_coherence_local_wrapper.py`, `tests/test_game_reg_qualification.py`, `tests/test_game_regression.py` |
| `agent-procedure-01` (The agent procedure is recorded in the agent instructions) | **EXERCISED** | `docs/OPEN-SPEC-WORK-PROCEDURE.md` | `docs/OPEN-SPEC-WORK-PROCEDURE.md`, `tests/test_record_deliverables.py` |

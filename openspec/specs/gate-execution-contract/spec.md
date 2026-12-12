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

### Requirement: An audit finding names every offending path
<!-- id: audit-impl-04 -->
The completion audit SHALL name every offending path in a finding, not a
truncated prefix. A closure cell whose verification names several files that
collect tests but do not cite the requirement SHALL produce one finding that
names all of them, so a reader can tell the whole binding from the part. The
same SHALL hold for the finding that reports a named verification collecting
no tests.

#### Scenario: a cell names four uncited carriers
- **WHEN** a requirement's Verification cell names four files that collect tests and none cites the requirement
- **THEN** the UNCITED-BINDING finding names all four paths

#### Scenario: a cell names several empty carriers
- **WHEN** a requirement's Verification cell names several files that collect no tests
- **THEN** the TEST-MISSING finding names all of them

### Requirement: Test collection is cached per file
<!-- id: audit-impl-05 -->
The completion audit SHALL collect a verification file's tests at most once
per run, keyed by the resolved file path, so the same carrier named by many
requirements does not spawn a collection per requirement. The cached count
SHALL be the count the collection produced for that file: a missing file
SHALL still be reported as uncollected, and a second, different file SHALL be
collected on its own.

#### Scenario: two requirements name the same carrier
- **WHEN** two requirements name one verification file and the audit evaluates both
- **THEN** the file is collected once and both requirements read the same count

#### Scenario: the cached file does not exist
- **WHEN** a named verification path does not exist
- **THEN** the audit reports it as uncollected, and the cache does not turn it into a positive count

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

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `gate-root-01` (Project-root resolution) | **EXERCISED** | `scripts/gate_common.py`, `scripts/lib/project_root.py` | `tests/test_gate_common.py` |
| `gate-vacuous-01` (No vacuous green) | **EXERCISED** | `scripts/lib/test-runner-select.mjs` | `tests/test_run_tests_runner.mjs` |
| `gate-allwindow-01` (--all diff window) | **EXERCISED** | `scripts/regression_check.py`, `scripts/regression_diff.py` | `tests/test_regression_scope.py` |
| `gate-scope-line-01` (A gate prints its own scope line on every exit path) | **EXERCISED** | `scripts/failure_registry_check.py` | `tests/test_failure_registry_check.py` |
| `gate-report-01` (Every gate reports through the uniform report) | **EXERCISED** | `scripts/gate_report.py` | `tests/test_gate_report.py` |
| `gate-report-02` (The report binds what was checked and what enforced) | **EXERCISED** | `scripts/gate_report.py` | `tests/test_gate_report.py` |
| `gate-report-03` (A zero-input run is never green) | **EXERCISED** | `scripts/gate_report.py` | `tests/test_gate_report.py` |
| `gate-script-01` (Every gate is a script) | **EXERCISED** | `scripts/lane/app-credential-pair-fleet-app-enroll.sh`, `scripts/lane/app-credential-pair-secret-fleet.sh`, `scripts/lane/app-credential-pair-spec-fleet.sh` | `tests/test_runner_nonvacuity_control.py` |
| `agent-procedure-01` (The agent procedure is recorded in the agent instructions) | **EXERCISED** | `docs/OPEN-SPEC-WORK-PROCEDURE.md` | `docs/OPEN-SPEC-WORK-PROCEDURE.md`, `tests/test_record_deliverables.py` |
| `audit-impl-04` (An audit finding names every offending path) | **EXERCISED** | `scripts/implementation_audit.py` | `tests/test_audit_binding_honesty.py` |
| `audit-impl-05` (Test collection is cached per file) | **EXERCISED** | `scripts/implementation_audit.py` | `tests/test_audit_binding_honesty.py` |
| `gate-report-04` (The tree subject is the scoped tree) | **EXERCISED** | `scripts/gate_report.py`, `scripts/gate_common.py`, `scripts/lib/scope_walk.py` | `tests/test_scope_honoring_gates.py` |
| `audit-impl-06` (A verification the runner cannot evaluate is NOT_RUN) | **EXERCISED** | `scripts/implementation_audit.py` | `tests/test_detector_honesty.py` |

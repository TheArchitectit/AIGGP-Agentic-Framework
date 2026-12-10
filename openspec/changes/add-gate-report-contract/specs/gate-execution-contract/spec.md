## ADDED Requirements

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

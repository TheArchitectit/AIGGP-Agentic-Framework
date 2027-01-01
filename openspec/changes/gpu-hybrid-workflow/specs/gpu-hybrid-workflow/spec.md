# gpu-hybrid-workflow Delta

## ADDED Requirements

### Requirement: The live loop runs against one GPU host and records every run <!-- id: gpu-hybrid-loop-01 -->

A GPU project SHALL iterate its device code on exactly one GPU host at a time,
and every iteration attempt SHALL be a recorded run: what was executed, at what
revision, and what it produced. A run that produced nothing is `NOT_RUN` with
its blocker named, never a silent skip.

#### Scenario: An iteration attempt lands on the device

- **WHEN** the developer runs the device path under test on the loop host
- **THEN** the attempt is recorded with its invocation, revision and result,
  and the next attempt references the run it changes

#### Scenario: The device cannot execute

- **WHEN** the loop host refuses or lacks an artifact, a window or a capability
- **THEN** the run is recorded `NOT_RUN` with the blocker named and the loop
  moves to work the host can execute

### Requirement: Converged work is committed and pushed continuously <!-- id: gpu-hybrid-record-02 -->

Every converged step SHALL be committed and pushed to its work branch as it
converges. Work that exists only on a machine is not evidence and is not the
record; the pushed branch is the record.

#### Scenario: An iteration converges

- **WHEN** a run produces the behavior the step aimed for
- **THEN** the step lands as a commit on its work branch, pushed, and the
  commit message names the run that verified it

#### Scenario: A fix is claimed

- **WHEN** a commit message claims a fix
- **THEN** the fix was verified on disk before the message was written, and the
  message names what was read back

### Requirement: Gates run in parallel with the loop <!-- id: gpu-hybrid-gates-03 -->

The project's gate suite SHALL run on every pushed iteration, in parallel with
the device loop, and its verdicts SHALL be recorded as measured. Before
advancing a revision, the gate verdict must name that exact pushed SHA; a green
run on a superseded SHA never stands for the current code. A red gate row is
named and owned; it is never dropped, waived or retried into green.

#### Scenario: A push triggers the gates

- **WHEN** the loop pushes a converged step
- **THEN** the gate suite runs against that exact revision while the loop
  continues, and its totals are recorded as measured

#### Scenario: A gate row is red

- **WHEN** the suite reports a red row
- **THEN** the row is named with its owner in the record for that revision, and
  the loop's next steps either pay it or leave it named

### Requirement: Structural rules hold during the loop, not after it <!-- id: gpu-hybrid-structure-04 -->

The project's structural rules - file layout, module boundaries and naming -
SHALL hold at every pushed step. A loop that defers structure to the end
produces a record no review can follow.

#### Scenario: A step splits or adds files

- **WHEN** the loop adds or reshapes a module
- **THEN** the pushed step already follows the project's layout and naming
  rules, and the file split is named in the commit

### Requirement: The final code re-executes on a second GPU host <!-- id: gpu-hybrid-second-host-05 -->

After the gate suite is clean at the final revision, the device runs SHALL be
re-executed on a second GPU host at that exact revision. The second-host run is
the independent cell confirmation; its rows are recorded at the landed SHA and
a result measured on one host never crosses to the other.

#### Scenario: The final revision is gates-clean

- **WHEN** the loop's last revision passes its gate suite
- **THEN** the device battery re-runs on a second GPU host at that revision and
  both hosts' rows are recorded at it

#### Scenario: The second host disagrees

- **WHEN** the second host's run differs from the first host's recorded run
- **THEN** the difference is a release-blocking finding against that landed
  claim; the owner retracts or narrows the claim, or lands a corrective
  revision and re-runs both hosts, and neither row is generalized to the other
  host



## ADDED Requirements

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

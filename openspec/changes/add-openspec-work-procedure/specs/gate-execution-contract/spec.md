## ADDED Requirements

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

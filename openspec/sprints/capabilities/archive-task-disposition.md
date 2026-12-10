# archive-task-disposition sprint plan

Published by the 2026-12-10 realization wave (the archive task disposition
capability); the plan is written up in the receipt round. Start by locating the
implementation and a measurable entry point. Record missing or externally held
evidence before selecting an implementation change.

Route acceptance to the **spec-state owner**. Bring an archived change with
unchecked tasks and its disposition records to intake.

**Archive dispositions.** Archived tasks receive separate evidence-backed
dispositions, and live archived work is carried forward without false
completion. [Role and adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement IDs below to their source and establish who can accept disposition acceptance over the selected archived change. |
| S2. Luna writer | Use an unchecked archive task and a checked task lacking code evidence. Preserve the disposition's identity and require a fresh verdict after the carried-forward work changes. Start at the spec-state disposition tests. |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for disposition acceptance over the selected archived change. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`spec-state-13`](../../specs/archive-task-disposition/spec.md#requirement-archived-tasks-receive-separate-evidence-backed-dispositions) separate evidence-backed dispositions | unchecked archive task · checked task lacks code evidence |
| [`spec-state-14`](../../specs/archive-task-disposition/spec.md#requirement-live-archived-work-is-carried-forward-without-false-completion) carried forward without false completion | genuinely outstanding work |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Give the independent auditor the
artifact and expected digest. Mark an unexecuted check with its reason.

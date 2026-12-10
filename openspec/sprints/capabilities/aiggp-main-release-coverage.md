# aiggp-main-release-coverage sprint plan

Published by the 2026-12-10 realization wave (the main release coverage
capability); the plan is written up in the receipt round. Start by locating the
implementation and a measurable entry point. Record missing or externally held
evidence before selecting an implementation change.

Route acceptance to the **release owner**. Bring an approved main release, its
tag and its CHANGELOG heading to intake.

**Release coverage.** Approved main releases have immutable evidence: the gate
reads VERSION, demands the annotated tag on HEAD, and the CHANGELOG heading.
[Role and adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement ID below to its source and establish who can accept release acceptance over the selected release. |
| S2. Luna writer | Use a matching release and a metadata disagreement. Preserve the tag's identity and require a fresh verdict after the VERSION surface changes. Start at the release-coverage workflow. |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for release acceptance over the selected release. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`release-main-coverage-01`](../../specs/aiggp-main-release-coverage/spec.md#requirement-approved-main-releases-have-immutable-evidence) immutable release evidence | the existing workflow verifies a matching release · main and release metadata disagree · generated reports are the entire change · local release rehearsal |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Give the independent auditor the
artifact and expected digest. Mark an unexecuted check with its reason.

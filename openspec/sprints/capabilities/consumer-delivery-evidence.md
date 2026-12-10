# consumer-delivery-evidence sprint plan

Published by the 2026-12-10 realization wave (`qualify-consumer-delivery-evidence`);
the plan is written up in the receipt round. Start by locating the
implementation and a measurable entry point. Record missing or externally held
evidence before selecting an implementation change.

Route acceptance to the **consumer delivery owner**. Bring a hosted reference
candidate, its check receipts and an approved promotion target to intake.

**Delivery evidence.** The consumer qualification proves its declared runner
path, promotion verifies candidate and artifact evidence, required checks are
enforced before protected promotion, and the deployment readback matches the
approved target. [Role and adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement IDs below to their source and establish who can accept delivery acceptance over the selected candidate and target. |
| S2. Luna writer | Use the hosted reference candidate and a stale evidence fixture. Preserve the receipt's identity and require a fresh verdict after the promotion target changes. Start at [tests/test_consumer_promotion_rehearsal.py](../../../tests/test_consumer_promotion_rehearsal.py). |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for delivery acceptance over the selected candidate and target. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`ci-consumer-qual-01`](../../specs/consumer-delivery-evidence/spec.md#requirement-consumer-qualification-proves-its-declared-runner-path) declared runner path | hosted reference candidate is evaluated · a required gate cannot run in the selected environment |
| [`ci-consumer-qual-02`](../../specs/consumer-delivery-evidence/spec.md#requirement-consumer-promotion-verifies-candidate-and-artifact-evidence) promotion verification | approved artifact is accepted · evidence is stale, skipped, or for another artifact |
| [`ci-consumer-qual-03`](../../specs/consumer-delivery-evidence/spec.md#requirement-required-checks-are-enforced-before-protected-promotion) pre-promotion enforcement | a failed required check is found · a check runs only after promotion |
| [`ci-consumer-qual-04`](../../specs/consumer-delivery-evidence/spec.md#requirement-deployment-readback-matches-the-approved-promotion-target) deployment readback | the target reports the approved artifact · runtime evidence cannot be matched |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Give the independent auditor the
artifact and expected digest. Mark an unexecuted check with its reason.

Coordinate overlapping work with [define-consumer-evidence-boundary](../../changes/archive/2026-12-10-define-consumer-evidence-boundary/sprint-plan.md).

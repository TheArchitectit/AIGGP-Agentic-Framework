# fleet-app-enrollment-evidence sprint plan

Published by the 2026-12-10 realization wave (the fleet-app enrollment
evidence capability); the plan is written up in the receipt round. Start by
locating the implementation and a measurable entry point. Record missing or
externally held evidence before selecting an implementation change.

Route acceptance to the **fleet enrollment owner**. Bring an enrollment
requirement, its enforcing site and a sealed proof output to intake.

**Enrollment evidence.** Every enrollment requirement carries exact
implementation and test traceability, and the proof outputs are sealed and
credential-safe. [Role and adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement IDs below to their source and establish who can accept enrollment acceptance over the selected requirement and proof output. |
| S2. Luna writer | Use a hermetic fixture as the evidence and a requirement with no enforcing site. Preserve the seal's identity and require a fresh verdict after the credential surface changes. Start at the fleet-app enrollment tests. |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for enrollment acceptance over the selected requirement and proof output. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`fleet-app-10`](../../specs/fleet-app-enrollment-evidence/spec.md#requirement-enrollment-requirements-have-exact-implementation-and-test-traceability) exact traceability | requirement has no enforcing site · hermetic fixture is the evidence |
| [`fleet-app-11`](../../specs/fleet-app-enrollment-evidence/spec.md#requirement-enrollment-proof-outputs-are-sealed-and-credential-safe) sealed credential-safe outputs | verified enrollment evidence · no live signed output |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Give the independent auditor the
artifact and expected digest. Mark an unexecuted check with its reason.

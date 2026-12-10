# consumer-evidence-boundary sprint plan

Published by the 2026-12-10 realization wave (`define-consumer-evidence-boundary`);
the plan is written up in the receipt round. Start by locating the
implementation and a measurable entry point. Record missing or externally held
evidence before selecting an implementation change.

Route acceptance to the **consumer integration owner**. Bring evaluator
output, a declared immutable subject and a consumer authorization point to
intake.

**The boundary.** Evaluator output is evidence about a declared immutable
subject and execution context — it is not runtime authority, a grant of
effect, or proof that every client surface was intercepted. [Role and adapter
assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement IDs below to their source and establish who can accept consumer acceptance over the selected subject and policy. |
| S2. Luna writer | Use a passing check that is not an effect grant and a consumer authorization. Preserve the evidence's subject identity and require a fresh verdict after the provenance changes. Start at the hub coherence consumer-boundary tests. |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for consumer acceptance over the selected subject and policy. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`coh-consumer-evidence-01`](../../specs/consumer-evidence-boundary/spec.md#requirement-evaluator-evidence-does-not-authorize-consumer-effects) evidence does not authorize effects | a passing check is not an effect grant · consumer authorizes a permitted effect |
| [`coh-consumer-evidence-02`](../../specs/consumer-evidence-boundary/spec.md#requirement-required-evidence-is-validated-against-the-exact-subject-and-provenance) exact subject and provenance | matching evidence is accepted for consideration · evidence subject or version differs |
| [`coh-consumer-evidence-03`](../../specs/consumer-evidence-boundary/spec.md#requirement-mandatory-checks-fail-closed-and-advisory-checks-remain-non-authorizing) fail-closed mandatory, non-authorizing advisory | required evidence is unavailable · advisory check is unavailable |
| [`coh-consumer-evidence-04`](../../specs/consumer-evidence-boundary/spec.md#requirement-tenant-and-tool-context-comes-from-trusted-consumer-state) trusted consumer state | untrusted content attempts to choose tenant or tool |
| [`coh-consumer-evidence-05`](../../specs/consumer-evidence-boundary/spec.md#requirement-coverage-claims-name-the-checked-consumer-surfaces) coverage claims name surfaces | a secret is present in input context |
| [`coh-consumer-evidence-06`](../../specs/consumer-evidence-boundary/spec.md#requirement-consumer-evidence-is-minimized) Consumer evidence is minimized | sensitive content is present |
| [`coh-consumer-evidence-07`](../../specs/consumer-evidence-boundary/spec.md#requirement-consumer-acceptance-tests-have-no-external-effects) Consumer acceptance tests have no external effects | required outcome matrix runs locally |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Give the independent auditor the
artifact and expected digest. Mark an unexecuted check with its reason.

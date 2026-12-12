# openspec-proof-gate sprint plan

Published by the 2026-12-10 vacuous-green review (`add-openspec-proof-gate-requirements`);
the plan rides the publication. Start by locating the implementation and a
measurable entry point. Record missing or externally held evidence before
selecting an implementation change.

Route acceptance to the **spec-state owner**. Bring a requirement, its
proof binding and the current tree to intake.

**The proof gate.** Every openspec requirement binds to its coded work
(requirement id -> source file(s) -> sha256), verified at the current tree by
a hard gate that refuses green without a digest-bound proof — an empty scan,
a recorded absence, a circular entry and a sha-less entry are each refused.
[Role and adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement IDs below to their source and establish who can accept proof acceptance over the selected requirement and tree. |
| S2. Luna writer | Use a marked source file, a digest-bound gap entry and the four refused shapes (empty scan, absence, circular, sha-less). Preserve the ledger's identity and require a fresh verdict after any proven file changes. Start at [tests/test_openspec_proof_gate.py](../../../tests/test_openspec_proof_gate.py). |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for proof acceptance over the selected requirement and tree. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`rule-proof-01`](../../specs/openspec-proof-gate/spec.md#requirement-every-requirement-binds-to-its-coded-work) every requirement binds to its coded work | the marker's file resolves and hashes · one discovery serves both consumers |
| [`rule-proof-02`](../../specs/openspec-proof-gate/spec.md#requirement-the-check-re-resolves-and-re-hashes-the-current-tree) the check re-resolves and re-hashes | hash drift is caught · a new requirement without a ledger entry fails |
| [`rule-proof-03`](../../specs/openspec-proof-gate/spec.md#requirement-the-proof-surface-is-digest-bound) the proof surface is digest-bound | a sha-less entry fails · a circular entry fails · a recorded absence fails the check |
| [`rule-proof-04`](../../specs/openspec-proof-gate/spec.md#requirement-an-empty-scan-is-never-green) an empty scan is never green | the empty tree fails · an unrecorded feature fails the audit |
| [`rule-proof-05`](../../specs/openspec-proof-gate/spec.md#requirement-the-artifact-names-the-requirement) the artifact names the requirement | the artifact names the requirement · an artifact that never names the requirement fails |
| [`rule-proof-06`](../../specs/openspec-proof-gate/spec.md#requirement-the-manifests-entries-carry-an-independent-acceptance) the entries carry an independent acceptance | the acceptance holds · the acceptance is missing or self-certified · the acceptance is stale |
| [`rule-proof-07`](../../specs/openspec-proof-gate/spec.md#requirement-the-acceptance-claim-states-the-bindings-it-verified) The acceptance claim states the bindings it verified | the regeneration seals the claim / a writer labels itself the verifier / the procedure records the residual / the claim is read as proof of behavior |
| [`rule-proof-08`](../../specs/openspec-proof-gate/spec.md#requirement-the-acceptance-claim-is-re-derivable) The acceptance claim is re-derivable | re-derived / drifted artifact / no seal |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Give the independent auditor the
artifact and expected digest. Mark an unexecuted check with its reason.

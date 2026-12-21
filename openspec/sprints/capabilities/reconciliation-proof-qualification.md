# reconciliation-proof-qualification sprint plan

The capability published with the 2026-12-20 archive of
`qualify-dg02-reconciliation-proof-gaps`. Its three requirements are
EXERCISED: the named tests and the sealed bundles are recorded in
`openspec/evidence/dg02-recon-proof-01..03` and in the state ledger.

Route acceptance to the **fleet manager maintainer and the operator for any
live lane**. Bring disposable fleet records or a reconciliation package with
declared inputs to intake.

**Session adapters.** Use the native entry point. Add a carrier-specific run
only if a change also affects session startup. [Role and adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement IDs below to their source and establish who can accept package behavior and any separate operator-owned claim. |
| S2. Luna writer | Exercise the reconciler's identity and drain-refusal paths from the named controls. Start at [fleet-manager/tests/test_dg02_recon_proof.py](../../../fleet-manager/tests/test_dg02_recon_proof.py). |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for package behavior and any separate operator-owned claim. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`dg02-recon-proof-01`](../../specs/reconciliation-proof-qualification/spec.md#requirement-identity-inputs-are-explicit-and-immutable) Identity inputs are explicit and immutable | halted is an identity input / existing identity compatibility is preserved / result collections are mutated |
| [`dg02-recon-proof-02`](../../specs/reconciliation-proof-qualification/spec.md#requirement-missing-observation-evidence-is-fail-safe) Missing observation evidence is fail-safe | silent draining host |
| [`dg02-recon-proof-03`](../../specs/reconciliation-proof-qualification/spec.md#requirement-qualification-evidence-is-independently-sealed) Qualification evidence is independently sealed | incomplete proof |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed outcomes, exit status and receipt location. Give the independent auditor the artifact and expected digest. Mark an unexecuted check with its reason.

The sealed bundles are `openspec/evidence/dg02-recon-proof-01`,
`openspec/evidence/dg02-recon-proof-02` and `openspec/evidence/dg02-recon-proof-03`;
the terminal ledger rows were appended with the publication.

[Published specification](../../specs/reconciliation-proof-qualification/spec.md) and [sprint dispatch](../../SPRINTS.md).

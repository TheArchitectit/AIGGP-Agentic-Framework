# gitlab-runner-image-provenance sprint plan

Published by the 2026-12-10 realization wave (the GitLab runner-image
provenance capability); the plan is written up in the receipt round. Start by
locating the implementation and a measurable entry point. Record missing or
externally held evidence before selecting an implementation change.

Route acceptance to the **fleet supply-chain owner**. Bring a signed image
reference, its provenance attestation and a pinned digest to intake.

**Image provenance.** The provenance is cryptographically bound to the image
digest, and the offline preflight rejects what it cannot verify. [Role and
adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Sprint assignments

| Sprint and role | Work product |
| --- | --- |
| S1. Lead | Pin the spec and repository revision. Map the requirement IDs below to their source and establish who can accept supply-chain acceptance over the selected image reference and trust key. |
| S2. Luna writer | Use a signed reference, an unapproved signer and a digest mismatch. Preserve the attestation's identity and require a fresh verdict after the trust key rotates. Start at the runner-image provenance gate. |
| S2. Luna evidence collector | Trace the chosen scenarios from input to output. For each ID, record the fixture, source and test revisions, expected outcome, observed result and evidence location. Flag any absent fixture. |
| S3. Independent auditor | In another session, replay the cited entry point at the recorded SHA. Compare the results to the acceptance scenarios below, including refusals where specified. Return a verdict per ID and identify untested boundaries. |
| S4. Lead and accountable owner | Recheck the receipts for supply-chain acceptance over the selected reference and trust key. Publish the accepted scope or document the outstanding decision. Record the final SHA and the applicable checks. |

## Requirement acceptance

| ID and published contract | Scenarios to account for |
| --- | --- |
| [`glf-image-prov-01`](../../specs/gitlab-runner-image-provenance/spec.md#requirement-gitlab-runner-image-provenance-is-cryptographically-bound) cryptographically bound provenance | signed provenance matches the pinned digest · signer or trust key is not approved · digest does not match provenance |
| [`glf-image-prov-02`](../../specs/gitlab-runner-image-provenance/spec.md#requirement-offline-preflight-rejects-unverifiable-image-references) offline preflight rejects | provenance is missing or unverifiable offline |

## Evidence handoff

Record the source and test revisions, actual inputs, expected and observed
outcomes, exit status and receipt location. Give the independent auditor the
artifact and expected digest. Mark an unexecuted check with its reason.

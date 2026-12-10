# Published contract review

**Review date:** 2026-12-01

**Scope:** Tasks 1.1 and 1.2 source-contract inventory. No wire-format change is proposed.

## Contracts reviewed

| Contract | Existing responsibility | Boundary retained by this change |
| --- | --- | --- |
| `evidence-and-attestation` (`coh-ev-01` through `coh-ev-07`) | Canonical evidence, subject binding, signing, minimal disclosure, and package approval | A consumer validates the supported evidence and its trust chain. Evidence alone does not grant effect authority. |
| `decision-contract` (`coh-dec-01` onward) | Deterministic decisions, exit codes, and error outcomes | A consumer denies mandatory effects when the result is ERROR, missing, or inconsistent. |
| `evaluation-context` (`coh-ctx-*`) | Trusted evaluation time, subject, policy references, and context binding | Tenant and tool context comes from the consumer's authority and is checked against the evaluated subject. |
| `adoption-and-policy` (`coh-pol-*`) | Central policy identity, anti-rollback, advisory escalation, and adoption state | The consumer selects mandatory versus advisory behavior under its trusted policy. The evaluator cannot promote advisory findings into grants. |
| `integrations` (`coh-int-*`) | Named integration points and their supported behavior | Coverage is limited to explicitly integrated and verified entry points. |

The implementation entry points reviewed are `hub/coherence/evidence.py`,
`hub/coherence/context.py`, `hub/coherence/policy.py`, `hub/coherence/attest.py`,
and the related existing tests in `tests/test_hub_coherence_*` and
`tests/test_evidence_integrity.py`.

## Contract boundary

The proposal is additive. It defines consumer duties for selecting checks,
providing trusted context, binding results to the immutable subject and
provenance, choosing mandatory or advisory handling, limiting route coverage
claims, and authorizing effects. It introduces no schema, evaluator protocol,
trust root, identity issuer, or authorization service.

The existing capabilities describe evidence production and verification.
They do not establish that every consumer route invokes verification or that
an evaluator result authorizes an external effect. The consumer fixture must
therefore exercise its own decision boundary before recording a local fake
effect. Production policy, deployment, tenant identity, and real consumer
rollout remain outside this fixture's evidence.

## Acceptance mapping

- Exact subject and trusted-context match permits a local fixture effect only
  after consumer-side result validation.
- Mandatory failed, missing, skipped, unavailable, unsupported, stale, or
  mismatched evidence denies before the fake sink records an effect.
- Advisory results retain findings and uncertainty and never issue authority.
- Agent-supplied context cannot replace consumer-trusted context. Evidence
  excludes raw prompts, credentials, and unrelated content.
- Unintegrated routes are reported unsupported. Local tests make no universal
  interception claim.
- Allow, deny, unavailable, and mismatch cases use a fake sink with no external
  writes.

These cases map the existing contracts into the consumer boundary. They do not
change any published wire format or claim a production integration.

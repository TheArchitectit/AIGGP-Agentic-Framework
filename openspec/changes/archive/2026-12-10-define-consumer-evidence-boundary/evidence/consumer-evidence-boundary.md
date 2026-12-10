# Consumer evidence boundary — the definition record

**Requirements:** consumer-evidence-boundary (coh-consumer-evidence-01..07)
— the boundary between an evaluator's evidence and a consumer's effect
authorization.

## The boundary

An evaluator or guardrail check returns EVIDENCE; the consuming application
makes the EFFECT decision. The boundary is structural: the evaluator's
output is an input to the decision, never the decision itself — and the
consumer's context comes from the consumer's own trusted authority, never
from the evaluator's output or subject-controlled input.

## coh-consumer-evidence-01 — evidence, not authorization

An evaluator or guardrail check returns evidence under its supported
contract and does NOT itself authorize a consumer effect. The consuming
application makes the effect decision.

- The boundary's binding instance: the hub's coherence gate
  (coh-int-05 — "the monitor is the FLEET ADAPTER for the coherence gate's
  CI conclusion; any non-passing conclusion must surface, never
  default-allow") — the monitor TRANSPORTS the conclusion; it does not
  compute one. And the OAP side: the `devgate.oap-evidence/v2` contract
  (observe_only by construction — "it never authorizes an OAP effect").

## coh-consumer-evidence-02 — verify every required check before a mandatory effect

Before a mandatory effect, the consumer invokes or verifies every required
check using the supported versioned contracts; it validates that each result
is supported, complete, and bound.

- The binding instance: the OAP pre-effect gate (internal/policy
  pre_effect_audit.go — the durable audit intent precedes the high-risk
  effect) + the effect-gate admit (effect_gate.go — the default-deny per
  operation before dispatch).

## coh-consumer-evidence-03 — the classification comes from trusted policy

The consumer obtains the advisory or mandatory classification from its
trusted policy, not from evaluator output or subject-controlled input. In a
mandatory path, failed/missing/skipped checks block.

- The binding instance: the consumer's policy epoch + the grant state (the
  canonical decision — decide.go; the classification is the policy's, the
  evaluator's output is evidence about the check, not about the
  classification).

## coh-consumer-evidence-04 — context from the consumer's trusted authority

The consumer derives tenant and tool context from its own trusted, versioned
authority and passes only opaque references required by supported contracts.
Repository content, prompts, and subject-controlled input never become
context.

- The binding instance: the OAP envelope (the tenant/subject digests bound
  at the decision; the wire carries opaque references — subject_digest,
  policy_digest, context_digest — never the content).

## coh-consumer-evidence-05 — entry points identified, unverified declared

A consumer integration identifies the entry points and effect classes that
invoke its required checks. An entry point without verified integration
remains declared unsupported or unverified.

- The binding instance: the effect registry (internal/effectreg — the
  machine-readable descriptor registry of every production effect entry
  point; the coverage workflow enumerates them; an unregistered entry point
  is the violation).

## coh-consumer-evidence-06 — redaction and digest conventions

Consumer evidence uses existing supported redaction and digest conventions.
It does not include raw prompts, credentials, or unrelated subject content
as proof.

- The binding instance: the audit redaction (internal/audit/redaction.go —
  classification-driven redaction before persistence/export) + the digest
  conventions (the domain-separated digests — sha256:<hex> — the wire's
  bound fields).

## coh-consumer-evidence-07 — the acceptance tests

Acceptance tests exercise allow, deny, unavailable, and mismatch outcomes
with hermetic fixtures and a fake effect sink. The tests verify that no
external system write occurs.

- The binding instance: the effect-gate battery (internal/policy
  intent_test.go, revalidate_test.go, scheduled_gate_test.go — the allow/
  deny/unavailable/mismatch outcomes against the memory intent store + the
  fake sink) + the day-one batteries (day_one_effect_gate.py-style hermetic
  fixtures — "zero executor calls" assertions).

## The boundary in one line

**The evaluator returns evidence; the consumer makes the decision; the
consumer's context comes from the consumer's trusted authority; the evidence
carries opaque digests; the entry points are enumerated; the redaction is
the convention's; and the tests exercise all four outcomes hermetically.**

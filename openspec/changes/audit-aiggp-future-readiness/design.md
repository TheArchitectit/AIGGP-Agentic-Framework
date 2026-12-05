# Design — AIGGP business readiness assessment

## Assessment boundary

The readiness record is a navigational and decision artifact. It reports
what the repository can demonstrate at one immutable revision and routes
deployment-specific acceptance to the organization that owns that deployment.
It does not change the evaluator, issue trust, or imply a certification.

Use four distinct evidence classes in every business claim:

1. **Source contract** — code/spec defines behavior, but may not prove it is
   exercised or deployed.
2. **Hermetic qualification** — pinned fixtures and tests prove bounded
   behavior on the tested revision and environment.
3. **Operational observation** — a named, intended host/consumer run proves
   only that deployment's observed behavior.
4. **Accountable acceptance** — the business, security, data, platform, or
   service owner accepts a named use, risk, and operating objective.

No class substitutes for a later class. In particular, source-tree status,
passing fixtures, archived changes, and CI do not prove a customer's live
control plane or authorize effects.

## Workstream routing

| Business decision | Owning package | Readiness evidence required |
| --- | --- | --- |
| Can an adopter reproduce the required checks and block promotion? | [`qualify-consumer-delivery-evidence`](../qualify-consumer-delivery-evidence/proposal.md) | Eligible runner, pinned source/tools, complete gate run, failed/missing/skipped controls, protected-path enforcement and destination digest readback. |
| Can a consumer trust results before taking an effect? | [`define-consumer-evidence-boundary`](../define-consumer-evidence-boundary/proposal.md) | Trusted context, exact subject/provenance binding, deny-before-effect controls, advisory semantics, unsupported route accounting, and no external writes from fixtures. |
| Can a selected monitor recover safely? | [`qualify-monitor-recovery`](../qualify-monitor-recovery/proposal.md) | State manifest, integrity and path checks, fenced writer, staged restore, authenticated convergence, alert continuity, and measured recovery against an owner-set objective. |
| Can a source release be promoted with the intended artifact? | [`DG-22 release preparation`](../dg22-prepare-approved-main-release/proposal.md) | Approved version/source, required checks, immutable artifact identity, consumer approval, rollback/recovery reference, and independent receipt review. |
| Are requirements actually proven? | [`DG-02 evidence reconciliation`](../dg-02-evidence-ledger-reconciliation/README.md), [`DG-04`](../dg-04-archive-task-reconciliation/tasks.md), and capability owners | Requirement-level source/test history, accepted sealed evidence, independent review, and canonical lifecycle transition. Current DG-02 roster remains UNPROVEN. |
| Is a selected bank/customer deployment accepted? | [`bank platform fit`](../audit-bank-ai-tooling-platform-fit/tasks.md) and adopter-owned records | Named owner decisions for identity, entitlement, data, policy, deployment, recovery, operations, support, and any external compliance or contractual obligations. |

Optional forge, runner, product, or shared-control-plane work is activated only
when its owner selects it. Keep those dependencies outside a narrow hosted
engineering-governance pilot until selected.

## Sprint and agent handoffs

The report's S0–S4 sequence is dependency-driven. The writer prepares
source-pinned receipts and does not self-accept them. A separate auditor gets
the candidate, commands, inputs, expected results, observed results, exact
revision, and artifact digests. The lead reconciles findings and reruns the
repository gates. Adopter owners provide decisions only for their own systems.

For an unavailable account, host, approval, or evidence artifact, preserve the
task as open and record `NOT_RUN` with the owner/dependency. Do not replace
that result with simulated success or a general readiness label.

## Non-goals

- No new customer identity, policy, evidence, approval, or attestation protocol.
- No organization-wide claim about SOC 2, ISO, regulatory compliance, data
  residency, privacy, support SLA, or operational availability.
- No production credentials, customer data, or external side effects in
  qualification fixtures.
- No state-ledger transition or DG-02 baseline roster modification.

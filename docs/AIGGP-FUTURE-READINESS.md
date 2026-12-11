# AIGGP business readiness gap analysis

Current review: December 5, 2026. Source baseline `26ed88af3473b0a3f01e34aae941a3b271bdd133` (`origin/main`). This replaces the November 25 snapshot below; older references remain historical evidence only.

DevGate ships engineering gates, templates, OpenSpec evaluation, and runner
monitoring. The wider AIGGP integration remains a proposal. The project can
start a reference consumer workflow with the current gates, then qualify
protected promotion, a runtime evidence boundary, and monitoring recovery.
Platform or production readiness requires evidence from the intended
deployment and the team that owns it.

The bank assessment maps the 46-slide technical plan to the services that
own each control and the evidence needed to accept it. It is a planning
assessment, not customer acceptance or a bank deployment.
[Bank AI tooling platform fit](../openspec/changes/audit-bank-ai-tooling-platform-fit/bank-platform-fit.md).

The current generated OpenSpec index lists 69 published specs: 20 CLOSED,
one DEFERRED, 23 UNPROVEN, one OPEN, and 24 UNKNOWN. These are lifecycle
dispositions, not a product certification. DG-02 has 17 review batches for
all 182 baseline requirements; all 182 are still UNPROVEN because review
dispositions and synthetic tests do not substitute for accepted,
requirement-specific evidence bundles and provenance. See the [OpenSpec
index](../openspec/INDEX.md) and [DG-02 review index](../openspec/changes/archive/2026-12-10-dg-02-evidence-ledger-reconciliation/README.md).

## Readiness decision

**Decision: not qualified for general business or production operation on
repository evidence alone.** The source is suitable for a bounded engineering
governance evaluation and a synthetic or read-only reference pilot, subject to
the adopting team's own security, data, identity, deployment, and operational
acceptance. There is no repository evidence for a named customer's production
environment, tenant isolation acceptance, business recovery objectives,
support/on-call commitment, contractual data handling, or an external
compliance attestation. Those items are NOT ESTABLISHED here, rather than
assumed absent from every deployment.

Do not describe this codebase as a complete AIGGP enterprise platform. Its
current verified product boundary is engineering gates, templates, OpenSpec
evaluation, and runner monitoring. Runtime integrations, effect authority,
production promotion, and the wider AIGGP deployment remain consumer- and
operator-owned work.

## Business-use gap register

| Area | What the repository establishes now | Business-readiness gap and accountable handoff |
| --- | --- | --- |
| Reference delivery | CI, pinned tool bootstrap, hosted-pilot receipts, protected-path fixtures, and local negative controls exist. | A consumer must qualify the exact runner, check set, branch protection, artifact, approval, and recovery reference on its own deployment path. Delivery and release owners own this evidence. See [delivery tasks](../openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/tasks.md). |
| Runtime trust and effects | OAP is observe-only; evidence and decision contracts exist; a proposed consumer boundary keeps authorization at the receiver. | A consumer must prove trusted identity/context, exact subject and policy binding, mandatory fail-closed behavior, bounded route coverage, revocation, and durable audit before any effect. Runtime, identity, data, and target owners own separate decisions. See [consumer-boundary tasks](../openspec/changes/archive/2026-12-10-define-consumer-evidence-boundary/tasks.md). |
| Security and privacy | A threat model and scoped security policy describe evaluator and monitor trust surfaces. | The index still marks security boundaries UNPROVEN. No customer-specific identity, data entitlement, retention, residency, privacy review, penetration assessment, or compliance attestation is established by these repository artifacts. Security and data owners provide the selected deployment's evidence. |
| Operations and recovery | Runbooks describe operations; monitor state has an inventory and a proposed recovery qualification package. | Backup/restore schemas, atomic restore, writer fencing, post-restore heartbeat reconciliation, alert continuity, and agreed recovery objectives are still tasks. The monitor maintainer and operator must rehearse these on the intended host. See [monitor recovery tasks](../openspec/changes/archive/2026-12-10-qualify-monitor-recovery/tasks.md). |
| Release and supply chain | Release checks, immutable action references, checksum inventory, source-candidate records, and a release-coverage workflow exist. | The DG-22 release package still needs owner selection/approval and independent review. A consumer must bind reviewed source, required checks, approved digest, and recovery/rollback evidence at its enforcement point. See [DG-22 tasks](../openspec/changes/archive/2026-12-10-dg22-prepare-approved-main-release/tasks.md). |
| Requirements and claims | The OpenSpec catalog, evidence ledgers, validators, and 17 DG-02 batches make uncertainty visible. | All 182 DG-02 rows remain UNPROVEN; the generated index also contains UNKNOWN specs and active qualification changes. Never turn checked tasks, passing fixtures, or batch seals into product-wide maturity claims. DG-02 and each capability owner own their row-level evidence. |
| Customer acceptance and service ownership | The bank fit package maps a technical plan to owning functions and next receipts. | No customer, named service owner, support/on-call SLA, contractual terms, live runtime integration, or production change approval is evidenced here. The adopter's business, security, platform, data, and service owners must supply these; source maintainers cannot sign for them. See [bank fit tasks](../openspec/changes/audit-bank-ai-tooling-platform-fit/tasks.md). |
| Optional integrations | GitLab forge and fleet-manager paths have fixture-based contracts and explicit adoption boundaries. | Optional integrations require their own pinned live instance, authorization, parity, operations, recovery, and owner acceptance when adopted. They do not gate a narrow hosted engineering-governance evaluation. |

## Bounded internal S0 disposition — 2026-12-05

The owner approved an internal-only profile for the Guardrails MCP consumer using Codex, a synthetic runbook, read-only retrieval, a controlled Gateway provider, $0 external spend, and stop-at-any-time / cleanup-on-failure limits. The exact selected app/client/environment, synthetic identity boundary, required outcomes and remaining provider setup are in the [current top-level handoff](../HANDOFF-AIGGP-Agentic-Framework.md) and the separately maintained Guardrails producer handoff. This satisfies profile selection only for the bounded internal engineering evaluation. It does not select an external adopter or establish adopter release authority, customer data scope, deployment/service profile, or business acceptance; those S0 items stay open.

## Ordered business qualification sprints

These are gates and handoffs, not promises of duration. Sprints S1–S4 require
an adopting organization and named accountable owners; absent owners keep the
work `NOT_RUN` and block a production-readiness claim.

| Sprint | Dependency and work | Exit tests and evidence | Handoff |
| --- | --- | --- | --- |
| S0 — Select the use case | Business owner selects one application, data class, deployment profile, and read-only or action scope; security/data/platform owners name evidence requirements. | Signed scope, owner matrix, trusted identity source, data boundaries, required checks, target, recovery objective, and support expectations; unresolved items explicitly `NOT_RUN`. | Business sponsor → consumer CI, runtime, security, data, platform, and service owners. |
| S1 — Qualify reference delivery | Depends on S0. Start with `qualify-consumer-delivery-evidence`; reuse existing clean-hosted and protected-path receipts. | Clean-runner full check set; positive and failed/missing/skipped controls; exact source/tool/artifact digests; wrong-source and wrong-digest rejection at the consumer enforcement point. Tests and protected deployment readback are owned by the adopter. | Consumer CI/release owner → independent auditor, with pinned candidate and receipts. |
| S2 — Qualify runtime boundary | Depends on S0; can run parallel with S1 using synthetic data. Start with `define-consumer-evidence-boundary`. | Matching allow; deny, unavailable, stale, wrong-subject, unsupported-version and wrong-context controls; no effect before policy; advisory uncertainty preserved; fake effect sink shows zero unauthorized writes; evidence excludes prompts and credentials. | Runtime/identity/data/target owners → separate security audit and adopter acceptance. |
| S3 — Qualify operations and recovery | Depends on S0 and selected deployment. Start with `qualify-monitor-recovery`; use only disposable or explicitly adopted test state. | Consistent manifest/digest; corrupt/unsafe input refusal preserves old state; single-writer fencing; restore followed by authenticated reconciliation; alert continuity; observed recovery duration against owner-set objective. Live host result is required for an operational claim. | Monitor maintainer/operator → independent recovery reviewer and platform owner. |
| S4 — Release and business acceptance | Depends on accepted S1–S3 evidence. Start with DG-22 and the bank-fit owner matrix as applicable. | Strict OpenSpec and traceability at candidate SHA; matching required checks/source/artifact/approval/rollback binding; release owner approval; customer security/privacy/legal/procurement/service decisions captured separately. | Independent auditor → lead/release owner for reconciliation; accountable customer owners retain approval authority. |

**Promotion rule:** an item is ready only for the scope demonstrated by
current, exact-revision evidence and the accepting owner. An adopter's
acceptance cannot be inferred from upstream CI, and upstream closure cannot
authorize that adopter's production actions.

## Evidence limitations

The latest review used the repository tree, generated OpenSpec index, active
change plans, source workflows, and checked-in receipts. It did not establish
live status of an external runner, customer deployment, private integration,
or service-level agreement. Existing references to earlier audits,
qualification packages, and the [September roadmap](ROADMAP-2026-09.md)
remain pinned to their own revisions and are historical inputs, not current
acceptance evidence. Review [current OpenSpec state](../openspec/INDEX.md),
[open-item dispositions](open-items-triage.jsonl), and the exact owner package
before making a time-sensitive release or adoption claim.

The [November 25 source audit](../openspec/audits/2026-11-25-aiggp-current-audit.md),
[gap register](../openspec/audits/2026-11-25-aiggp-gap-register.md),
[integration review](../openspec/audits/2026-11-25-aiggp-integration-gaps.md),
and [verification queue](../openspec/audits/2026-11-25-aiggp-verification-queue.md)
preserve their original review scope and findings. This December 5 snapshot
updates the current status and routing without rewriting those historical
receipts.

## Upstream OpenSpec work

- [Audit AIGGP future readiness](../openspec/changes/audit-aiggp-future-readiness/tasks.md)
  maintains the source baseline and readiness record.
- [Qualify consumer delivery evidence](../openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/tasks.md)
  owns the reference workflow, required gate verification, and artifact evidence.
- [Define the consumer evidence boundary](../openspec/changes/archive/2026-12-10-define-consumer-evidence-boundary/tasks.md)
  owns compatible evidence handling and receiving-side trust boundaries.
- [Qualify monitor recovery](../openspec/changes/archive/2026-12-10-qualify-monitor-recovery/tasks.md)
  owns the single-writer recovery rehearsal and evidence.

The source of truth for task status and current workstream routing remains the
generated [OpenSpec index](../openspec/INDEX.md) and
[sprint dispatch guide](../openspec/SPRINTS.md). This review groups existing
work; it does not supersede capability specifications, close DG-02 rows, or
make external owner decisions.

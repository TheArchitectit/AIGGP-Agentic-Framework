# Sprint plan — AIGGP business readiness

**Status:** readiness audit refreshed; independent review pending. This plan
routes adopter qualification only after the adopter selects a scope and owners.
The source baseline is `26ed88af3473b0a3f01e34aae941a3b271bdd133`.

## Readiness-record review prerequisite

The assessment writer has refreshed the report at this change's source
baseline. A separate reviewer must verify the index counts and workstream
links and manually replay the record examples in
[`acceptance-record.md`](acceptance-record.md). This is a documentation
contract review; this change does not implement a readiness validator. Keep
the replay `NOT_RUN` until the independent reviewer records its input,
expected and observed disposition, revision, and verdict. This prerequisite
is outside the adopter sprint numbering below.

## Adopter sprint sequence and dependencies

| Sprint | Depends on | Writer / collector | Exit tests and evidence | Independent handoff |
| --- | --- | --- | --- | --- |
| S0 — Select adopter profile | Named business sponsor and selected application | Adopter business owner with security, data, platform and service owners | Written use/data/deployment scope; chosen runner and checks; trusted identity; effect scope; recovery, support and acceptance criteria. Missing answers are `NOT_RUN`. | Lead confirms owners and scope; no product implementation begins outside this profile. |
| S1 — Qualify delivery path | S0 | Consumer CI/release owner; use `qualify-consumer-delivery-evidence` | Exact-source/tool run; required positive and failed/missing/skipped results; protected path blocks; destination artifact readback matches approved digest. Use test consumer for first pass. | Independent auditor replays controls; release owner supplies consumer approval. |
| S2 — Qualify runtime boundary | S0; may run alongside S1 with synthetic data | Runtime/evidence writer plus identity/data collector; use `define-consumer-evidence-boundary` | Matching allow; deny/unavailable/stale/unsupported/mismatched inputs; exact subject/context binding; denied requests produce zero fake-sink effects; advisory outcome never authorizes; no sensitive payload leakage. | Separate security/runtime auditor; target owner reviews effect boundary. |
| S3 — Qualify operations and recovery | S0 and selected test environment; may run alongside S1/S2 | Monitor maintainer and operator; use `qualify-monitor-recovery` | Digest and path validation; failure preserves prior state; single-writer fence; authenticated reconciliation; alert continuity; measured time against owner-set recovery objective. | Independent operator/recovery reviewer; platform owner accepts environment-specific limits. |
| S4 — Release and business acceptance | Accepted S1–S3 evidence for exact source and selected scope | Business, security, data, platform, legal/service and release owners | Receipt matrix binds source, required checks, artifact, approval, rollback/recovery, policy and runtime behavior. Owner decisions identify accepted scope and limitations. | Independent auditor verifies receipts; lead reconciles; accountable owners retain their approval authority. |

## Roles and artifact handoffs

- **Assessment writer:** updates the report and leaves linked OpenSpec states
  and owner decisions unchanged.
- **Evidence collector:** captures checkout SHA, environment, exact command,
  fixture/subject digests, expected and observed result, exit status, and
  artifact digest. Synthetic, hosted, private-host, and adopter receipts are
  labeled separately.
- **Independent auditor:** receives the produced artifact and reproduces each
  exit control in a distinct session; records PASS/FAIL/NOT_RUN per claim.
- **Lead:** reconciles findings, repeats repository checks at the candidate
  revision, and approves only the exact bounded wording and scope.
- **Accountable owners:** select policy and accept their own runtime,
  security, data, service, recovery, release, and business decisions. A role
  assignment does not create access or approval.

## Commands and acceptance

Repository planning artifact checks:

```sh
openspec validate audit-aiggp-future-readiness --strict
openspec validate --all --strict
python3 scripts/spec_index.py --check
python3 scripts/spec_traceability.py
```

Existing downstream behavioral evidence belongs to its owner package. The
consumer delivery package includes `tests/test_consumer_promotion_rehearsal.py`;
the consumer boundary defines hermetic accept/refuse/fake-effect controls;
the recovery package defines integrity, fencing, restore, and convergence
controls. Their tests are not run or represented as passing by this audit.
Before customer or production claims, capture real environment receipts and
owner decisions; otherwise mark the item `NOT_RUN` and leave the change open.

## Sources

- [Readiness gap analysis and S0–S4 sequence](../../../docs/AIGGP-FUTURE-READINESS.md)
- [Global sprint dispatch and adapter matrix](../../SPRINTS.md)
- [Consumer delivery](../qualify-consumer-delivery-evidence/sprint-plan.md)
- [Consumer evidence boundary](../define-consumer-evidence-boundary/sprint-plan.md)
- [Monitor recovery](../qualify-monitor-recovery/sprint-plan.md)
- [DG-22 release](../dg22-prepare-approved-main-release/sprint-plan.md)
- [Bank platform fit](../audit-bank-ai-tooling-platform-fit/sprint-plan.md)
- [DG-02 evidence review](../dg-02-evidence-ledger-reconciliation/sprint-plan.md)

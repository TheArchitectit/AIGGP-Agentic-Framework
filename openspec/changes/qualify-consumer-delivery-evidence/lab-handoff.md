# Resume consumer delivery qualification in the lab

## First-sprint replay — 2026-12-05

Fresh source pin: framework `main` at
`a97976181461ea7cfec61a7f859f49957f20eb85` (tree
`ff937c46b33337133e136f71b244b7569fc8012a`). The targeted local replay
[`current-source-replay-2026-12-05.json`](receipts/current-source-replay-2026-12-05.json)
passed 11 tests and 8 subtests for the existing synthetic promotion/readback
fixture. The positive result remains `FIXTURE_PASS` / acceptance `OPEN`; the
negative controls reject missing, stale, failed, skipped, mismatched, or
unavailable evidence. The full local AIGGP regression check completed with
exit 0, no hard size blocker or scope gap; pre-existing pattern findings and
soft size warnings were reported. `openspec validate --all --strict` passed
105/105. No hosted workflow was dispatched and no deployment target was
contacted.

The internal lab owner approved, on 2026-12-05, one operator using Codex to
answer a synthetic runbook question with read-only retrieval and a controlled
Gateway provider, at zero external spend, with stop-at-any-time scope. A second
approval authorizes one agent-run integrated session of at most 30 minutes from
its first live request. The required outcomes are a correct answer cited to the
approved synthetic source, abstention when evidence does not support an answer,
and denial after revocation. On any failure: stop immediately, delete
disposable copies, retain a redacted receipt, and report in this chat. No
on-call or scheduled owner time is involved. This internal authorization grants
no customer, service, or production effect. All three integrated outcomes are
`NOT_RUN`. The AIGGP promotion fixture above does **not** exercise Codex
retrieval, citations, abstention, or revocation and does not satisfy that
acceptance profile.

Still open: connect the consumer-approved authority to the protected promotion
decision for a selected digest; obtain target readback through the adopting
deployment path; and receive adopter/service-owner acceptance. Those decisions
remain `NOT_RUN` pending their actual owners. No hosted branch-protection or
deployment action was taken in this replay.

**Checkpoint, December 1, 2026.** The November hosted pilot and the local artifact promotion rehearsal have receipts. Resume with the consumer release owner's approval interface and the deployment owner's target readback for tasks 2.2 and 4.1. Task 3.2 covers acceptance and archival. The six bank qualification tasks still require evidence from the bank's chosen environment. [Hosted pilot](hosted-pilot.md), [delivery tasks](tasks.md) and [bank qualification tasks](../audit-bank-ai-tooling-platform-fit/tasks.md).

## Fresh checkout

Use the lab's normal Git authentication for publishing. A public HTTPS clone is sufficient for reading and running the baseline. Use full history for the regression and evidence checks. These commands assume a Linux shell, Git, Python 3.12 and Node.js 20.19 or newer with npm.

```sh
git clone https://github.com/TheArchitectit/AIGGP-Agentic-Framework.git
cd AIGGP-Agentic-Framework
git switch main
git pull --ff-only origin main
git status --short --branch
git rev-parse HEAD
git merge-base --is-ancestor 53108d07184bbc81c199b985d01c0c419d9a2643 HEAD
git switch -c lab/consumer-delivery-qualification
```

The ancestry check exits zero when the lab checkout contains the reviewed baseline. If resuming an existing lab branch, switch to that branch in place of creating it. Read the current [repository instructions](../../../AGENTS.md), [pre-work checklist](../../../.guardrails/pre-work-check.md), [delivery contract](specs/consumer-delivery-evidence/spec.md) and [design](design.md). The framework scripts live at the repository root here. In the standalone consumer they run from its ignored `.devgate/` checkout.

## What is already upstream

| Work | Starting evidence |
| --- | --- |
| Bank fit assessment and PR closeout | [PR #57](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/pull/57) published the 12-area assessment, six qualification tasks and earlier merge receipts at `804e221`. [Bank assessment](../audit-bank-ai-tooling-platform-fit/bank-platform-fit.md) and [PR reconciliation](../archive/2026-11-25-reconcile-upstream-aiggp-pull-requests/evidence.md). |
| Monitor state inventory | [PR #58](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/pull/58) merged at `ab8ac7d` and completed monitor task 1.1. Start with 1.2 and its manifest/receipt schemas. The inventory identifies pending enrollment values, legacy credentials and private alert data that make raw file copying unsuitable for a backup. [Inventory](../qualify-monitor-recovery/state-inventory.md) and [monitor tasks](../qualify-monitor-recovery/tasks.md). |
| DG-02 review | Live main is `3d60adf6672809baba03000727a459f10ac1c42b`; batch 014 reviews DG02-U-157..160 and keeps all four UNPROVEN. Resume at DG02-U-161. The reconciliation proof qualification records the remaining identity, constructor, silent-drain and sealed-bundle controls. [DG-02 review index](../dg-02-evidence-ledger-reconciliation/README.md). |
| Release coverage | GitHub published v1.4.0 at the annotated tag targeting `c131115`. Its CI and Release Coverage checks passed. DG-22 tracks the outstanding owner evidence and final review. [Release verification](../dg22-prepare-approved-main-release/evidence.md#published-v140). |

## Reuse the hosted receipts

The pilot used DevGate `bdbd450e0275a05b319ce29d83f761e8ed552e69` on GitHub-hosted Linux. It exercised the real CLI, the pinned text gates, and required App checks on the disposable branch. Five cases cover a passing candidate, a charset violation, an application regression, a stale tooling pin and missing checks followed by a superseded merge revision. Each receipt distinguishes the candidate head from the merge revision that ran the checks. Use the recorded [pilot](hosted-pilot.md), [hosted receipts](receipts/hosted.json) and [branch protection readback](receipts/protected-branch.json) as inputs to the promotion rehearsal. A new candidate or runner class needs its own receipts.

## Approval and deployment readback

The current `verify_run` checks a sealed evaluation and its evidence. `verify_promotion` additionally compares the attested subject digest with the candidate. The published `coh-ev-07` contract describes detached **package** approval, binding the digest, authority, repository scope and validity window. The review found no executable verifier for a separate deployment approval in the inspected coherence implementation. An exact match between the selected and reported artifact still leaves approval unresolved. [Attestation code](../../../hub/coherence/attest.py), [detached attestation](../../../hub/coherence/attest_detached.py), [package resolution](../../../hub/coherence/package.py) and [approval contract](../../specs/evidence-and-attestation/spec.md).

| Evidence | Exercised here | Remaining owner evidence |
| --- | --- | --- |
| Promotion | Two hosted check receipts, the exact PR #65 application bytes, a signed evaluation and a separately signed, scoped fixture approval. The reference also binds the packaged artifact and pinned recovery state. | The consumer release owner identifies the trusted approver and verifies a decision through its promotion interface. |
| Readback | The local destination fixture returns the package bytes for comparison with the approved digest. | The adopting deployment path supplies a receipt from its selected target and a recovery reference for that deployment. |

Replay the [reference tests](../../../tests/test_consumer_promotion_rehearsal.py) to reproduce the [recorded rehearsal](receipts/promotion-rehearsal.json). Tasks 2.2 and 4.1 retain the owner integration and acceptance work. The fixture uses disposable keys and the signed fixture times shown in the test.

## Bank-owned work after the delivery pilot

| Bank task | Owner and next evidence |
| --- | --- |
| 2.1 and 2.2, hosted delivery and promotion | Consumer CI and release owners supply hosted checks, branch protection, artifact identity, approval and rollback evidence from the selected path. |
| 2.3, monitor recovery | Monitor maintainer and operator define recovery objectives and rehearse restore, writer fencing, heartbeat reconciliation and alert continuity using the [monitor recovery change](../qualify-monitor-recovery/tasks.md). |
| 3.1, read-only runtime pilot | Runtime and data owners use synthetic identities and records to prove scoped access, revocation and durable evidence for one named tool. [Consumer evidence boundary](../define-consumer-evidence-boundary/tasks.md). |
| 3.2, controlled action pilot | Action, identity and target owners exercise independent approval, credential scope, idempotency and reconciliation against a simulator. Record effect counts for accepted and denied cases. |
| 3.3, operational acceptance | Tenant, security and platform owners supply entitlement, policy, deployment and recovery evidence for the selected services. Keep bank-controlled receipts with the bank. Publish reusable synthetic findings upstream. |

## Validate and deliver from the lab

Run the existing targeted tests first. These commands use an isolated Python environment outside the checkout and the OpenSpec CLI version pinned by the [CI workflow](../../../.github/workflows/ci.yml).

```sh
lab_venv="$(mktemp -d)/aiggp-lab"
python3 -m venv "$lab_venv"
. "$lab_venv/bin/activate"
python3 -m pip install pytest cryptography==45.0.7 PyNaCl==1.5.0
python3 -m pytest -q tests/test_consumer_promotion_rehearsal.py tests/test_github_workflow_bootstrap.py tests/test_hub_coherence_attest.py tests/test_hub_coherence_attestation.py
npx --yes --package=@fission-ai/openspec@1.14.3 openspec validate --all --strict
python3 scripts/spec_index.py --check
python3 scripts/spec_traceability.py --root . --ratchet
```

For the next integration, use one Luna agent to implement the owner interface and another to verify decisions and destination observations independently. The lead reconciles findings, stages the intended changes, runs the pre-commit gates in `AGENTS.md`, then commits and pushes. Run staged regression with `--fail-if-empty` while there is a staged diff. For committed changes, use `--base origin/main` on the feature branch. Record the exact head SHA and wait for the applicable GitHub checks before merging. Verify the merged files on upstream `main`. Update the linked OpenSpec tasks with the receipts and archive only when their acceptance criteria are met.

## 2026-12-05 — protected promotion-path readback refresh

Fresh read-only observation of the synthetic protected consumer path at
framework source `2a6614f9` (tree `780ff6c1`). The promotion branch
`codex/reference-promotion` is protected (`strict`, `enforce_admins`) with two
required contexts: `AIGGP reference / Text integrity (charset / encoding /
corruption)` and `AIGGP reference / Synthetic source behavior`.

**Result: `NOT_RUN` for exact-head checks.** The branch head
`e4c6f336` has **zero check runs**, so neither required context is present at
that head. No open pull request names the branch; PR 61 and PR 65 are closed.
This is unchanged from the prior receipt's merge-blocking condition at the same
head — PR 65's historical CLEAN state at `27e177d3` does not establish checks
for `e4c6f336`.

Receipt: [protected-reference-consumer-readback-2026-12-05.json](receipts/protected-reference-consumer-readback-2026-12-05.json).
Limits: read-only metadata only; it does not establish an artifact approval,
detached deployment approval, or adopter acceptance. Tasks 2.2 and 4.1 remain
open.

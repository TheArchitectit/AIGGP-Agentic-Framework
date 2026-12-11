# HANDOFF — AIGGP-Agentic-Framework (DevGate upstream)

> **Project:** `AIGGP-Agentic-Framework`  ·  **Default branch:** `main`
> **Scope:** DevGate upstream: the framework the fleet consumes as .devgate/
> **This file:** `HANDOFF-AIGGP-Agentic-Framework.md` — a `HANDOFF-<project>` file. If the project name in this
> filename does not match the work you are doing, you have the wrong handoff.
> **Spec index:** [`openspec/INDEX.md`](openspec/INDEX.md)

> Start with the [generated spec index](openspec/INDEX.md) for the current
> capability and package states. See the
> [business-readiness gap analysis](docs/AIGGP-FUTURE-READINESS.md) for the
> current bounded readiness decision, dependencies, owners, and support
> boundaries. Its active [OpenSpec change](openspec/changes/audit-aiggp-future-readiness/sprint-plan.md)
> carries the qualification sequence and writer/auditor/lead handoffs.
>
> **Continuing in the lab?** The [consumer delivery handoff](openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/lab-handoff.md)
> links the hosted pilot, synthetic promotion receipt and the remaining owner approval, deployment readback and bank acceptance work.
>
> **Cheaper-agent pickup:** use the bounded [protected consumer readback packet](docs/handoffs/protected-consumer-readback-2026-12-05.md).
> It refreshes the synthetic promotion branch state with read-only requests;
> it cannot establish adopter approval or deployment acceptance.

DG-02 now has 17 reviewed batches for rows 001–182. Every baseline row
remains UNPROVEN because no row has an accepted requirement-specific evidence
bundle and trusted expected digest. Start from the [current batch index and
aggregate evidence](openspec/changes/archive/2026-12-10-dg-02-evidence-ledger-reconciliation/README.md),
not the older row-161 checkpoint. Review the current
[reconciliation proof qualification](openspec/changes/qualify-dg02-reconciliation-proof-gaps/sprint-plan.md)
for its distinct active follow-up.

For sprint pickup, select the published capability or active change in the [OpenSpec index](openspec/INDEX.md) and use its plan for role assignments, dependencies and acceptance receipts. [Sprint sequence and agent queues](openspec/SPRINTS.md).

## First readiness sprint replay — 2026-12-05

Fresh candidate: main@a97976181461ea7cfec61a7f859f49957f20eb85
(tree ff937c46b33337133e136f71b244b7569fc8012a). The consumer delivery
rehearsal replays at this source: `python3 -m pytest -q
tests/test_consumer_promotion_rehearsal.py` passed 11 tests and 8 subtests.
The revision-bound receipt and limits are recorded in
[the consumer package replay receipt](openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/receipts/current-source-replay-2026-12-05.json)
and its [lab handoff](openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/lab-handoff.md).
This is synthetic fixture evidence only; it is not a new hosted consumer run,
protected-path proof, adopter readback, Codex retrieval profile, or business
acceptance.

The bounded internal S0 profile is the Agent Guardrails MCP consumer using a
Codex client to answer one synthetic runbook question with read-only retrieval
through a controlled Gateway provider. The evidence environment used so far is
the disposable local Guardrails image/protocol harness; it does not run Codex
or retrieval. No customer/personal/operationally sensitive source or real user
identity is selected. External spend and external effects are zero. A synthetic
identity is required for the eventual Codex test. AIGGP supplies evidence
validation only and is not itself a deployed or Codex-hosted consumer.

A second owner approval on 2026-12-05 authorizes one agent-run integrated lab
session of at most 30 minutes from its first live request. Acceptance requires
a correct answer cited to the approved synthetic source, abstention without
evidence, and denial after revocation. If any outcome fails, stop immediately,
delete disposable copies, retain a redacted receipt, and report in this chat;
no on-call or scheduled owner time is involved. These outcomes are `NOT_RUN`:
the current AIGGP replay covers none of Codex hosting, retrieval, citation,
unsupported-evidence abstention, or revocation denial. The Codex controlled
provider endpoint and synthetic identity setup remain open. This S0 approval
is limited to the bounded internal evaluation; external adopter/service
acceptance and customer/production S0 remain open. Repository checks are being
rerun after receipt documentation changes.
## Identity

| Field | Value |
|---|---|
| Remote | `git@github.com:TheArchitectit/AIGGP-Agentic-Framework.git` |
| Default branch | `main` |
| Note | `DevGate-Agentic-Framework` is the **same repo** (old name); the submodule URL `DevGate-Agentic-Framework.git` resolves here |

## What this repo is

The upstream DevGate framework — the source the fleet consumes as `.devgate/`.
Gates, templates, runner standard, runner-monitor hub, and the coherence
evaluation service all originate here.

## Where things live

| Path | Purpose |
|---|---|
| `openspec/INDEX.md` | **generated** spec census — start here |
| `openspec/specs/<capability>/spec.md` | Published capability specs |
| `openspec/changes/<change>/` | Active change packages and their tasks |
| `openspec/changes/archive/` | Archived packages and dated disposition evidence |
| `scripts/` | gates (`check_*.py`, `guardrail*`) |
| `templates/github-workflows/` | consumer workflow templates incl. `text-integrity.yml` |
| `tests/` | gate self-tests; floors in `tests/expected-counts.json` |

## Reading OpenSpec status

Use the generated index and state ledger at the revision under review. An
archived package describes its disposition. Where ledger proof is required,
a capability remains `UNPROVEN` until the proving evidence is accepted.
Active change deltas describe proposed behavior. Use the referenced acceptance
records before presenting that behavior as available to consumers.

## Gates

```bash
python3 -m pytest tests/ -q
node scripts/guardrails-scan.mjs
python3 scripts/check_charset.py --repo .
python3 scripts/check_corruption.py --repo .
python3 scripts/check_manifest_join.py --repo .
python3 tests/gen_floors.py
openspec validate --all --strict
```

Never weaken a gate, skip a check, or allowlist a finding to reach green.

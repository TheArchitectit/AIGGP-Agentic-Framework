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
> **Continuing in the lab?** The [consumer delivery handoff](openspec/changes/qualify-consumer-delivery-evidence/lab-handoff.md)
> links the hosted pilot, synthetic promotion receipt and the remaining owner approval, deployment readback and bank acceptance work.

DG-02 now has 17 reviewed batches for rows 001–182. Every baseline row
remains UNPROVEN because no row has an accepted requirement-specific evidence
bundle and trusted expected digest. Start from the [current batch index and
aggregate evidence](openspec/changes/dg-02-evidence-ledger-reconciliation/README.md),
not the older row-161 checkpoint. Review the current
[reconciliation proof qualification](openspec/changes/qualify-dg02-reconciliation-proof-gaps/sprint-plan.md)
for its distinct active follow-up.

For sprint pickup, select the published capability or active change in the [OpenSpec index](openspec/INDEX.md) and use its plan for role assignments, dependencies and acceptance receipts. [Sprint sequence and agent queues](openspec/SPRINTS.md).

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

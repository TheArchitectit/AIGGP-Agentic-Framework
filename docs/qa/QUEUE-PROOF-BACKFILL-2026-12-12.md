# The proof-backfill queue (2026-12-12)

> **What this is.** The work order for closing the fleet's unbacked claims.
> The measured debt, the per-repo scope, and the ceremony every item must go
> through. **Official openspec only**: work lands through
> `openspec/changes/<change-id>/` and is published by `openspec archive`.
>
> Every number here was measured on 2026-12-12 at the listed head. Do not
> trust a number over a tree — re-measure first.

## The measured debt

| Repo | Head | TEST-MISSING | SCENARIO-UNBOUND | EVIDENCE-ONLY | UNCITED | notes |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| openagentplatform | `59e82c77` | **809** | 0 | 0 | 0 | 846 reqs; 44/85 specs carry ids |
| agent-guardrails-template | `83f9393e` | **127** | 0 | 3 | 0 | 136 reqs after the id backfill |
| radicalopenmcpplatform | `e75269bf` | **55** | 0 | 74 | 0 | docs-tree layout |
| R.A.D.1.C.A.1 | `c7d5024c` | **15** | 0 | 16 | 0 | |
| rad-gateway | `3c756356` | **6** | **4** | 3 | 2 | 385 ids blocked on proofs |
| missioncontrol | `9b5c6b3e` | **4** | 0 | 8 | 0 | |
| AIGGP (hub) | `7f91fa78` | 0 | 0 | 21 | 25 | 25 UNCITED = review, not red |

**Fleet total ≈ 1,016 TEST-MISSING.** The original queue said 274 WIRED — the
rest were invisible until the requirement ids were backfilled.

## The ceremony (every item, no exceptions)

This is `docs/OPEN-SPEC-WORK-PROCEDURE.md` applied to a backfill item. The
three rules that decide whether a backfill is real:

1. **A marker is a claim.** `// spec: <rid>` (or the language's comment form)
   goes on the file that *implements* the requirement. Never on a file chosen
   to make a counter move.
2. **A binding names a control that fails when the requirement breaks.** If
   you cannot name one, the requirement stays unbound and you say so.
3. **Cell + row + bundle are one diff.** A row cites a commit that exists
   (the marker commit), never its own.

### Steps

```
# 0. measure first, at the real head
python3 <hub>/scripts/implementation_audit.py --root . --json /tmp/red.json

# 1. open an official change package
mkdir -p openspec/changes/<change-id>/specs/<capability>
#   proposal.md  — what and why (the scope, the measured before-state)
#   tasks.md     — the items, checked off as they land
#   specs/...    — spec deltas (only if requirement text must change)

# 2. per requirement: find the implementation, mark it, bind the control
#    (marker + test + closure cell)

# 3. cells + ledger rows + sealed bundles — ONE commit per coherent batch

# 4. the ceremony
python3 <hub>/scripts/regenerate_openspec.py --root .

# 5. publish
npx -y @fission-ai/openspec@1.14.3 archive <change-id>
npx -y @fission-ai/openspec@1.14.3 validate --all --strict
python3 <hub>/scripts/spec_state_gate.py --repo .   # must end OK
```

## Per-repo scope and acceptance

| # | Repo | Scope | Acceptance |
| --- | --- | --- | --- |
| 1 | openagentplatform | 809 unbacked; 41 specs still carry no ids | red measured at the new head; every bound claim names a control; gate OK |
| 2 | agent-guardrails-template | 127 unbound (125 newly id'd + 2 host-gated) | same |
| 3 | radicalopenmcpplatform | 55 unbound (38 name no verification, 15 carriers collect no tests, 2 missing paths) | same |
| 4 | R.A.D.1.C.A.1 | 15 unbound | same |
| 5 | rad-gateway | 6 + 4 + the **385-id/proof** blocker | ids land only with honest proofs; the proof gate must not be weakened |
| 6 | missioncontrol | 4 unbound | same |
| 7 | hub | 25 UNCITED (collective suites) | each reviewed: marker added where the test really covers it, or rebound |

## What not to do

- **Never mass-promote.** A cell whose Verification names a file that never
  mentions the requirement is the pattern rejected three times this week.
- **Never weaken a gate.** The detector fixes this week (third-party paths,
  uncited bindings, status transitions, `file:line`) were all found by runs —
  if you think a detector is wrong, report it, do not edit it to pass.
- **Never fabricate a row.** `from`/`to` the history does not support is a
  lie the gate catches.
- **NOT_RUN is honest.** A requirement that cannot be demonstrated (no
  Windows host, no Postgres, no operator receipt) stays unbound with its
  blocker named.

## Named decisions (owner, not agents)

1. **v1.9.0 release cut** — `Release Coverage` has been red since main moved
   past v1.8.1 (~25 commits of gate work). Cutting it is VERSION + CHANGELOG
   heading + annotated tag, then `regenerate_openspec.py`.
2. **missioncontrol's inbound webhook** — RESOLVED 2026-12-12: production-only
   ingress with owner allow + deny lists, requirement amended, cell EXERCISED
   with its row and bundle (`9b5c6b3e`).

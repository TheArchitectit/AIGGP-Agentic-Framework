# The overnight queue (2026-12-12 → 2026-12-13)

> Two streams, one per repo, one writer per repo. Stream A is the **gate
> suite** (every repo's CI runner carries all 29 AIGGP openspec gates).
> Stream B is the **proof backfill** (close the unbacked claims). Both run
> through the official openspec ceremony.
>
> Everything here is measured at the listed heads. Re-measure first.

## Stream A — the gate suite (the measured gap)

`scripts/gate_coverage_check.py --repo <path>` reports it. A gate counts as
covered only when its script is **named in the repo's CI workflow text AND
shipped by the repo**. Measured 2026-12-12:

| Repo | Head | gaps / 29 | missing classes |
| --- | --- | ---: | --- |
| AIGGP (hub) | `58c2b553` | **0** | — (the reference) |
| R.A.D.1.C.A.1 | `0a06c342` | **29** | ships none of the suite's scripts |
| agent-guardrails-template | `d0aba59d` | **28** | same |
| openagentplatform | `70ce2543` | **28** | same |
| rad-gateway | `85c496a0` | **28** | same |
| missioncontrol | `e290d559` | **26** | |
| radicalopenmcpplatform | `ce6b223` | **24** | ships some (its own `gates/`) |

**The job per repo:** vendor the suite (or fetch it from a pinned hub ref),
add `.github/workflows/aiggp-openspec-gates.yml` (or wire into the existing
CI) so every one of the 29 runs, and make
`gate_coverage_check.py --repo .` read **0 gaps**. A gate the repo cannot run
(No DB, no container runtime) reports `NOT_RUN` with its blocker — it is
never dropped.

The suite definition is `.guardrails/openspec-gate-suite.json` in the hub.
Copy it with the scripts; the coverage gate reads it from the repo's own
`.guardrails/` or falls back to the hub's copy.

## Stream B — the proof backfill (the measured red)

| Repo | Head | TEST-MISSING | The work |
| --- | --- | ---: | --- |
| openagentplatform | `70ce2543` | **1,186** | 383 ids landed; the red grew because they became countable. Largest: endpoint-agent 53, rmm-core 46, rmm-operations 46, data-model 44, remote-access 36 |
| rad-gateway | `85c496a0` | **365** | 359 ids landed (proof 452/458); 26 ids not landed by class; 6 named-unproven (`ci-repo-sync`) |
| agent-guardrails-template | `d0aba59d` | **21** | 121 rows, 106 bundles landed; 4 behavior-pending |
| radicalopenmcpplatform | `ce6b223` | **8** | each needs a disposable deployment or an operator drill |
| missioncontrol | `e290d559` | **2** | `coder-req-02` (owner decision), `fleetci-req-04` (App private key) |
| R.A.D.1.C.A.1 | `0a06c342` | **0** | done |
| AIGGP (hub) | `58c2b553` | **0** | 21 EVIDENCE-ONLY (classified) |

**Fleet total ≈ 1,582 TEST-MISSING.** Each closing batch = marker on the
implementing file + a control that fails when the requirement breaks + cell +
row + sealed bundle in one diff, then `regenerate_openspec.py`, then
`openspec archive` + `validate --all --strict` + `spec_state_gate` OK.

## Stream C — the defects the agents found (reported, not fixed)

Each is a gate defect or a layout gap. Fix them where they live (the hub owns
the detectors; the repo owns its layout).

| # | Where | Defect |
| --- | --- | --- |
| 1 | hub | **A skipped ratchet is invisible**: the self-gates job dies at *Failure-registry hygiene* and later steps (completion audit, charset, regeneration, floors) are *skipped* — the ratchet never evaluates. `if: always()` is missing on those steps |
| 2 | hub | `regenerate_openspec.py` scans `root/openspec/**/spec.md` only — **docs-tree repos read NOT_RUN** (openmcp). Match `spec_discovery.find_spec_files` |
| 3 | hub | the audit's UNCITED message prints `uncited[:2]` — a cell naming four uncited files reads as two |
| 4 | hub | `implementation_audit.tests_in()` spawns `pytest --collect-only` per file per requirement, uncached — a full run is ~20 min |
| 5 | hub | `seal-gap-acceptance.py` self-certifies when the writer runs `regenerate_openspec.py`; `--verifier != actor` is a label, not independence |
| 6 | RADCA | repo-local `scripts/openspec_index.py --check` disagrees with the fleet `spec_index.py` (different catalog format) — the committed INDEX.md is fleet-rendered |
| 7 | OAP | `STATUS_LINE` is case-sensitive (`**STATUS: COMPLETE**` is invisible); the 500-char advisory counts the `<!-- id: -->` marker as requirement text |
| 8 | gateway | the corruption allowlist is dead in exact-range mode (`scan_diff(diff, {}, …)`) — a legitimate ledger rotation reads as a substitution flip |
| 9 | gateway | any gap-manifest change is unpushable without an authority review (re-sealing rotates the digest = the same flip shape) |
| 10 | openmcp | `openspec validate` FAIL (4 long texts, 11 warnings) — requirement-prose re-cut, deliberately not smuggled into bindings work |

## Named decisions (owner, not agents)

1. **v1.9.0 release cut** — `Release Coverage` red since main passed v1.8.1.
2. **`coder-req-02`** — dispatching on every observed PR risks a loop against
   the coder's own PRs. Posture needed.
3. **`crates/plugins/src/event_bus.rs`** (openmcp) — orphan module: declare or
   delete.
4. **gateway's 26 unlanded ids** — 8 process rules with no single artifact,
   5 record deliverables, 2 `go.mod`-only, 3 behaviour-with-no-file, 8 not
   reached. Accept as named-absent, or require an artifact each.

## Rules (unchanged)

- A marker is a claim: it goes on the implementing file.
- A binding names a control that fails when the requirement breaks.
- Cell + row + bundle are one diff; a row cites a commit that exists.
- Never weaken a gate to move a number. Report it instead.
- NOT_RUN with a named blocker is honest; a silent skip is not.

# Detector input honesty — the five fleet-reported defects (2026-12-13)

> Hub-owned repairs for the defects the overnight run surfaced and the fleet
> reported (openmcp, RADCA, mc, AGT). Change package:
> `openspec/changes/archive/2026-12-13-detector-input-honesty/`. Every number
> below was measured on this host, on the tree named beside it.

## 1. Three gates ignored `.guardrails/scope.json`

| Probe | Before | After |
| --- | --- | --- |
| `gate_report.py --subject-tree` on this repo | 13,581 files hashed | 3,354 files |
| the same on radicalopenmcpplatform (88 GB `target/`, 146,786 files) | 2m25s | 0.17s (1,044 files) |
| `semantic-scan.mjs --list-checkers` there | 150,582 inputs, 2m37s (report line hashed the tree) | 2 inputs, 0.21s |
| `rules_check.py` there | CANNOT VERIFY after the 30 s budget expired | OK (the listing is O(1); the budget is 120 s and names its cause) |
| `evidence_claim_check.py` there | did not finish in 25 min (timeout 124) | 0.5s, 1,042 files, 10 findings, **0 from `target/`** |
| `evidence_claim_check.py` on this repo | 3,264 files (incl. `.pytest_cache`, `actions/*/dist`) | 3,154 files - the 110 dropped are provably build/state files |

The ten remaining consumer findings are in `THIRD_PARTY_LICENSES.md` (5),
`scripts/new-tool-plugin.sh` (4) and its own `pattern-rules.json` (1): consumer
scope, not framework scope.

## 2. `gen-checksums.py` crashed on a deleted manifest file

Reproduced on a clone of the pre-fix head: `FileNotFoundError` traceback,
exit 1, no verdict. After: `VERIFY FAIL - 2 problem(s)` naming
`scripts/rules_check.py: tracked and manifest-listed but absent from the
working tree`, and `generate` refuses to ship the hole.

## 3. Bundled registry rows cited unreachable SHAs

`FAIL-85c13236` -> `eba70e8`, `FAIL-e2521720` -> `0ce23d8`,
`FAIL-08035fbf` -> `3bedc45` (the same fixes on main, verified by message and
by the affected files), recorded in an append-only re-base log in the registry.
The checker now tests REACHABILITY (`rev-list <sha> --not --all`): the owner
FAILS, a consumer reports the row as NOT_RUN (exit 3) with the row, sha and
owner named. Measured: the owner's gate went from red-on-tooling-rows to
`0 error(s), 0 not-run claim(s)` over 166 entries.

## 4. `implementation_audit` read "pytest missing" as "collects no tests"

A shadowed `python -m pytest` (a real ImportError) now yields
`TEST-NOT-RUN: the named verification could not be evaluated: ... the test
runner exited 1: ImportError: pytest is not installed`, `stats.not_run == 1`,
and no TEST-MISSING. The ratchet is unchanged (TEST-MISSING +
SCENARIO-UNBOUND = 0 at this head) and CI fails by name when any NOT_RUN
exists, so the ratchet cannot be certified over an unevaluated claim.

## 5. The acceptance claim's independence

Still a label (`independence_scope: process-label`) - that is the honest state.
What changed is that the claim is now RE-DERIVABLE: it records its bindings
(id -> path -> sha256) and the four commands an auditor re-runs, and
`seal-gap-acceptance.py --check` re-resolves them without writing (exit 0
clean, 1 on drift, 3 with no seal). The regeneration runs it on every push.

## Verdicts, each at the head named beside it

- pytest: 2,836 passed / 3 skipped (`9291dd5`). Per-file runner: 3,383 passed
  across 270 files (`305b060`). The two later commits are a test-fixture
  compaction (its own suite re-ran green) and a blank line in three spec
  files (the spec suites re-ran green).
- `openspec validate --all --strict`: 103/103 (`1f2e3b5`).
- spec-state: reconciled, 5 commits (`1f2e3b5`, `--base HEAD~5`).
- completion audit: 363 requirements, 0 unbacked (ratchet 0), 0 NOT_RUN
  (`1f2e3b5`).
- spec traceability: 337/357 covered, 20 advisory-uncovered - the same 20 ids
  as the base (`1f2e3b5`).
- gate suite: 29/29 named and shipped, 0 gaps (`1f2e3b5`).
- checksums, proof check, index check, acceptance re-derivation, regeneration
  `--check`: OK (`1f2e3b5`).
- a fresh clone of the pushed head: `failure_registry_check` 0 errors /
  0 not-run claim(s) over 166 entries, checksums OK, proof OK, seal `--check`
  OK, both control files 24 passed (`6e52995`, the registry content is
  unchanged since).

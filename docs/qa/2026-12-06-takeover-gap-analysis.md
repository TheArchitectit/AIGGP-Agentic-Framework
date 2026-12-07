# AIGGP-Agentic-Framework takeover gap analysis, 2026-12-06

Last Updated: 2026-12-06

Basis: `main` at 611698e7 (plus the two takeover fixes below). Latest tag `v1.4.6` (commit 96af77a, 2026-12-04); main is 49 commits ahead of it. Findings come from running the repository's own gates locally, not from a hosted run.

## 1. Current vs delivered

- `scripts/check_charset.py` failed on two spots (a pytest progress line of dots in `openspec/changes/qualify-dg02-zig-base-fw-screen-gaps/evidence.md`, and a section sign in the dg-02 `ceremony/CEREMONY.md`). Both fixed in dae351e. The gate reports OK across 2283 files.
- The pinned gitleaks 8.30.1 full-history scan (`scripts/secret-scan.sh --all`) had 4 findings with no disposition: two synthetic redaction-test constants in `tests/test_coh_ev_qualification.py` and `tests/test_coh_rt_qualification.py`. Dispositioned by rule and path in `.guardrails/secret-allowlist.json` (888f710). The scan now shows 458 findings, all allowlisted.
- `check_encoding.py` is OK (2285 files).

## 2. Current vs proposed

- 49 commits since `v1.4.6` are not in a tagged release.

## 3. Gaps

| ID | Gap | Lane | Status |
|---|---|---|---|
| AIGGP-1 | CI results for dae351e and 888f710 not read at write time | CI | Open |
| AIGGP-2 | A release cut after v1.4.6 (49 commits ahead) | owner decision | Open |
| AIGGP-3 | Hosted exact-head receipts for the fleet gates on the new head | CI / local CI | Open |

## 4. Rules that applied

No allowlist rule was weakened. Dispositions are rule plus path with a stated reason. Nothing is claimed beyond what the gates printed.

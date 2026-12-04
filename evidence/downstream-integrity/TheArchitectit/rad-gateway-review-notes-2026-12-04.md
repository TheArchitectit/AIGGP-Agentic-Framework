# Independent corruption-range review — TheArchitectit/rad-gateway

**Review ID:** `radgw-daemon-gap-closure-20261204-f76ab92f1f63`
**Range:** `c4d9a997d35432637b5426b76455fb066868800d` → `f6ae75094b6d13d31b75199cb91b264604dcb645` (target tree `f76ab92f1f6345741f9324461254ba46701dc600`, confirmed as `f6ae7509^{tree}`)
**Reviewer:** independent (detached review; did not author the flagged changes)
**Date:** 2026-12-04

## Summary verdict

**All three "substitution flip" findings are intentional, meaningfully-correct
documentation rewrites. No corruption signature found in any of them or
anywhere else in the range.** The flips are shape-flagged because whole status
paragraphs and task blocks were replaced with near-equal-length content —
exactly what a wholesale "uncovered/planned → CLOSED with evidence" status
transition looks like. Every substantive claim I spot-checked against real
artifacts held.

## Per-finding verdicts

### 1. `docs/sprints/openspec/changes/2026-12-02-gap-daemon-03.md:12` — INTENTIONAL REWRITE

Replaces the two "uncovered, planned, not executed" bullets with a CLOSED
status and exit-evidence pointer. Coherent English, correct markdown links,
correct relative paths (`../../../openspec/...`, `../2026-11-30-ci-daemon-token-lifetime/evidence/...`
resolve correctly). Claims checked:

- "Fresh traceability measurement reports `daemon-03: covered (mode=advisory)`"
  — **VERIFIED**: I ran `python3 .devgate/scripts/spec_traceability.py --root . --report`
  at the target revision; output includes `daemon-03: covered (mode=advisory)`
  and `daemon-04: covered (mode=advisory)`, `53/86 requirements covered`.
- "29/29 hub tests" at AIGGP v1.4.5 `2900c59` — **VERIFIED**: in a detached
  worktree at `2900c59`, `pytest tests/test_hub_token_refresh.py
  tests/test_hub_token_lifetime.py tests/test_hub_auth_integration.py` →
  **29 passed**.
- "gateway pin-contract suite 5/5" — **VERIFIED**: `python3 -m unittest
  tests.tooling.test_daemon_token_pin_contract` → 5 tests, 0 failures (ran at
  the target revision).

### 2. `openspec/changes/2026-12-02-gap-daemon-03/tasks.md:26` — INTENTIONAL REWRITE

Converts the four open task checkboxes to `[x]` and replaces the
status/acceptance blocks with per-scenario evidence. This is the largest flip
(98% char change) because the acceptance paragraph was fully rewritten with
evidence. Claims checked:

- Named implementation tests (`test_successful_atomic_refresh_preserves_enrollment_and_mode`,
  `test_mint_failure_leaves_old_file_byte_identical`,
  `test_injected_replace_failure_preserves_old_complete_file`, etc.) —
  **all 6 named tests exist** at pin `2900c59` in AIGGP.
- All 5 named gateway pin-contract tests exist in
  `tests/tooling/test_daemon_token_pin_contract.py` and pass; the suite is
  **genuinely behavioral** — it executes the consumed pin's
  `hub-token-refresh.sh` via subprocess against a fake mint in a temp HOME and
  imports the real `hub.github_client`, not source-presence checks.
- Live probe A claims: journal `ERROR: mint failed; previous file left intact`,
  "0 token-shaped lines", before/after sha256 byte-identical
  `c461f3b0…a89aad` — **VERIFIED verbatim** in
  `openspec/changes/2026-11-30-ci-daemon-token-lifetime/evidence/owner-window-probes-2026-12-04.txt`
  (Probe A section: hash pair `c461f3b096e3611df6d9238591ad51e900e912f2e1f91bc3726741f624a89aad`
  both sides, `BYTE_IDENTITY=PRESERVED`, secret-shape count 0).
- Pin-adoption claim (v1.4.3 `abe50cc` → v1.4.5 `2900c59`, old pin lacks
  `hub-token-refresh.sh`) — **VERIFIED**: both commits exist in
  AIGGP-Agentic-Framework; `templates/runner-monitor/hub-token-refresh.sh`
  exists at `2900c59` and is absent at `abe50cc`. The range updates all 6 pin
  references (ci.yml ×3, devgate-gates.yml, drift-scan.yml,
  test_archive_review.py) to `2900c59e30a6653868331f4671d883c980133a69`; the
  remaining `abe50cc` occurrences at the target are historical prose in
  v1.4.3-adoption documents, not live pins — consistent with "0 old remnants".
- "delta patch-identical … patch-id `e27561e3…`" — **VERIFIED exactly**:
  `git diff 89fcd011 d31d48d4 | git patch-id --stable` and
  `git diff 3d46931 21f6684 | git patch-id --stable` both yield
  `e27561e3e0fee404db484880b9eaf8040fb99540`, matching the v1.4.5 release-evidence
  doc's claim of rebased-line patch identity.

### 3. `openspec/changes/2026-12-02-gap-daemon-04/tasks.md:28` — INTENTIONAL REWRITE

Same structure as finding 2 (daemon-04 tasks + evidence). Claims checked:

- Named implementation tests (e.g. `test_retry_crossing_expiry_stops_before_second_request`,
  `test_health_readback_refuses_elapsed_expiry_without_another_poll`,
  `test_read_error_reuses_only_trusted_unexpired_token`) — **all 9 named tests
  exist** at pin `2900c59`.
- Probe B diagnostic `"token file read failed; using cached token only until
  2026-12-04T18:40:01Z"`, `github_auth_state=degraded`,
  `monitoring_healthy=false` — **VERIFIED verbatim** in the receipt.
- Probe C diagnostic `"token expired at 2026-12-04T17:00:00Z; refresh required"`,
  `github_auth_state=unavailable`, `monitoring_healthy=false` — **VERIFIED
  verbatim** in the receipt.
- Honest-limitation behavior is preserved (the live suspend/boot clock-skew
  variant is recorded NOT_RUN in both the tasks file and the receipt — the
  rewrite does **not** overclaim it), which is affirmative evidence against a
  corruption/cover-up pattern.

## Cross-cutting checks

- **Corruption scan of the full range diff** (all added lines, Python
  category-level scan): no U+FFFD, no control/format/private-use characters
  (Cf/Cc/Co), no zero-width or bidi-override characters, no mojibake
  sequences. The only non-ASCII characters in added content are ordinary
  typography: U+2013/U+2014 dashes, U+2026 ellipsis, U+2192 arrow, U+2264/U+2265
  comparisons — consistent with the authors' prose style elsewhere in the repo.
- **Evidence artifacts** (`owner-window-probes-2026-12-04.txt`,
  `deployed-hub-source-2026-11-30.patch`, `test_daemon_token_pin_contract.py`)
  are valid UTF-8 with the same benign typography only. The receipt is
  internally consistent (timeline 17:44:34Z→17:52:07Z, hashes, modes,
  leftover-artifact checks) and contains no real secret values (lengths/prefix
  shapes only).
- **Other range files** (`docs/sprints/openspec/changes.md`,
  `2026-12-02-gap-daemon-04.md`, `tests/tooling/test_archive_review.py`,
  workflows) are small, consistent status/pin updates; no flip findings and no
  corruption signatures.
- **Target tree** `f76ab92f1f6345741f9324461254ba46701dc600` confirmed as the
  tree of `f6ae7509`. The working tree is clean (the review's Python runs
  left only regenerable `__pycache__` caches, which were removed; no tracked
  file in rad-gateway was modified by this review).

## Anomalies (non-blocking)

1. **Numeric inconsistency `39/86` vs `53/86`.** The exit-evidence bullets in
   the two sprint-row files (`docs/sprints/openspec/changes/2026-12-02-gap-daemon-03.md`
   and `…-04.md`) say "the measured covered/uncovered ID set (39/86, …)",
   while the tasks files, `docs/sprints/openspec/changes.md`, and my own fresh
   measurement at the target revision all say **53/86 covered (33 uncovered)**.
   The 39/86 figure is not reproducible from the target revision and appears
   to be a stale or mistyped number. This is a **documentation defect, not
   corruption** — the operative closure claims (daemon-03/04 covered) are the
   same in both versions and independently reproduced. Recommend the author
   correct 39/86 → 53/86 in a follow-up.
2. The receipt's probe-C disclosure (fake file was mode 664 during the probe
   window due to EPERM) is recorded honestly rather than hidden — noted here
   as positive evidence of non-fabricated reporting.

## Method

First-hand `git diff c4d9a997..f6ae7509 -- <file>` for each flagged file;
receipt cross-read; test names grepped at the pinned SHA in AIGGP; suite run
at the target revision (5/5) and at pin `2900c59` (29/29 in a throwaway
detached worktree, removed after); patch-ids recomputed with
`git patch-id --stable`; traceability re-run with the pinned
`spec_traceability.py`; Python Unicode-category scan over every added line in
the full range diff and over the three evidence artifacts.

# AIGGP v1.4.4 source candidate evidence

**Candidate source:** `89fcd0112e2193b15ebfc9fadb34727bd484e372`
(tree `5806d54355bd07ee33fdc34e607e72a0818b0138`, branch `codex/auth-selection-readback`)

**Purpose:** source qualification for the sweep-hardening and CI token-readback
topics. The candidate contains the qualified sweep commit
`137ee77066deea972425707e2e6a93054463c959`
(tree `81fba3f811351401e8ebd2668d2d5a682983e7f2`). The separate daemon-token
candidate `d31d48d430208a117293fe610cf54de5882a09f5` is **not** part of this
release source; its adoption stays with Gateway and the operator.

## Topic behavior

Both topics qualified against the v1.4.3 release commit
`abe50cc43bb85c6d1390dcff60970a9795e69b62` as their baseline. The sweep
implementation is `f2a8ed241eb9ad7dcecee6fad21399bb55c1e423`; the tier
implementation is `9c6836cbbfe5d3e61cd16ea6ee6578b4e8f15ec5`.

| Requirement | What the isolated controls exercised |
|---|---|
| `sweep-01` | Classified primary, secondary and ambiguous rate limits. An ordinary permission rejection stayed a permission failure. Retry timing came from response headers. |
| `sweep-02` | A new Python process respected the saved wait time, resumed unfinished work and kept local registry alerts active. Checkpoints excluded credentials and had permissions 0600. |
| `sweep-03` | Distinguished declaration, installation reach and scanned repositories. Incomplete or contradictory installation data stayed unknown. |
| `sweep-04` | The six-repository partial report named all unfinished entries. An incomplete scan with findings retained them and returned 4. A complete scan with findings returned 1. |
| `tier-01` | Exercised configured App, unset App, empty mint and empty workflow-token selection at each of the four workflow sites. Verified the actual credential selected in each temporary fixture. |
| `tier-02` | Exercised mode, tier and selection reporting, five always-run routes with missing credentials and T2 full-fleet refusal. The secret-fleet output retains its legacy `default-only` value. |

See the in-repo qualification evidence:
[sweep synthetic evidence](../../openspec/changes/qualify-sweep-hardening/synthetic-evidence.md)
and [tier evidence](../../openspec/changes/qualify-ci-token-readbacks/evidence.md).

## Candidate progression

Four candidates ran CI with `publish=false` on the owner remote. The two
earlier candidates are preserved with their failures rather than omitted:

| Candidate | Commit | Native and App results |
|---|---|---|
| Original sweep | `6014da5bab0bc4df2dfef34e099462d5023f1433` | 5 passed, 2 failed (test-suite manifest join, stale report mutation), 7 matching App receipts |
| Test-count correction | `1c69aafb858298df0815d5961dc8865870832ba4` | 6 passed, 1 failed (retained mutation failure), 7 matching App receipts |
| Sweep | `137ee77066deea972425707e2e6a93054463c959` | 7 passed, 0 failed, 7 matching App receipts |
| Tier readback | `89fcd0112e2193b15ebfc9fadb34727bd484e372` | 7 passed, 0 failed, 7 matching App receipts |

The final sweep mutation exercises the actual heartbeat reader; a separate
outage mutation puts the network call before the local registry check. The
report, scan-view and fleet-sweep batteries caught 18/18, 16/16 and 12/12
mutations respectively, and their four, two and one prose controls survived.

## Sweep battery · `137ee77066de`

Branch `codex/sweep-hardening`. Issuers are GitHub Actions (`15368`) and the
owner App (`2550930`).

| Job | Native result | CI-HOST-A runner and start (UTC) | GitHub receipts |
|---|---|---|---|
| Secret scan (pinned gitleaks over the pushed range) | success | ci-host-a-devgate-spare2 (26) · 2026-12-02T21:03:51Z | [Job 143782442651](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970212632/job/143782442651) · [App 143792741210](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143792741210) |
| DevGate gates on DevGate | success | ci-host-a-devgate (23) · 2026-12-02T21:04:04Z | [Job 143782443086](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970212632/job/143782443086) · [App 143792765627](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143792765627) |
| Specs (openspec strict + traceability) | success | ci-host-a-devgate-spare1 (27) · 2026-12-02T21:03:51Z | [Job 143782443142](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970212632/job/143782443142) · [App 143792795520](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143792795520) |
| Evaluator image builds with its contracts (coh-rt-08) | success | ci-host-a-devgate-podman (28) · 2026-12-02T21:03:51Z | [Job 143782443348](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970212632/job/143782443348) · [App 143792812703](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143792812703) |
| Test suite (Python + Node) | success | ci-host-a-devgate-spare2 (26) · 2026-12-02T21:04:28Z | [Job 143782443450](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970212632/job/143782443450) · [App 143792834449](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143792834449) |
| The evaluator itself is attacked (fw-*) | success | ci-host-a-devgate-spare1 (27) · 2026-12-02T21:04:36Z | [Job 143782443478](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970212632/job/143782443478) · [App 143792855077](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143792855077) |
| Publish evaluator image to GHCR (S4) | skipped | No runner assigned | [Job 143782446154](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970212632/job/143782446154) · no App receipt expected |
| Open-item gates (detects; does not block a push) | success | ci-host-a-devgate (23) · 2026-12-02T21:03:49Z | [Job 143782415865](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970209504/job/143782415865) · [App 143792876908](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143792876908) |

- **The evaluator itself is attacked (fw-*)** skipped Allowlist health (advisory).

Native test log summaries: 2,242 passed, 10 skipped, 221 subtests (283.26s);
438 passed plus 392 subtests (4.09s); 7 passed (0.76s). Per-file runner total:
2,595 passed, 0 failed across 188 files. The
[test-level receipt](../../openspec/changes/qualify-sweep-hardening/corrected/native-test-dispositions.json)
names the 10 skipped pytest cases.

## Tier battery · `89fcd0112e21`

Branch `codex/auth-selection-readback`. Issuers are GitHub Actions (`15368`)
and the owner App (`2550930`).

| Job | Native result | CI-HOST-A runner and start (UTC) | GitHub receipts |
|---|---|---|---|
| Secret scan (pinned gitleaks over the pushed range) | success | ci-host-a-devgate (23) · 2026-12-02T21:05:53Z | [Job 143783272069](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970441222/job/143783272069) · [App 143796269893](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143796269893) |
| Test suite (Python + Node) | success | ci-host-a-devgate (23) · 2026-12-02T21:06:38Z | [Job 143783272687](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970441222/job/143783272687) · [App 143796293689](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143796293689) |
| Evaluator image builds with its contracts (coh-rt-08) | success | ci-host-a-devgate-podman (28) · 2026-12-02T21:05:07Z | [Job 143783272695](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970441222/job/143783272695) · [App 143796314442](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143796314442) |
| The evaluator itself is attacked (fw-*) | success | ci-host-a-devgate-spare2 (26) · 2026-12-02T21:12:36Z | [Job 143783272739](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970441222/job/143783272739) · [App 143796330159](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143796330159) |
| Specs (openspec strict + traceability) | success | ci-host-a-devgate (23) · 2026-12-02T21:14:09Z | [Job 143783272903](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970441222/job/143783272903) · [App 143796347551](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143796347551) |
| DevGate gates on DevGate | success | ci-host-a-devgate (23) · 2026-12-02T21:14:54Z | [Job 143783273181](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970441222/job/143783273181) · [App 143796368508](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143796368508) |
| Publish evaluator image to GHCR (S4) | skipped | No runner assigned | [Job 143783275092](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970441222/job/143783275092) · no App receipt expected |
| Open-item gates (detects; does not block a push) | success | ci-host-a-devgate (23) · 2026-12-02T21:05:19Z | [Job 143783233167](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46970432643/job/143783233167) · [App 143796389379](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143796389379) |

- **The evaluator itself is attacked (fw-*)** skipped Allowlist health (advisory).

Native test log summaries: 2,249 passed, 10 skipped, 221 subtests (284.55s);
438 passed plus 392 subtests (3.68s); 7 passed (0.72s). Per-file runner total:
2,716 passed, 0 failed across 189 files. The
[test-level receipt](../../openspec/changes/qualify-ci-token-readbacks/tier/native-test-dispositions.json)
names the 10 skipped pytest cases and all 7 passing tier cases.

## Scope and honest limits

Publication was intentionally skipped on all four candidates (`publish=false`).
The native jobs exercised synthetic inputs on CI-HOST-A. A live fleet sweep,
shared-hub changes, fallback with production credentials, image promotion,
and Gateway adoption are outside these runs. The infrastructure helper used
for verification is pinned at `9273f4877b6c0dffbbc63b421405456d995866f0`;
each App receipt identifies its native job by external ID. These were
per-candidate receipts and make no branch-protection claim. GitHub reported
`main` not protected and no repository rulesets at the 2026-12-02 API
readback; the repository owner must close or explicitly disposition that
enforcement gap. The v1.4.4 tag and GitHub Release carry their own evidence;
this report establishes source qualification only.

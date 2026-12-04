# AIGGP v1.4.5 source candidate evidence

**Qualified source:** `d31d48d430208a117293fe610cf54de5882a09f5`
(tree `dba98df0953843a1e65c5196775a78ea5b3da084`, branch
`codex/daemon-token-lifetime`), implementation
`aec5b6c5df0adc3d8ea23372dd3ec464bab576fc`, descending from the qualified
tier revision `89fcd0112e2193b15ebfc9fadb34727bd484e372`.

**Landed source:** the same four commits rebased onto the v1.4.4 line
(rebased tip `21f6684`). The rebase changed commit SHAs but not content:
the original delta `89fcd011..d31d48d4` and the landed delta `3d46931..21f6684`
are **patch-identical** (stable patch-id
`e27561e3e0fee404db484880b9eaf8040fb99540`, recomputed 2026-12-04). All
qualification receipts below attach to the qualified SHAs; the landed line
is covered by the patch-identity proof plus the fresh local gate battery at
the rebased tip.

**Purpose:** source qualification for hub credential lifetime (Gateway
requirements `daemon-03`/`mon-auth-renewal-01` and
`daemon-04`/`mon-auth-expiry-01`). Gateway adoption is a separate,
downstream act.

## Behavioral scope

| Gateway requirement | Evidence |
|---|---|
| `daemon-03` · `mon-auth-renewal-01` | A synthetic mint supplies token and expiry together. The producer uses same-directory mode-0600 replacement and preserves enrollment fields. The reader adopts the successor without restarting. The shipped timer declares two triggers 30 minutes apart. |
| `daemon-04` · `mon-auth-expiry-01` | File-mode polling and issue delivery require a previously verified, unexpired credential. Read errors permit bounded degraded reuse. Malformed, unknown or expired credentials refuse network requests. Isolated controls exercised an expiry across backoff, issue writes, and local evidence when API authentication is unavailable. |

## Owner CI and App readback (at the qualified SHA)

7 of 7 executed jobs passed. The LAB-HOST-2 App helper used infra-info revision
`da7ca5a1d9f69ddcb9c59458b89ea2e05f52466c`. Each App receipt mirrors a
completed native job after readback of the exact commit, checkout log,
conclusion and a matching physical start on CI-HOST-A.

| Job | Native result | CI-HOST-A runner · ID | Physical start UTC | Native job | App check |
|---|---|---|---|---|---|
| DevGate gates on DevGate | success | ci-host-a-devgate-spare1 · 27 | 2026-12-02T23:04:48Z | [143858432265](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46991218287/job/143858432265) | [143865307576](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143865307576) |
| Evaluator image builds with its contracts (coh-rt-08) | success | ci-host-a-devgate-podman · 28 | 2026-12-02T23:04:48Z | [143858432665](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46991218287/job/143858432665) | [143865325569](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143865325569) |
| Secret scan (pinned gitleaks over the pushed range) | success | ci-host-a-devgate · 23 | 2026-12-02T23:04:47Z | [143858432677](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46991218287/job/143858432677) | [143865341691](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143865341691) |
| The evaluator itself is attacked (fw-*) | success | ci-host-a-devgate · 23 | 2026-12-02T23:05:26Z | [143858432707](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46991218287/job/143858432707) | [143865361483](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143865361483) |
| Test suite (Python + Node) | success | ci-host-a-devgate-spare2 · 26 | 2026-12-02T23:04:48Z | [143858432716](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46991218287/job/143858432716) | [143865380295](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143865380295) |
| Specs (openspec strict + traceability) | success | ci-host-a-devgate-spare1 · 27 | 2026-12-02T23:06:05Z | [143858432759](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46991218287/job/143858432759) | [143865397089](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143865397089) |
| Publish evaluator image to GHCR (S4) | skipped | No runner | — | [143858436212](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46991218287/job/143858436212) | — |
| Open-item gates (detects; does not block a push) | success | ci-host-a-devgate · 23 | 2026-12-02T23:01:18Z | [143856448245](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46990665623/job/143856448245) | [143865414020](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143865414020) |

The App dispatched owner CI with `publish=false`. GHCR publication had no
assigned runner and is not one of the seven executed checks. **The evaluator
itself is attacked (fw-*)** skipped Allowlist health (advisory).

## Test evidence (at the qualified SHA)

Pinned Python 3.12 passed all 47 focused tests. All six independent
transport controls and seven combined producer/reader controls passed; the
six transport controls discriminated the faulty stacked base. The
scan-view suite killed 16/16 mutations with both prose controls surviving.
OpenSpec passed 99/99 items. Traceability covered 281/329 requirements. The
distribution inventory verified 167 checksums. The local schema check
skipped with no database configured. Local isolated full suite: **2,282
passed, 10 skipped, 221 subtests passed** in 135.62s.

## First candidate and correction (preserved, not omitted)

The first candidate `9db1685978444757784cde424c3df2a46707905a` recorded 6
successful jobs and one failed test job (2 failures, 2,280 passed, 10 skips,
221 subtests; failure record `FAIL-85c13236`). Both failing fixtures tried
to start the pinned Python binary with its shared library directory removed.
Fixture correction `d9667ea686aa8f28eb9a791518801897ac140d63` (failure
record `FAIL-e2521720`) supplies only the selected Linux interpreter's
library directory to the child; an independent local loader control failed
both cases with the original fixture and passed both with the corrected one.
The initial local full-suite invocation of the first candidate also hit a
host `/tmp` `config.lock` write error reproduced by minimal bare Git
initialization; the recorded replay used a private bind mount for `/tmp`
with loopback-only networking. All of this is preserved from the change package's
[evidence record](../../openspec/changes/2026-12-02-ci-daemon-token-lifetime/evidence/README.md)
rather than restated as clean history.

## Local gate battery at the landed tip (2026-12-04)

pytest **2,292 passed, 221 subtests, 0 failed**; guardrails clean; charset
OK (2,067 files); corruption OK; manifest-join OK; floors hold (161 suites,
2,292 tests); `openspec validate --all --strict` **99/99**; checksums
167/167; traceability 281/329 covered (48 advisory, unchanged pattern).

## Scope and honest limits

Publication was skipped (`publish=false`) on both candidates; no image
promotion and no Gateway pin change is established by this report. The
receipts are per-candidate and make no branch-protection claim. **Gateway
adoption of the daemon evidence (requirements `daemon-03`/`daemon-04`) is a
separate act recorded downstream** — this report establishes source
qualification and release only. The first candidate's failures and the
`/tmp` replay caveat are part of the record and must not be summarized away.

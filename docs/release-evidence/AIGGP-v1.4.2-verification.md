# AIGGP v1.4.2 Release Verification

## Qualified evaluator image

| Field | Verified value |
|---|---|
| Source release | AIGGP v1.4.1 source commit `438f3c5bf7d686793675207a8c84091a39f5bd14` |
| Source OCI tag | `sha-438f3c5bf7d6` |
| Profile | `linux-amd64-v1` (`linux/amd64`) |
| Registry image | `ghcr.io/thearchitectit/aiggp-agentic-framework/devgate-coherence` |
| Immutable manifest digest | `sha256:eb158e06c8848b070c0f9db3c0a3edee6b1d5bb4f167db074793da7ffdf32e24` |
| Identity record commit | `621c3cc03096517af83d6399fdb1001fd51ee0a9` |
| Consumer template pin | `DEVGATE_PIN=621c3cc03096517af83d6399fdb1001fd51ee0a9`; the template pins the manifest digest above |

The source OCI tag names the source snapshot; the digest names the immutable registry manifest. The OCI tag is not a Git tag. The identity check confirmed that the consumer pin reads the same profile and digest as the identity record. Anonymous registry resolution confirmed the digest is fetchable.

## Image and identity qualification

**Pre-release qualification: 18/18 real-image/identity results passed.** On CI-HOST-A, the digest-pinned image loaded both request and result schemas, returned `PASS` for valid input, and returned `ERROR` with exit code 30 for a malformed request. The local v1.4.2 release SHA passed 53 focused tests, canonical identity `CHECK_ONLY`, 164/164 manifest checksum verification, strict OpenSpec 1.14.3 validation (94/94), and full-history Gitleaks review (86 covered, 0 to fix). The separate real-container qualification recorded 3 passed checks. Schema health was SKIPPED because no database is configured.

The source build's hosted CI run is [v1.4.1 CI at source commit 438f3c5](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115); it is separate from post-release v1.4.2 CI.

## CI-HOST-A one-repository full-history secret scan

On 2026-12-02 at 04:51:33 UTC, CI-HOST-A ran the v1.4.2 `scripts/secret-scan-fleet.sh` entrypoint from commit `207b5cea2ba4a5631e159447a11b62912fe61eca`. Gitleaks 8.30.1 was downloaded into the isolated scan workspace and verified against the workflow-pinned archive checksum; the host's different system version (8.24.3) was not used.

| Measure | Result |
|---|---|
| Declared scope | One URL: `TheArchitectit/AIGGP-Agentic-Framework` |
| Scanned source | `main` and `v1.4.2` at `207b5cea2ba4a5631e159447a11b62912fe61eca`; 119 refs available |
| History scope | All refs / full history for this repository |
| Result | 1 declared, 1 scanned, state `clean`; 86 historical findings, 0 uncovered; exit 0 |
| Secret-history dispositions | 42 allowlist entries |
| DG-02 row 154 scanner coverage | One history disposition for `c551dc6d52c2c378b59b63d2dbd5467494d73725`, aggregate disposition line 154; it covered both reported locations, with 0 uncovered |

This is an AIGGP-only scan and does not represent an owner-wide fleet sweep or the state of other repositories. Row 154 coverage here is secret-scanner disposition evidence only, not an OpenSpec proof-row verdict. The original-path rerun is recorded in [GitHub Actions run 46810558004](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004). A separate push-range secret scan runs in hosted CI. A redacted report and metadata are retained with the release verification evidence.

## Post-publication registry readback

| Reference checked after publication | Registry manifest digest |
|---|---|
| `main` | `sha256:eb158e06c8848b070c0f9db3c0a3edee6b1d5bb4f167db074793da7ffdf32e24` |
| `sha-438f3c5bf7d6` | `sha256:eb158e06c8848b070c0f9db3c0a3edee6b1d5bb4f167db074793da7ffdf32e24` |
| `sha-207b5cea2ba4` | `sha256:eb158e06c8848b070c0f9db3c0a3edee6b1d5bb4f167db074793da7ffdf32e24` |
| Digest-pinned reference | `sha256:eb158e06c8848b070c0f9db3c0a3edee6b1d5bb4f167db074793da7ffdf32e24` |

The post-publish readback confirmed the previously divergent image identity is resolved. The mutable `main` value is recorded only as observed at readback.

## Release identity and hosted checks

| Release evidence | Result |
|---|---|
| Release commit | `207b5cea2ba4a5631e159447a11b62912fe61eca` |
| Annotated `v1.4.2` tag | [GitHub tag](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases/tag/v1.4.2), object `83039f798190d09a366dbd2b4e351036f1fed507`, peeled to release commit |
| GitHub Release | [v1.4.2](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases/tag/v1.4.2) — published 2026-12-02 04:50:16 UTC |
| Release Coverage | [Run 46812695944](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695944) — success |
| Release Published | [Run 46812695190](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695190) — success |
| Release CI on CI-HOST-A | [Run 46812695928](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928) — success at 2026-12-02 05:06:38 UTC |
| CI image build/schema job | [Job 143226632263](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632263) — success |
| CI image publish job | [Job 143226632292](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632292) — success; served the promoted digest |
| CI secret scan | [Job 143226632277](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632277) — success (pushed range) |
| CI specs | [Job 143226632162](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632162) — success |
| Image record/template chain | Candidate chain check passed at record commit `621c3cc03096517af83d6399fdb1001fd51ee0a9` |


## AIGGP release jobs and App checks — GitHub Actions on self-hosted CI-HOST-A

These are twelve release-specific pairs: the native check was issued by GitHub Actions on self-hosted CI-HOST-A, and the companion receipt was published by Mission Control on LAB-HOST-2 through GitHub App ID 2550930. All twelve API readbacks matched their native jobs and succeeded. GitHub currently reports no required status checks enforced on `main`. These receipts verify the AIGGP release path, not downstream installation or adoption.

| Git ref | Native GitHub Actions job | CI-HOST-A runner / start (UTC) | Mission Control App check (App ID 2550930) | Verdict |
|---:|---|---|---|---|
| `main` | [#143226631884 — Test suite (Python + Node)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226631884) | `ci-host-a-devgate` (ID 23); 2026-12-02T04:50:18Z | [App check #143234404334](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234404334) | PASS |
| `main` | [#143226632162 — Specs (openspec strict + traceability)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632162) | `ci-host-a-devgate-spare2` (ID 26); 2026-12-02T04:50:31Z | [App check #143234441524](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234441524) | PASS |
| `main` | [#143226632263 — Evaluator image builds with its contracts (coh-rt-08)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632263) | `ci-host-a-devgate-podman` (ID 28); 2026-12-02T04:50:10Z | [App check #143234475928](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234475928) | PASS |
| `main` | [#143226632264 — The evaluator itself is attacked (fw-*)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632264) | `ci-host-a-devgate-spare1` (ID 27); 2026-12-02T04:50:40Z | [App check #143234510984](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234510984) | PASS; PR-only allowlist advisory skipped (push-inapplicable) |
| `main` | [#143226632277 — Secret scan (pinned gitleaks over the pushed range)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632277) | `ci-host-a-devgate-spare2` (ID 26); 2026-12-02T04:51:40Z | [App check #143234546990](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234546990) | PASS |
| `main` | [#143226632292 — Publish evaluator image to GHCR (S4)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632292) | `ci-host-a-devgate-podman` (ID 28); 2026-12-02T04:50:41Z | [App check #143234583289](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234583289) | PASS |
| `main` | [#143226632443 — DevGate gates on DevGate](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695928/job/143226632443) | `ci-host-a-devgate-spare2` (ID 26); 2026-12-02T04:51:57Z | [App check #143234617381](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234617381) | PASS |
| `main` | [#143226630912 — Open-item gates (detects; does not block a push)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695897/job/143226630912) | `ci-host-a-devgate-spare1` (ID 27); 2026-12-02T04:50:26Z | [App check #143234655078](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234655078) | PASS |
| `main` | [#143226631037 — Main is a tagged, documented release](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695944/job/143226631037) | `ci-host-a-devgate` (ID 23); 2026-12-02T04:50:10Z | [App check #143234693080](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234693080) | PASS |
| `main` | [#143226631229 — Spec-state ledger audit (detection, not prevention)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695773/job/143226631229) | `ci-host-a-devgate-spare2` (ID 26); 2026-12-02T04:50:21Z | [App check #143234729797](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234729797) | PASS |
| `v1.4.2` | [#143226629050 — Open-item gates (detects; does not block a push)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695215/job/143226629050) | `ci-host-a-devgate-spare1` (ID 27); 2026-12-02T04:50:10Z | [App check #143234765651](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234765651) | PASS |
| `v1.4.2` | [#143226628578 — Publish the tagged release](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46812695190/job/143226628578) | `ci-host-a-devgate-spare2` (ID 26); 2026-12-02T04:50:10Z | [App check #143234801325](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143234801325) | PASS |

**Upstream workflow/App verdict: VERIFIED** — all twelve native checks and companion App receipts matched and passed.

**Downstream adoption:** outside this release verification and **UNVERIFIED**. The upstream release, image digest, and consumer template do not prove any downstream installation, repin, or execution.

## Final sign-off

- Release publication and Release Coverage: **VERIFIED**
- Release CI on CI-HOST-A: **VERIFIED SUCCESS** (2026-12-02 05:06:38 UTC; 2,684 tests passed, 0 failed across 185 files; all 30 evidence-module mutants killed, 0 survivors, 0 timeouts). The PR-only allowlist advisory was skipped because this was a push run.
- Downstream installation/adoption: **OUT OF SCOPE; UNVERIFIED**
- Overall verification verdict: **VERIFIED**

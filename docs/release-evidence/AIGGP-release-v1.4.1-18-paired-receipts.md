# AIGGP v1.4.1 — CI-HOST-A and full-history verification receipts

- Release commit: `438f3c5bf7d686793675207a8c84091a39f5bd14`.
- Annotated release: [`v1.4.1`](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases/tag/v1.4.1).
- The 12 release-specific checks and six distinct full-history dispatch checks below were published by LAB-HOST-2 GitHub App ID `2550930` and read back as completed `success`, bound to this exact commit and each native job details URL.
- CI-HOST-A evidence is labeled per row: the standard eight rows match a bounded runner start log; four rows match persistent workspace checkout reflogs. A checkout-reflog match is not described as a runner-start record. Each row gives the runner name/ID and matched UTC time.
- Gitleaks 8.30.1 swept full history across all refs plus the working tree: **86/86 finding records**, **42/42 allowlist matches**, **0 uncovered**.
- The workflow-dispatch image-publish job was `skipped` because `publish=false`, with no runner. **No green companion App check was created** for it.
- In the evaluator-attack jobs, `Allowlist health (advisory)` was the expected skipped step and remains disclosed.

## Release checks — 12

| Track | Job | Native result | CI-HOST-A runner | Host evidence | LAB-HOST-2 App check |
|---|---|---|---|---|---|
| main | [Secret scan (pinned gitleaks over the pushed range)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115/job/143197417078) | success | ci-host-a-devgate (ID 23) | matched runner-start log `2026-12-02 03:38:56Z` | [success #143221919588](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143221919588) |
| main | [Publish evaluator image to GHCR (S4)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115/job/143197417243) | success | ci-host-a-devgate-podman (ID 28) | matched runner-start log `2026-12-02 03:38:24Z` | [success #143221952808](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143221952808) |
| main | [The evaluator itself is attacked (fw-*)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115/job/143197417365) | success | ci-host-a-devgate (ID 23) | matched runner-start log `2026-12-02 03:39:24Z` | [success #143221988070](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143221988070) |
| main | [Test suite (Python + Node)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115/job/143197417431) | success | ci-host-a-devgate-spare1 (ID 27) | matched checkout reflog `2026-12-02T03:40:46Z` | [success #143222024312](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222024312) |
| main | [Evaluator image builds with its contracts (coh-rt-08)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115/job/143197417502) | success | ci-host-a-devgate-podman (ID 28) | matched runner-start log `2026-12-02 03:38:40Z` | [success #143222057968](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222057968) |
| main | [DevGate gates on DevGate](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115/job/143197417701) | success | ci-host-a-devgate-spare2 (ID 26) | matched checkout reflog `2026-12-02T03:40:55Z` | [success #143222091610](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222091610) |
| main | [Specs (openspec strict + traceability)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036115/job/143197417861) | success | ci-host-a-devgate-spare2 (ID 26) | matched checkout reflog `2026-12-02T03:42:11Z` | [success #143222125226](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222125226) |
| main | [Open-item gates (detects; does not block a push)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036093/job/143197417046) | success | ci-host-a-devgate (ID 23) | matched runner-start log `2026-12-02 03:38:31Z` | [success #143222166713](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222166713) |
| main | [Main is a tagged, documented release](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036028/job/143197416333) | success | ci-host-a-devgate (ID 23) | matched runner-start log `2026-12-02 03:38:24Z` | [success #143222209567](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222209567) |
| main | [Spec-state ledger audit (detection, not prevention)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804036088/job/143197418148) | success | ci-host-a-devgate-spare2 (ID 26) | matched checkout reflog `2026-12-02T03:42:51Z` | [success #143222247698](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222247698) |
| tag | [Open-item gates (detects; does not block a push)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804035823/job/143197416873) | success | ci-host-a-devgate (ID 23) | matched runner-start log `2026-12-02 03:39:10Z` | [success #143222286399](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222286399) |
| tag | [Publish the tagged release](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46804035954/job/143197416761) | success | ci-host-a-devgate (ID 23) | matched runner-start log `2026-12-02 03:38:44Z` | [success #143222325606](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143222325606) |

## Full-history dispatch checks — 6

Workflow dispatch run [46810558004](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004) completed successfully on `438f3c5bf7d686793675207a8c84091a39f5bd14` with `publish=false`.

| Job | Native result | CI-HOST-A runner and host record | LAB-HOST-2 App check |
|---|---|---|---|
| [Evaluator image builds with its contracts (coh-rt-08)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004/job/143219398583) | success | ci-host-a-devgate-podman (ID 28); start 2026-12-02T04:32:14Z, completed 2026-12-02T04:32:39Z | [success #143228040178](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143228040178) |
| [Test suite (Python + Node)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004/job/143219398863) | success | ci-host-a-devgate (ID 23); start 2026-12-02T04:33:58Z, completed 2026-12-02T04:42:13Z | [success #143228074020](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143228074020) |
| [Secret scan (pinned gitleaks over the pushed range)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004/job/143219398873) | success | ci-host-a-devgate (ID 23); start 2026-12-02T04:32:14Z, completed 2026-12-02T04:32:47Z | [success #143228108423](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143228108423) |
| [Specs (openspec strict + traceability)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004/job/143219398890) | success | ci-host-a-devgate-spare1 (ID 27); start 2026-12-02T04:35:48Z, completed 2026-12-02T04:36:33Z | [success #143228142038](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143228142038) |
| [The evaluator itself is attacked (fw-*)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004/job/143219398905) | success | ci-host-a-devgate-spare2 (ID 26); start 2026-12-02T04:35:57Z, completed 2026-12-02T04:49:44Z | [success #143228177269](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143228177269) |
| [DevGate gates on DevGate](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004/job/143219398918) | success | ci-host-a-devgate (ID 23); start 2026-12-02T04:32:49Z, completed 2026-12-02T04:33:56Z | [success #143228214159](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143228214159) |

## Dispatch publish job

[Publish evaluator image to GHCR (S4)](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46810558004/job/143219400891) concluded **skipped** (`publish=false`); no runner was assigned and no companion App check was created.

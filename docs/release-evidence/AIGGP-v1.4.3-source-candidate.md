# AIGGP v1.4.3 source candidate evidence

**Candidate source:** `6f2ad137908754b0e16d0a4b2349105250ebd8f9`

**Purpose:** source qualification only; this is not a v1.4.3 release receipt.

## Go marker behavior

The candidate adds `.go` to the shared requirement discovery inventory used by `spec_traceability.py` and `spec_gap_scan.py`, and to the coherence evaluator's separate marker inventory. Go implementation and test `// spec:` markers are now visible to all three consumers. Existing marker syntax and excluded paths remain unchanged. See the [source change](../../openspec/changes/2026-12-02-go-source-marker-traceability/proposal.md) and its [existing `spec-fmt-07` delta](../../openspec/changes/2026-12-02-go-source-marker-traceability/specs/requirement-id-inventory/spec.md).

## Candidate checks

| Evidence | Result |
|---|---|
| Focused Go marker suites | 64 passed |
| Strict OpenSpec validation at source candidate | 95 passed, 0 failed |
| Shipped checksums | 164/164 verified |
| AIGGP traceability | 273/321 covered; 48 uncovered (advisory, not full coverage) |
| Schema health | SKIPPED — no database configured |
| Core pytest broad rerun | 2,221 passed, 10 skipped, 221 subtests |
| Isolated per-file test runner | 2,696 passed, 0 failed across 185 files |
| Native per-file test runner on CI-HOST-A | 2,688 passed, 0 failed across 185 files |
| Fleet-manager suite | 438 passed plus 392 subtests |
| Additional independent checks | Five-case Forge parity, extraction, root anchors, and Stitcher build passed |
| Native full-history secret scan on CI-HOST-A | [Job 143711633829](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711633829): 86/86 covered, 42/42 dispositions matched, 0 uncovered |

Native core pytest on CI-HOST-A also passed with 2,221 passed, 10 skipped, and 221 subtests. The native per-file result is a separate invocation from the isolated runner and has a different total. The 10 core skips were 4 unavailable container probes, 3 unbuilt launcher-image cases, and 3 `node:sqlite` cases unavailable on Node 20. The official container build is separate evidence.

Gateway reported 26 local test failures; the initial local lane also lacked pinned `tsx`. Cached original evidence yielded 20 ordinary failed nodes (19 corruption-review cases plus one additional carrier case); Gateway reported 6 failed subtests, but the original subtest stdout was not retained. A controlled rerun resolved the 19 corruption-review failures and 6 reported subtests in an isolated `/tmp`; the additional carrier passed in the pinned rerun. The missing original stdout limits individual subtest identity claims.

The Gateway scanner comparison moved from 23/85 to 31/85 covered, making eight Go-marked requirement locations newly discoverable. The original 62-item mapping, per-item reproductions, and private links remain with the Gateway owner; public navigation is limited to the [pinned Gateway sprint index](https://github.com/TheArchitectit/rad-gateway/blob/6e53e5baca8cf0335de7dfb94e23de9dae41117d/docs/sprints/openspec/changes.md). Marker discovery is not requirement closure or proof of downstream adoption.

## Candidate native and App receipts

[GitHub Actions run 46950929996](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996) completed successfully for this exact source SHA. Seven executed native checks have seven matching readbacks from the LAB-HOST-2-published Mission Control App (App ID 2550930). GitHub Actions remains the issuer of native results; App receipts are companion readbacks.

| Native check | Source SHA | GitHub Actions job | Runner / ID | Host start (UTC) | Mission Control App receipt | Result |
|---|---|---|---|---|---|---|
| The evaluator itself is attacked (fw-*) | `6f2ad1379087` | [143711633376](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711633376) | ci-host-a-devgate / 23 | 2026-12-02T19:21:57Z | [App 143730650738](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143730650738) | PASS |
| Evaluator image builds with its contracts (coh-rt-08) | `6f2ad1379087` | [143711633783](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711633783) | ci-host-a-devgate-podman / 28 | 2026-12-02T19:21:48Z | [App 143730748822](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143730748822) | PASS |
| Secret scan (pinned gitleaks over the pushed range) | `6f2ad1379087` | [143711633829](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711633829) | ci-host-a-devgate / 23 | 2026-12-02T19:34:01Z | [App 143730911281](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143730911281) | PASS |
| Specs (openspec strict + traceability) | `6f2ad1379087` | [143711633891](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711633891) | ci-host-a-devgate / 23 | 2026-12-02T19:34:42Z | [App 143731010266](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143731010266) | PASS |
| DevGate gates on DevGate | `6f2ad1379087` | [143711634079](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711634079) | ci-host-a-devgate / 23 | 2026-12-02T19:35:33Z | [App 143731111424](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143731111424) | PASS |
| Test suite (Python + Node) | `6f2ad1379087` | [143711634091](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711634091) | ci-host-a-devgate-spare2 / 26 | 2026-12-02T19:36:48Z | [App 143731182372](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143731182372) | PASS |
| Open-item gates (detects; does not block a push) | `6f2ad1379087` | [143711560168](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950915789/job/143711560168) | ci-host-a-devgate / 23 | 2026-12-02T19:21:42Z | [App 143730573010](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/runs/143730573010) | PASS |

The advisory Allowlist health step was skipped in [job 143711633376](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711633376). The workflow-dispatch image-publish job [143711691679](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711691679) was skipped because `publish=false`; it had no runner and is not one of the seven executed checks. The scan result above is scoped to AIGGP and does not establish owner-wide fleet status. No image promotion or Gateway pin change is established by this source report.

GitHub reported `main` not protected and no repository rulesets at the 2026-12-02 API readback. The repository owner must close or explicitly disposition that enforcement gap.

The v1.4.3 tag, GitHub Release, release asset, image identity and any promotion approval require separate release evidence. This source report does not establish those outcomes or downstream Gateway adoption. See the [v1.4.3 qualification and handoff](../../openspec/changes/qualify-v1.4.3-go-marker-release/proposal.md).

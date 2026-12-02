# Sprint plan: Go marker release qualification

**Change:** [`qualify-v1.4.3-go-marker-release`](../qualify-v1.4.3-go-marker-release/proposal.md) coordinates publication and consumer handoff.
**Capability:** [`requirement-id-inventory`](../../specs/requirement-id-inventory/spec.md), existing `spec-fmt-07`.
**Candidate:** `6f2ad137908754b0e16d0a4b2349105250ebd8f9`.

| Role | Responsibility | Acceptance evidence |
|---|---|---|
| Source writer | Keep the three Go marker consumers aligned; tests and docs only change with a reviewed scope. | Exact-source diff, 64 focused tests, no broadened grammar or excluded paths. |
| Independent auditor | Record Gateway's original failure report and review the actual source/tests separately from writer reasoning. | Gateway reported 26 failures. Cached original evidence yielded 20 ordinary nodes: 19 corruption-review cases plus one carrier; Gateway reported 6 failed subtests, but original stdout is unavailable. Controlled replay resolved the 19+6; the carrier passed separately. Broad isolated runs passed; native CI remains separate. No marker-only closure. |
| CI/App evidence owner | Obtain native CI-HOST-A candidate and release jobs and companion App receipts on exact SHA. | Every required native job has a matching App receipt, exact run/job/ref, host runner identity and terminal result; skipped steps remain explicit. |
| Release owner | Prepare approved v1.4.3 metadata, annotated tag and public verification asset. | `VERSION`, dated changelog heading, source/tag/HEAD equality, checksums, Release Coverage and Release Published receipts; exact uploaded asset bytes verified. |
| Image publisher and promotion approver | Distinguish image build/publication from approval to pin the digest. | Immutable manifest digest recorded; consumer pin changes only after separate approval and exact digest readback. |
| Repository owner | Decide and verify branch enforcement on `main`. | Readback shows required checks enforced, or a recorded owner decision states the residual and accepted control. |
| Gateway consumer owner | Pin the approved AIGGP source and image; track every existing baseline gap privately. | Gateway's exact source/image pins and own gates; private row ledger links each of 62 baseline items to reproduction and owner evidence. Coverage markers alone do not close rows. |

## Gates and current state

- **Source behavior:** focused tests, strict OpenSpec and checksum gates pass at the candidate. The traceability scan reports 273/321 covered and 48 uncovered; it is advisory evidence, not full coverage.
- **Failure replay:** Gateway reported 26 failures; the initial local lane also lacked pinned `tsx`. Cached original evidence yielded 20 ordinary nodes: 19 corruption-review cases plus one carrier; Gateway reported six failed subtests, but original stdout is unavailable. Controlled replay resolved all 19+6; the carrier passed separately. The representative fixture failure was traced to host `/tmp` quota at `git init --bare`; it passed on v1.4.2 and candidate using fresh isolated `/tmp`. Independent broad reruns passed: core pytest 2,221 passed/10 skipped/221 subtests, per-file runner 2,696 passed/0 failed across 185 files, fleet-manager 438 passed plus 392 subtests, five-case Forge parity, extraction, root anchors and Stitcher build. The 10 core skips were 4 unavailable container probes, 3 unbuilt launcher-image cases and 3 `node:sqlite` cases unavailable on Node 20; official container build is separate.
- **Candidate CI:** [run 46950929996](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996) targets the candidate. At last read it was queued/in progress; do not infer success until native jobs and matching CI-HOST-A App receipts reach terminal states.
- **Branch enforcement:** on 2026-12-02, GitHub returned “Branch not protected” for `main` and no repository rulesets. This is an open enforcement gap, not a CI pass.
- **Release and image:** owner-approved target is v1.4.3. Version/changelog/tag/asset evidence and image digest publication remain to be gathered. Digest publication does not authorize consumer promotion.
- **Fleet and adoption:** an original-path AIGGP full-history scan is bounded to one repository. It cannot establish owner-wide fleet status or Gateway adoption.
- **Gateway:** scanner coverage changed from 23/85 to 31/85, making eight Go-marked requirement locations newly discoverable. The 62-item baseline and individual reproductions/private links remain in the Gateway owner's ledger, reachable via the pinned [Gateway sprint index](https://github.com/TheArchitectit/rad-gateway/blob/6e53e5baca8cf0335de7dfb94e23de9dae41117d/docs/sprints/openspec/changes.md); no public row list is included. Consumer adoption and substantive requirement closure are separate gates.

## Closure rule

Close only after the exact source and release chain is independently verified, each terminal/skipped gate is stated honestly, the approved image digest and consumer pin are reconciled, and Gateway's individual baseline mapping is reviewed by its owner. A `// spec:` marker proves only that a scanner found a location; it does not prove behavior, tests, requirement completion, or downstream adoption.

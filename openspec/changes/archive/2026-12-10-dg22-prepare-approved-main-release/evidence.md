# DG-22 evidence

On 2026-11-25, the [main Release Coverage run](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/45720189201)
rejected `2bf84ddab55695340e91ceb026b319fcae7de3e4` because the annotated
`v1.3.52` tag resolves to an earlier commit. The version and changelog
remain at their current release state. The next release needs reviewed
version and notes before metadata changes can proceed.

OpenSpec 1.14.3 strict validation of `dg22-prepare-approved-main-release`
passed using Docker Desktop on the Windows workspace. The isolated
coverage rehearsal results follow.

## Isolated gate rehearsal

On November 25, the exact Bash block from the `Verify release coverage` step
ran under GNU Bash 5.3.15 against five disposable Git repositories. The
fixture harness used `git init`, `git commit`, and `git tag -a` to set up the
source state, then ran the unmodified extracted step with
`sh.exe <extracted-step.sh>` from each fixture root.

| Fixture | Result |
| --- | --- |
| Annotated synthetic tag at HEAD with matching release notes | Exit 0, annotated release accepted |
| Annotated tag on an earlier commit | Exit 1, HEAD and tag mismatch |
| Annotated tag at HEAD with a missing release heading | Exit 1, changelog heading missing |
| Generated fleet sweep report only | Exit 0, generated-only exemption reported |
| Generated spec sweep report plus a product file | Exit 1, normal HEAD and tag check rejected the earlier tag |

The fixture HEAD and ref inventories matched before and after each execution.
Release approval, candidate selection, metadata, publication, and release
verification remain open.

## Linux fixture replay

The [pinned template test](https://github.com/TheArchitectit/agent-guardrails-template/blob/d0b00a444090c7b8deebc86c352208f3f258320e/tests/test_release_coverage_workflow.py) replayed this repository's coverage step using its structural reader at 1070d3e. All seven cases passed, including missing and lightweight tags in addition to the five recorded controls. The fixture sources and worktrees were disposable. A sentinel repository retained the same refs with inherited Git directory overrides set. Approval and release preparation remain open.

## Published v1.4.0

On December 1, remote Git reported annotated tag object
`c28470ff9eec20347a7f43cdfa2b230f20642f1b` for `v1.4.0`. It peels to
`c1311159e5c13f44c1bc514713c6578d57cb5065`, whose `VERSION` is `1.4.0`.
All 164 hashes in the tag's checksum manifest matched its Git blobs.
GitHub release ID `461133990` was published by `mission-control-ci-cd[bot]`
on November 27 at 22:51:43 UTC. Its API record identifies a published,
non-prerelease version. [GitHub Release](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases/tag/v1.4.0).

The tagged commit passed CI and Release Coverage. A subsequent script edit at
`19f2fba` failed checksum verification and the release-tag comparison.
The release-publishing workflow also completed on the tagged revision.
These receipts refer to different revisions. The tag and publication prove
task 3.1. Task 2.1 still calls for the owner's approval of the candidate and
notes. [Publishing workflow](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46079140023),
[tagged CI](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46079140271),
[tagged Release Coverage](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46079140187),
[post-release CI](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46208318762)
and [post-release Release Coverage](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46208318737).

## v1.4.3 source candidate receipts

Candidate `6f2ad137908754b0e16d0a4b2349105250ebd8f9` completed [GitHub Actions run 46950929996](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996) successfully. Seven executed CI-HOST-A native jobs have seven matching LAB-HOST-2-published Mission Control App receipts; GitHub Actions is the native check issuer. The advisory Allowlist health step was skipped, and image-publish job [143711691679](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711691679) was skipped with `publish=false` and no runner. The native per-file suite passed 2,688 tests across 185 files; native core pytest passed 2,221 with 10 skips and 221 subtests. AIGGP-only full-history scan [143711633829](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46950929996/job/143711633829) reports 86/86 covered, 42/42 dispositions matched and zero uncovered. The [source evidence](../../../docs/release-evidence/AIGGP-v1.4.3-source-candidate.md) records all seven job/App URLs, runner IDs, and UTC starts.

These are source-candidate receipts. They do not establish release-tag CI, branch enforcement, a published image digest, production-profile promotion, or Gateway adoption.

## Public v1.4.1 and v1.4.2 verification reports

The two published verification assets are restored in
[`docs/release-evidence/`](../../../docs/release-evidence/). The v1.4.1
[GitHub Release asset](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases/download/v1.4.1/AIGGP-release-v1.4.1-18-paired-receipts.md)
matches `AIGGP-release-v1.4.1-18-paired-receipts.md` byte-for-byte with SHA-256
`9feccf4cc33170b9db4f5d5dc536b11d99f00a36775d8750cc62eb86053d7e66`.
The v1.4.2
[GitHub Release asset](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases/download/v1.4.2/AIGGP-v1.4.2-verification.md)
has upstream SHA-256
`46e22f3b379daf03bf086f8f92f452070252b7017aa77bbff0bb9d3eaa648a2e`.
The v1.4.2 public asset had one trailing space on line 19. The repository copy
removes only that space so `git diff --check` stays clean; its SHA-256 is
`516ae9a93baeada1ac3e8447816d0e48a1516ba621c960a46f7fa91bbd057998`.
The change is limited to that whitespace; the v1.4.1 report remains
byte-for-byte identical to its public asset.

These reports document their own release identities and checks; they do not
substitute for v1.4.3 evidence. The active
[v1.4.3 qualification and consumer handoff](../qualify-v1.4.3-go-marker-release/proposal.md)
links the [v1.4.3 source-candidate evidence](../../../docs/release-evidence/AIGGP-v1.4.3-source-candidate.md)
and records candidate source checks, the 26-failure replay and its evidence limits,
seven successful CI-HOST-A native/App pairs, the observed main-branch enforcement
gap, release/image approval boundaries, the one-repository scan result, and
Gateway pinning and private gap mapping as distinct items. Gateway's public navigation is limited
to the [Gateway OpenSpec index](https://github.com/TheArchitectit/rad-gateway/blob/6e53e5baca8cf0335de7dfb94e23de9dae41117d/docs/sprints/openspec/changes.md);
no row-level private data is copied into this public repository.

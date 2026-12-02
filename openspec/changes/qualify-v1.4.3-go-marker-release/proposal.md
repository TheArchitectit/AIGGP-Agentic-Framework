# Qualify v1.4.3 Go marker discovery and handoff

## Why

Candidate `6f2ad137908754b0e16d0a4b2349105250ebd8f9` adds `.go` to the shared traceability/capability-gap inventory and the coherence evaluator inventory. The change affects evidence discovery and evaluator results, so release qualification must connect the source behavior to native CI, App receipts, publication, image identity, and downstream pinning without treating a scanner hit as requirement closure.

The Gateway baseline comparison moved from 23/85 to 31/85 covered; eight previously uncovered Go-marked items became discoverable. The original 62-gap owner mapping, per-item reproductions, and individual links remain in the Gateway owner's private ledger, reachable through the authorized [Gateway sprint index at the verified commit](https://github.com/TheArchitectit/rad-gateway/blob/6e53e5baca8cf0335de7dfb94e23de9dae41117d/docs/sprints/openspec/changes.md). No private requirement IDs, row paths, or raw logs are copied into this change.

## Scope

- Qualify the source candidate and v1.4.3 release chain.
- Preserve the original 26 local test failures and require a bounded isolated replay plus a broad rerun; do not call the suite green from a representative fixture.
- Verify native CI-HOST-A GitHub Actions results separately from exact-SHA companion App receipts.
- Record the currently observed main-branch enforcement gap and assign it to the repository owner.
- Keep image publication distinct from explicit approval to promote an immutable digest into a consumer template.
- Distinguish an AIGGP-only original-path full-history scan from owner-wide fleet status and from Gateway adoption.
- Track Gateway's exact source/image pin, 62 baseline items, reproductions and independent review through the owner ledger without publishing private row data.
- Restore the public v1.4.1 and v1.4.2 release verification reports, recording the single trailing-space normalization in the v1.4.2 repository copy.

## Applicable existing capabilities

- [`requirement-id-inventory`](../../specs/requirement-id-inventory/spec.md) and this change's existing `spec-fmt-07` delta cover Go source/test marker discovery.
- [`coherence-evaluation`](../../specs/coherence-evaluation/spec.md), `coh-eval-04`, covers evaluator requirement traceability.
- [`framework-ci`](../../specs/framework-ci/spec.md) covers exact-head CI evidence.
- [DG-22 release coverage](../dg22-prepare-approved-main-release/proposal.md) and its [`release-main-coverage-01` delta](../dg22-prepare-approved-main-release/specs/aiggp-main-release-coverage/spec.md) cover version/tag/changelog/release publication.
- [`consumer-evidence-boundary`](../define-consumer-evidence-boundary/proposal.md) covers consumer-side interpretation and promotion boundaries.
- [`spec-state-ledger`](../dg-02-evidence-ledger-reconciliation/proposal.md) covers durable, independently reviewed requirement evidence.

This is a qualification and handoff plan. It adds no new normative requirement; the behavior changes are covered by the existing requirement IDs above.

## Evidence and state

The candidate's detailed test results, explicit skips, failure reconciliation, and current evidence limits are recorded in the public [source-candidate evidence](../../../docs/release-evidence/AIGGP-v1.4.3-source-candidate.md). Traceability reported 273/321 covered with 48 advisory uncovered; schema health was skipped because no database is configured. Seven candidate native checks and seven exact-source App receipts passed; see the linked source report. These results do not substitute for release-tag or production-promotion evidence.

On 2026-12-02, the GitHub API returned `Branch not protected` for `main`; the repository rulesets API returned an empty list. The repository owner owns disposition and live readback of this enforcement gap.

## Privacy and closure

The public package contains only aggregate Gateway counts and the approved index link. The 62 row-level reproductions and private source links remain in the Gateway owner's ledger. A marker establishes scanner discovery only; closure requires exact implementation/test evidence and independent owner review. A published image digest is not a promotion decision, and an AIGGP-only scan is not a fleet-wide finding.

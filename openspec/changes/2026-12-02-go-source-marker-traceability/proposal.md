# Discover Go source and test markers across scanner surfaces

## Why

The shared source inventory and the coherence traceability evaluator had separate extension allowlists, and both omitted `.go`. AIGGP traceability, capability-gap scanning, and coherence evaluation therefore missed existing Go `// spec:` markers. This understates coverage in consumers with Go code and tests.

## What Changes

- Add `.go` to the shared inventory used by `spec_traceability.py` and `spec_gap_scan.py`, preserving marker grammar and path exclusions.
- Add `.go` to the independent coherence evaluator inventory so it evaluates the same Go source/test markers.
- Test positive and excluded-path behavior across all three consumers.
- Update the existing `spec-fmt-07` delta to name all three consumers. This adds no new requirement ID.

## Capabilities

- Modified: [`requirement-id-inventory`](../../specs/requirement-id-inventory/spec.md), existing requirement `spec-fmt-07`.
- Related evaluator contract: [`coherence-evaluation`](../../specs/coherence-evaluation/spec.md), requirement `coh-eval-04`.

## Impact and Evidence

At candidate `6f2ad137908754b0e16d0a4b2349105250ebd8f9`, 64 focused tests passed; the full OpenSpec check reported 95 passed, and 164 checksums verified. The traceability gate reported 273/321 AIGGP requirements covered and 48 uncovered; this advisory result is recorded as observed, not treated as a full-coverage pass. The downstream Gateway aggregate moved from 23/85 to 31/85 covered, with eight newly discoverable Go-marked requirements. The candidate passed seven executed native checks with seven matching App receipts; the source report records each link and the AIGGP-only full-history result. Marker discovery alone does not prove implementation correctness or close any Gateway requirement. Tag/release, image promotion and Gateway adoption remain separate evidence.

Release qualification, publication, pin promotion, and downstream adoption are tracked separately in [`qualify-v1.4.3-go-marker-release`](../qualify-v1.4.3-go-marker-release/proposal.md). No private Gateway row IDs, paths, or raw logs are reproduced here.

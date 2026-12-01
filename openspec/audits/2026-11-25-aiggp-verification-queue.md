# AIGGP OpenSpec verification queue

Work sequence, resumed November 27, 2026. The [gap register](2026-11-25-aiggp-gap-register.md)
identifies the owning change and its acceptance tasks.

## Current batch

- [x] DG-21. Finish the one-invocation CI check. Run the launch-failure,
  healthy-sibling, solo recovery, and missing or zero report controls. Verify
  the pinned local and GitHub checks.
- [x] DG-22. Rehearse Release Coverage in disposable Git repositories.
  Exercise tagged and untagged product changes and the generated-report
  exception. Release metadata preparation remains pending.
- [ ] DG-02. Continue reviewing the indexed requirements against
  enforcement, named behavioral tests, ordered commits, and sealed evidence.
  Preserve the original roster and apply lifecycle transitions only for
  requirements with accepted evidence. Batch 013 brings detailed coverage to 156 of 182.
  All 182 remain UNPROVEN. Resume at DG02-U-157. The extraction/lifecycle/planning
  controls include the missing-Node skip path and a caller-supplied capacity summary accepted under the same plan ID. At the batch-014 checkpoint the review covered DG02-U-157..160 and was due to resume at DG02-U-161. The later seventeen-batch review kept all 182 UNPROVEN. The reconciliation proof qualification tracks the halt identity wording, mutable constructor boundary and silent-drain safety decision.
  [Review index](../changes/archive/2026-12-01-dg-02-evidence-ledger-reconciliation/README.md) ·
  [qualification plan](../changes/qualify-dg02-extraction-lifecycle-plan-gaps/sprint-plan.md) ·
  [reconciliation proof qualification](../changes/qualify-dg02-reconciliation-proof-gaps/sprint-plan.md).

## Architecture acceptance

- [ ] Qualify monitor recovery. Exercise the supported single-writer restore and convergence path.
- [ ] Qualify consumer delivery evidence. Verify existing attestation, approval, and runtime readback for the selected target.

## Following batch

- [ ] DG-04. Review the historical archive exceptions in batches and retain the
  original task records. Route confirmed live work to its own change.
- [ ] DG-06. Verify the local art-extension and registry process. Record which
  external acceptance evidence is available from the responsible consumer.
- [ ] DG-10. Verify the offline provenance checks against isolated fixtures.
  The [offline baseline](../changes/dg10-gitlab-runner-image-provenance/offline-verification-evidence.md) records existing controls. The runner-specific preflight and authoritative builder and trust evidence remain open.
- [ ] DG-05 and DG-19. Verify any locally testable enrollment evidence and record
  remaining issuer and configured fleet evidence.

Run the task-specific local checks, pinned strict OpenSpec, and Spec State
and traceability checks where applicable. Record the exact commit and test
evidence with the owning change. Use available GitHub checks and merge each
verified PR against its checked base. Live GitLab operational checks apply
upon adoption.

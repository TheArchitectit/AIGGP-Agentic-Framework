# Proposal: qualify duplicate-candidate partition integrity (DG-02 task 1.5 follow-up)

## Why

During the reconcile-proof qualification (task 1.5), an independent control
found that duplicate candidates `(A, A)` paired with deferred `(A, B)` can
pass the existing aggregate checks while `B` is absent and nothing is
submitted. The specific repro is now refused
(`test_duplicate_candidate_cannot_hide_unlisted_deferred_change`), and the
claims were deliberately scoped to "candidate membership/counting" — but
**arbitrary duplicate/partition corruption remains unqualified**. The
reconcile-proof acceptance (2026-12-04) required this follow-up to move into a
durable tracker before that change archives; this package is that tracker.

## What changes

Qualify the candidate-partition integrity boundary of
`fleet-manager-reconciliation`: characterize and close the classes of
duplicate/mis-partition candidate corruption that the membership/counting
controls do not cover, with named behavioral tests for each closed class and
an explicit residual list for anything left open.

## Scope

- In scope: partition/ownership invariants over candidates/deferred/changes;
  negative controls for duplicate and cross-list corruption shapes; a
  normative delta if the requirement wording needs the invariants named.
- Out of scope: re-opening the reconcile-proof qualification (accepted
  2026-12-04); any claim beyond what named tests demonstrate.

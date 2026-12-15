## Why

A runner name, the latest check with a matching label and a per-client rate limit cannot establish which customer earned a pass or which customer paid for a poll. The [provider tenancy draft](../design-provider-tenancy/specs/provider-ci-evidence/spec.md) sets the boundaries but does not specify the state transitions needed to test them offline.

## What Changes

- Add four requirements to `provider-ci-evidence` for authenticated local replay control, immutable attempt attribution, shared customer budgets and non-passing projections.
- Define a paired synthetic fleet-to-hub exercise and failure observations without using real registrations, stores or upstream services.

## Impact

This is a separate, unreviewed **BEHAVIOR-PENDING** draft. It supplements hub-msp-01 through hub-msp-03 without editing them. Reconcile with that draft before publication; publish the parent capability first. No runtime, authority, workflow, pin, deployment, dispatch or acceptance changes. Only the [delta](specs/provider-ci-evidence/spec.md) and its planning documents are in scope.

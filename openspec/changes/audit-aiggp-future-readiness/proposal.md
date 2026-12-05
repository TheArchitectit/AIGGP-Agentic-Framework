# Audit AIGGP business readiness

## Why

The earlier readiness note is pinned to November 25 and its catalog, DG-02
frontier, and linked workstream receipts have since moved. Business use also
requires more than a green upstream CI run: the adopter owns identity, data,
deployment, recovery, legal/service, and effect authorization decisions.
Refresh the assessment from first-party repository evidence and route every
remaining gap to its existing OpenSpec owner.

## What Changes

- Update `docs/AIGGP-FUTURE-READINESS.md` with a current source pin, generated
  spec and DG-02 state, a bounded readiness decision, and a business gap
  register.
- Define an ordered adopter qualification sequence with dependencies, exit
  evidence, owners, and explicit writer/auditor/lead handoffs.
- Add a change-local normative contract requiring revision-bound evidence,
  distinct evidence classes, explicit routing for unknown owner decisions,
  and a blocked decision whenever a required claim is missing or stale.
- Keep unknown, unproven, skipped, and external-owner evidence visible. Link
  existing work rather than duplicate or close its tasks.

## Impact

Documentation and planning only. This change does not implement product
features, certify the framework, provide customer acceptance, authorize
production actions, change capability lifecycle states, or claim evidence
that is not present at the pinned revision. Capability behavior and the
adopter's authority remain governed by the owning OpenSpec packages and the
adopting organization.

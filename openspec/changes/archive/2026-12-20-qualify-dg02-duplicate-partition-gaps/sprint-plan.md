# Sprint plan — duplicate-candidate partition integrity

**Trigger:** durable-tracker requirement from the reconcile-proof acceptance
(2026-12-04): the task-1.5 follow-up must live outside that change before it
archives.

**Order of work**

1. **Inventory (task 1).** Read `fleet-manager/fleet_manager/reconcile.py` and
   `reconcile_values.py`; enumerate the partition invariants the existing
   membership/counting controls do NOT assert: duplicates within a list,
   cross-list leakage (same identity in candidates and deferred/changes),
   ordering/counting mismatches. Record each class with a concrete input
   shape — the `(A,A)+(A,B)` repro is the worked example, not the whole class.
2. **Controls (task 2).** One behavioral negative control per named class,
   red-first wherever the test forces a fix. The existing ownership suite
   (`tests/test_reconcile_ownership_v1.py`) is the style reference: real
   constructor calls, no mocks.
3. **Normative wording (task 3).** Decide whether
   `fleet-manager-reconciliation`'s requirement text must name the partition
   invariants; if so, draft a `## MODIFIED Requirements` delta (with
   `#### Scenario:` blocks) and flip `skip_specs` off. If not, record the
   decision and why the current text suffices.
4. **Closure (task 4).** Only named tests close classes; everything else is
   an explicit residual. No aggregate score is closure.

**Acceptance:** every claimed class has a passing named control at a recorded
SHA, and the residual list is non-empty only where evidence genuinely stops.

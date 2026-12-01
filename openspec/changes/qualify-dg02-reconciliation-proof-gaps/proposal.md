# Qualify reconciliation proof gaps

## Why

DG02-U-157 through DG02-U-160 map to the four published fleet reconciliation
requirements. The recovered historical implementation and tests run, but the
original baseline citations are empty and no requirement-specific accepted
bundle or expected digest is available. Review also found a halt-input wording
gap, a mutable public result-constructor boundary, and a silent-drain path that
acts without an observation.

## What Changes

- Reconcile whether `halted` is part of the published reconciliation identity
  contract and preserve a distinguishing control for changing only that input.
- Qualify ownership of public result-constructor collections with mutation and
  provenance/accounting negative controls.
- Decide the safety rule for a draining host with no observation and require a
  no-mutation control before treating that path as proven.
- Produce row-specific sealed evidence, expected digests and independent replay
  receipts before proposing any ledger transition.

## Impact and boundaries

This change qualifies existing `fleet-manager-reconciliation` requirements
`fleet-003-01..04`; it does not introduce a runtime service, live adapter,
deployment action, approval, or ledger promotion. The DG02 baseline roster and
canonical state ledger remain unchanged. Rows stay `UNPROVEN` until every
conjunct is accepted.

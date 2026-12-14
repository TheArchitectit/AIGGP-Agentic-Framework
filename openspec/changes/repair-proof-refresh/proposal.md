# Change: Refresh source bindings after capacity and scanner fixes

## Why
The ledger at ab44f23 predates capacity and scanner changes. Seventeen requirements have drifted and mon-capacity-01 has no entry.

## What Changes
Reconcile the seven changed source digests and capacity binding against actual history. Repair the content scanner’s relative path handling, then refresh the ledger and the four stale shipped script checksums. Do not change pins, approvals, exclusions or closure claims.

## Impact
Repository verification only. No runtime, credential or deployment changes.

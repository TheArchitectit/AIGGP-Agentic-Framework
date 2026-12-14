# Refresh source bindings after capacity and scanner fixes

The ledger at ab44f23 predates capacity and scanner changes. Seventeen requirements have drifted and mon-capacity-01 has no entry. Reconcile the seven changed source digests and capacity binding against actual history. Repair the content scanner’s relative path handling, then refresh the ledger and the four stale shipped script checksums. Do not change pins, approvals, exclusions or closure claims.

Use the actual owner gates against a nonempty staged diff and a disposable negative control. Git ls-files already returns relative paths. Match skip components directly, as in baseline mode. An excluded ancestor outside the checkout must not suppress findings inside it. Rollback is a revert of this repair; prior failures would return.

# Refresh source bindings after capacity and scanner fixes

Writer: repository maintainer. Auditor: independent quality reviewer. Release: lead.

1. Reproduce: The ledger at ab44f23 predates capacity and scanner changes. Seventeen requirements have drifted and mon-capacity-01 has no entry.
2. Repair: Reconcile the seven changed source digests and capacity binding against actual history. Repair the content scanner’s relative path handling, then refresh the ledger and the four stale shipped script checksums. Do not change pins, approvals, exclusions or closure claims.
3. Accept only if the proof gate binds the current sources and the existing capacity and scanner controls exercise their real paths; a changed digest or absent capacity entry still fails.
4. Verify exact branch SHA, keep infrastructure and production promotion separate.

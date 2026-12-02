# Sprint plan — CI token selection readbacks

The writer owns the narrow workflow-only change. An independent auditor must
replay the resolver matrix and the five always-run guards from a separate
session. The lead owns registry serialization, final gates, commit, and any
owner CI/App run. The accountable owner is the AIGGP release/CI owner; Gateway
is a downstream verifier, not an issuer of this repository's release.

Acceptance requires: all four resolver blocks report the selected mode and
tier; configured-App and empty-token paths fail closed; all five always-run
API routes reject missing selected credentials; T2 fleet-clean output remains
red; and the independent audit records exact candidate SHA and test receipts.

Synthetic tests execute the actual four workflow shell blocks with fake App and
workflow values. No GitHub API, credential mint, workflow dispatch, fleet
reach, or release was performed: all are `NOT_RUN` in this lane.

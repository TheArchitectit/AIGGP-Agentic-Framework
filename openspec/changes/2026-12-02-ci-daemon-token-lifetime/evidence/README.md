# Public evidence boundary

Receipts in this package must identify the exact candidate revision, named
behavioral controls, expected and observed result, and any skipped gate.
Synthetic values are permitted only as fixtures; real credential values,
private aliases/paths, raw private logs, and private consumer row contents are
not public evidence.

The producer source marker is in `templates/runner-monitor/hub-token-refresh.sh`
and the consumer source marker is in `hub/github_client.py`. Synthetic local
controls have been exercised for both sides, including atomic replacement,
same-mint expiry, stale/read-failure behavior, malformed output, static
compatibility, and secret-free diagnostics. The lead's final evidence record
must name the single candidate revision, exact test commands, terminal results,
and any skipped controls; intermediate counts are not normative evidence.

Strict OpenSpec, index, and traceability results are likewise recorded by the
lead at the reviewed head rather than frozen here.

Native deployment, live soak, rollout, release publication, fleet reach, and
external consumer adoption are **NOT_RUN** and remain externally owned.

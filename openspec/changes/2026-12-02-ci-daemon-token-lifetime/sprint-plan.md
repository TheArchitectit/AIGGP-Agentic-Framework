# Sprint plan: monitor credential lifetime

**Change:** `2026-12-02-ci-daemon-token-lifetime`
**Added owner requirements:** `mon-auth-renewal-01`, `mon-auth-expiry-01`

This plan follows the repository's Write → Audit → Review → Commit process.
The producer and reader are one owner-repository candidate and share the
documented token-file interface; the lead records the exact revision and final
receipts at handoff.

## Roles

- Writer: implement the producer wrapper/timer/mount and reader behavior named
  by the approved task slice, preserving static environment compatibility.
- Evidence collector: exercise synthetic mint/read/expiry controls, collect
  exact source and test receipts, and record native or deployment checks as
  `NOT_RUN` when unavailable.
- Independent auditor: replay the candidate from a separate session, inspect
  same-mint expiry and atomic replacement, exercise stale/read-failure
  negatives, and issue an explicit per-requirement verdict.
- Lead: reconcile writer and auditor results, rerun strict OpenSpec,
  traceability, index, and applicable DevGate checks at the reviewed head, and
  decide what remains open.
- Accountable owner: the hub/deployment owner decides whether to install the
  optional timer and mount. Release and downstream consumer owners decide any
  later publication or adoption.

Session-carrier adapter routing is not applicable to this service change; the
normal hub source/test entry points and the deployment owner's host procedure
are the authoritative surfaces.

## S1 — intake and design

- Confirm `mon-auth-renewal-01` and `mon-auth-expiry-01`, their source markers,
  the single candidate revision, and the shared file/environment interface.
- Confirm the static `GITHUB_TOKEN` path remains compatible when the optional
  token file is not configured.
- Bound public evidence to synthetic, secret-free controls; do not infer host
  deployment, timer activation, live soak, rollout, release, or adoption.

## S2 — implementation and collection

- Exercise same-mint expiry validation, complete-file atomic replacement,
  metadata preservation, failure retention, and the 30-minute cadence.
- Exercise fresh reads, per-attempt expiry refusal, bounded pre-expiry cached
  use, post-expiry refusal, malformed metadata, static compatibility, and
  secret-free health/readback.
- Preserve exact commands and receipts for the collector; do not embed
  transient counts or unresolved writer commentary in the durable evidence.

## S3 — independent audit

- Replay the producer and reader controls from a separate session against the
  same candidate revision.
- Inspect negative controls for stale authentication, partial replacement,
  invalid UTF-8, whitespace-only mint commands, and accidental secret output.
- Keep native host, live soak, rollout, release, fleet reach, and external
  consumer results explicitly `NOT_RUN` unless the accountable owners provide
  exact receipts.

## S4 — review and handoff

- Lead reconciles findings, reruns strict OpenSpec, traceability, index, and
  applicable DevGate checks at the reviewed head.
- Final tasks and evidence record the lead's measured result and exact
  candidate identity; they do not freeze intermediate test counts or stale
  mismatch reports.
- Archive only after both added requirements have independent verdicts and the
  deployment/release boundaries have explicit owner dispositions.

No credential change, live service restart, fleet sweep, release, rollout,
soak, or downstream pin update is authorized by this plan.

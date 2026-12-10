# Publish the proof gate's truth bindings (rule-proof-05..06)

## Why

The 2026-12-10 agent-run review answered the residual the vacuous-green
review left open: "a gap entry's truth is a human claim — the gate verifies
its integrity (path + digest), not that the cited document actually
implements the requirement. That's the reviewed-record design." On this
platform there is no human reviewer: it is 100% AI-agent-run and automated,
so "reviewed-record design" is a non-answer. The truth check must itself be
automated: the citation must be content-bound (the artifact names the
requirement) and the manifest's entries must carry an acceptance the writer
cannot self-certify — the audit role's sealed claim, enforced by
hub.coherence.verification's claim ladder (a VERIFIED claim without an
independent verification record is rejected).

## What Changes

- Adds `rule-proof-05` (the artifact names the requirement — the
  document-side marker: a citation whose artifact never mentions the
  requirement id proves nothing) and `rule-proof-06` (the manifest's entries
  carry an independent acceptance — a sealed claim at state VERIFIED with an
  independent verification record, bound to the entries digest; a
  self-certified claim, a stale claim, and a manifest without a claim each
  void every entry's proof).
- The gate enforces both (the `check_acceptance` + content-binding paths in
  `scripts/openspec_proof_gate.py`), and `scripts/seal-gap-acceptance.py` is
  the audit role's instrument: it re-resolves every citation the way the
  gate does and seals the acceptance claim (refusing to seal anything the
  gate would refuse).
- `tests/test_openspec_proof_gate.py` pins the contract: the content-binding
  control, the missing/self-certified/stale acceptance controls, and the
  positive control (a named, independently-accepted entry proves).

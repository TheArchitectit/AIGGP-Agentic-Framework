# Read historical `open` registry rows as active through a consumer seal

## Purpose

A consumer overlay can carry failure-registry rows whose older writer emitted
`status: "open"` with `fix_commit: "pending"`. The hub's hygiene vocabulary is
`{active, resolved, deprecated}`, so the row was an invalid status, and the
regression scanner's status filter (`active` + `resolved`) silently dropped the
row's `regression_pattern` and never enforced its `affected_files`. Both halves
are defects: the row is neither valid nor dead — its fix is recorded but not
landed, which is exactly `active`.

The registry is append-only (`game-reg-04`), so the rows cannot be repaired.
This change makes the compatibility a READ, keyed by a consumer-owned,
shrink-only manifest that binds the reviewed source bytes and a strict prior
git commit. The hub's writer vocabulary does not change.

## Design decision — provenance, recorded

An earlier reading of the seal required only that the current registry bytes
match a recorded digest. That binds the bytes but not their HISTORY: a
hand-written `open` row with a matching seal is indistinguishable from a
historical one. The manifest therefore names the reviewed source as a git
object: a full 40-hex `base_commit` that is a STRICT PRIOR ancestor of HEAD
(the row and the seal cannot land in the commit they are meant to review), the
registry `blob_sha256` at that commit, and the row's raw line recomputed from
that blob. Every field is re-derived from the object on every run, so a
rewritten current row cannot manufacture provenance, and a checkout that cannot
read the commit reports a named blocker instead of "verified".

## Scope

Framework side only:

- `scripts/legacy_status.py` — the seal verdict (what a sealed row is, what it
  is READ AS, and what the seal may never cover);
- `scripts/legacy_seal_io.py` — the manifest and raw-line I/O;
- `scripts/legacy_provenance.py` — the reviewed source re-read from git;
- `scripts/failure_registry_check.py` — the vocabulary finding becomes exempt
  only for a sealed, legacy-shaped, project-overlay row;
- `scripts/gate_overlay.py` — one merged read, filtered on the EFFECTIVE
  status (a sealed row is `active`);
- `scripts/regression_diff.py` / `scripts/regression_check.py` /
  `scripts/regression_legacy.py` — the pattern scan and the affected-files
  advisory include sealed rows, and the gate report names the seal coverage;
- `scripts/game_session_start.py` — the session advice uses the effective
  status.

The manifest is `<project_root>/.guardrails/legacy-status-seal.json`
(`devgate.legacy-status-seal/v1`). Its `rows` carry the failure_id, the raw
line digest, a review reason, a full 40-hex `base_commit` that is a STRICT
prior ancestor of HEAD, and the registry `blob_sha256` at that commit.

## Non-goals

No writer vocabulary change (`log_failure.py` still emits only
active/resolved/deprecated). No registry rewrite, no history rewrite, no
waiver: an `open` row that is not sealed is an error, and one that is sealed is
enforced like an active one. No consumer pin bump (the lead's push owns it), no
repo-specific IDs in the framework, and no network.

# Sprint plan — detector input honesty

One bounded slice of the 2026-12-13 hub queue: the five detector defects the
overnight fleet run reported (openmcp, RADCA, mc, AGT). Every one of them is a
detector reading the wrong input or reading a "cannot verify" as a verdict.

## Roles

- Writer: `scripts/gate_report.py`, `scripts/gate_common.py`,
  `scripts/lib/scope_walk.py`, `scripts/evidence_claim_check.py`,
  `scripts/rules_check.py`, `scripts/semantic-scan.mjs`,
  `scripts/lib/semantic-checkers.mjs`, `scripts/gen-checksums.py`,
  `scripts/failure_registry_check.py`, `scripts/implementation_audit.py`,
  `scripts/seal-gap-acceptance.py`, `scripts/regenerate_openspec.py`,
  `.github/workflows/ci.yml`, the two control files, and the registry re-base.
  Nothing in a sibling repo is edited.
- Independent auditor: a different session re-runs the two control files, the
  consumer probes (`--subject-tree`, `--list-checkers`, `evidence-claim`) on a
  big tree, the registry drills (owner FAIL / consumer NOT_RUN), and
  `python3 scripts/seal-gap-acceptance.py --root . --check`; it reads the
  bundles rather than the writer's report. It is also the role that can honestly
  re-seal the acceptance.
- Lead: reconciles findings, re-runs the four gates at the pushed head, commits
  and pushes.

## S1 — the scope contract reaches the three gates

- `scope_walk.py` is the contract's home (split at the 500-line hard limit);
  `gate_common` re-exports it.
- The uniform subject, the evidence-claim scan and the checker query all read
  the scoped tree; the query is O(1) by construction.

## S2 — "cannot verify" stops being a verdict

- A deleted manifest entry, an orphaned fix_commit, a missing test runner and an
  unreadable scope contract each get a named NOT_RUN (or a named FAIL where the
  owner can repair it), never a false red and never a green.

## S3 — proof

- Seven requirement cells EXERCISED with a control each; ledger rows with a
  resolved window; sealed bundles citing the run.
- Archive the change, regenerate, `openspec validate --all --strict`,
  `spec_state_gate.py --repo .`, then push.

## Deferred (owner, not agents)

- The fleet repos' own findings (their trees, their allowlists).
- The two `scripts/` files already over the 500-line hard limit at the base
  (`spec_state_gate.py`, `spec_gap_scan.py`): split next time either is touched.
- `v1.9.0` release cut.

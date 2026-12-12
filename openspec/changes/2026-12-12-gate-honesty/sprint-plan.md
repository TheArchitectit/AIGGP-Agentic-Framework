# Sprint plan — gate honesty and fleet gate-suite coverage

One bounded slice of the 2026-12-12 overnight queue: Stream A (the gate suite
becomes CI, and the fleet result becomes visible) plus Stream C items 1-5 (the
hub's detectors). Stream B is empty at the hub (0 TEST-MISSING; the 21
EVIDENCE-ONLY claims are classified).

## Roles

- Writer: the hub's `ci.yml`, `scripts/lane/self-gate-verdict.sh`,
  `scripts/lane/gate-coverage-fleet.sh`, `scripts/regenerate_openspec.py`,
  `scripts/implementation_audit.py`, `scripts/seal-gap-acceptance.py`,
  `scripts/gate_coverage_check.py`, the procedure document, and the controls
  named in `tasks.md`. Nothing in a sibling repo is edited.
- Independent auditor: a different session re-runs the controls, the
  regenerated gates and `gate_coverage_check.py --repo .`, reads the sealed
  bundles, and does not accept the writer's report as the audit. It is also
  the role that can honestly re-seal the gap-manifest acceptance; the
  regeneration's automatic seal records `sealed_by=regenerate_openspec.py` so
  the writer's run is not mistaken for that role.
- Lead: reconciles findings, re-runs the four gates at the pushed head, and
  is the only role that commits and pushes.

## S1 — the CI contract

- Every run-bearing `self-gates` step: `if: always()` + `id`; verdict closes
  the job; completion audit fails (named) on a missing report or zero
  requirements.
- `gate_coverage_check.py --repo .` blocking; `--fleet` advisory lane with a
  step summary and a named NOT_RUN when no fleet tree is mounted.

## S2 — the detector repairs

- Regeneration discovery through the shared discovery (both layouts).
- Audit: complete messages, per-file collection cache.
- Acceptance claim: bindings, invoker, scope; procedure's residual paragraph.

## S3 — proof

- Seven requirement cells EXERCISED with a control file each; ledger rows with
  resolvable windows; sealed bundles citing the run.
- Archive the change, re-run `openspec validate --all --strict`,
  `regenerate_openspec.py --root .` and `spec_state_gate.py --repo .`.

## Deferred (owner, not agents)

- The six sibling repos' own gaps: their debt, repaired in their own repos.
- `v1.9.0` release cut; the gateway's 26 unlanded ids; `coder-req-02`.

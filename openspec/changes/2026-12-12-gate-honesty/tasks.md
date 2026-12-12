# Tasks — 2026-12-12-gate-honesty

- [ ] 1. `ci.yml` `self-gates`: every run-bearing step carries `if: always()`
      and an `id`; a closing verdict step fails on any non-`success` outcome,
      and the completion audit fails by name when it produced no report or
      evaluated zero requirements.
- [ ] 2. `ci.yml`: the hub's own gate-suite coverage runs as a blocking step
      (`gate_coverage_check.py --repo .`), and a new advisory job reports the
      `--fleet` gaps through `scripts/lane/gate-coverage-fleet.sh` without
      failing the hub's push.
- [ ] 3. `regenerate_openspec.py` discovers specs through
      `spec_discovery.find_spec_files` (both layouts), names the discovered
      count, and keeps exit 3 for a genuinely empty tree.
- [ ] 4. `implementation_audit.py` names every uncited/collectionless path in
      its findings and caches test collection per file.
- [ ] 5. `seal-gap-acceptance.py` states the bindings it verified and records
      its invoker + independence scope; the procedure records the residual.
- [ ] 6. Behavioral controls: `tests/test_self_gate_ordering.py` (workflow
      contract + verdict script + doctored-copy drift cases),
      `tests/test_regenerate_discovery.py`, the two audit controls in
      `tests/test_audit_binding_honesty.py`, the fleet-lane controls in
      `tests/test_gate_coverage_controls.py`, and
      `tests/test_acceptance_seal_claim.py`.
- [ ] 7. F5: move the dg-02 reconciliation controls into the boundary's own
      suite, re-point the active change's cells, declare the contract-tests
      lane as the one invocation site, and add the pytest cache to the shared
      skip scope; boundary green with no allowance for the test file.
- [ ] 8. F6: route `allowlist_health.py` and `evidence_claim_check.py`
      through `gate_report` on their pass and fail paths, with a control for
      each (and for `--json` stdout purity).
- [ ] 9. F7: fix the generated runner (root substitution, no bare `break`) and
      control it from a different cwd, including the continue-past-failure
      behavior.
- [ ] 10. F8: the census docstring says 29, the suite's size.
- [ ] 11. Close the seven requirements (fw-ci-08, fw-gate-suite-01,
      fw-gate-suite-02, spec-state-14, audit-impl-04, audit-impl-05,
      rule-proof-07) with closure cells, append-only ledger rows and sealed
      evidence bundles, in the same diff as the cells.

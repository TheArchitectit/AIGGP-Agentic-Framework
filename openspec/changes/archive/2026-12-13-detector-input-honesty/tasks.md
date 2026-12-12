# Tasks — 2026-12-13-detector-input-honesty

- [x] 1. Scope contract split: `scripts/lib/scope_walk.py` holds the skip list,
      `load_skip_dirs_at` (explicit root), `scoped_files` (pruning walk), the
      size-gate walk roots and path containment; `gate_common` re-exports every
      name so no gate's import surface changes (gate_common 493 -> 319 lines).
- [x] 2. `gate_report.py`: the tree subject is the scoped tree
      (`scoped_tree_commitment`); a missing contract is committed whole and
      named on stderr, an unparseable one is NOT_RUN; a FAIL is never rewritten
      as NOT_RUN.
- [x] 3. `evidence_claim_check.py`: the marker scan walks the scoped tree.
- [x] 4. `semantic-scan.mjs` + `scripts/lib/semantic-checkers.mjs`:
      `--list-checkers` answers from the static registry (JSON on stdout, report
      on stderr, checker count as the evaluated inputs); the checkers moved to
      their own module (scanner 566 -> 255 lines).
- [x] 5. `rules_check.py`: 120 s budget, and the finding names the real cause
      (node absent / timeout / unusable payload); the payload's report line is
      stripped BEFORE parsing (the FAIL-dd7d83f5 pattern stays absent).
- [x] 6. `gen-checksums.py`: a tracked-but-absent file is a named FAIL in
      `verify` and `generate`; no traceback, no manifest with a hole.
- [x] 7. `failure_registry_check.py`: reachability (`rev-list <sha> --not
      --all`), shallow/absent/no-git distinguished, owner FAIL vs consumer
      NOT_RUN (exit 3), scope line carries the not-run count.
- [x] 8. `.guardrails/failure-registry.jsonl`: re-base FAIL-85c13236 ->
      `eba70e8`, FAIL-e2521720 -> `0ce23d8`, FAIL-08035fbf -> `3bedc45`, with
      the append-only re-base log naming each pointer and why.
- [x] 9. `implementation_audit.py`: `TEST-NOT-RUN` for a verification the runner
      cannot evaluate, on the runner's own message; exit 3 when that is the
      only outcome; CI fails by name when any such claim exists.
- [x] 10. `seal-gap-acceptance.py`: `bindings` + `audit_commands` in the claim,
      new `--check` (0 clean / 1 drift / 3 no seal), run by
      `regenerate_openspec.py --check` on every push.
- [x] 11. Controls: `tests/test_scope_honoring_gates.py` (12 cases) and
      `tests/test_detector_honesty.py` (10 cases), each red on the drift it
      guards; `tests/test_audit_binding_honesty.py` follows the new
      `tests_in` contract.
- [x] 12. Measured on the reporter tree: subject 13,581 -> 3,354 files and
      2m25s -> 0.17s; `--list-checkers` 150,582 -> 2 inputs and 2m37s -> 0.21s;
      evidence-claim 3,264 -> 3,154 files here (the 110 are `.pytest_cache` and
      `actions/*/dist`), and >25 min (timeout) -> 0.5s / 1,042 files / 0
      `target/` findings on the consumer.
- [x] 13. Close the seven requirements (gate-report-04, audit-impl-06, evc-08,
      rule-truth-02, fw-ci-09, rel-fixcommit-02, rule-proof-08) with closure
      cells, append-only ledger rows and sealed bundles in one diff. The
      specs' dated `Status:` counts stay frozen as documented (the closure
      table is the current truth), so no status row is manufactured here.
- [x] 14. Regenerate (gap manifest, acceptance seal, proof ledger, index,
      checksums), archive the change, `openspec validate --all --strict`,
      `spec_state_gate.py --repo .`.

# Tasks

All behavioral work is complete; see [evidence.md](evidence.md) for exact
commands, node IDs, red-first outputs, digests, gates and per-row conjuncts,
and [evidence-nodes.txt](evidence-nodes.txt) for the cited-node selection run
(101 node IDs, 101 passed at head `fd4d4ed` + this delta). No ledger rows, no
spec `Status:` edits, no commits.

## 1. Mon family row-bound receipts (DG02-U-044/045/046)

- [x] 1.1 `mon-enroll-01` — read the row's named tests
  (`tests/test_hub_registry.py::test_enrollment_token_one_time`,
  `::test_heartbeat_token_issue_and_revoke`,
  `tests/test_hub_enroll_heartbeat.py`'s enrollment/heartbeat/revoke nodes);
  they genuinely exercise one-time tokens, identity intake, heartbeats and
  revocation over the real hub HTTP server. Ran the row's nodes isolated
  (5 passed) and added the one control the named tests read but never assert:
  the recorded runner identity is exactly name, repo, labels, host alias
  (real `/enroll`). Row-bound receipt sealed; the sealed conjunct
  "module-level success is not an isolated row-specific behavioral receipt" is
  answered by the isolated run; the acceptance-bundle conjunct is preserved.
- [x] 1.2 `mon-alert-01` — read `tests/test_hub_alerts.py`'s four named nodes
  (JSONL log, first-issue, recurrence-comment, different-runner dedupe);
  genuine. Ran them isolated with the new independent control of the FULL
  dedupe key `(repo, check-class, runner)`: each key component opens its own
  issue, a recurrence comments (never a second issue), the issue lands on the
  AFFECTED repo, and every alert appends to the append-only JSONL log — all
  through the real `GitHubIssueNotifier` against a local fake issues API
  (outbound-only writes). 5 passed isolated.
- [x] 1.3 `mon-monitor-hub-01` — the batch-004 review was right: the row's
  named tests (`tests/test_hub_main.py`, `tests/test_hub_services.py`) cover
  credential handling and response disclosure but do NOT establish the
  runbook requirement. First behavioral control landed in the new module:
  every monitor-hub machine duty the scenario names is documented in
  `docs/runner-monitor-monitor-hub.md` alone (volume, PAT + enrollment tokens
  into the chmod-600 env drop-in, loopback-or-LAN-only bind, linger, quadlet
  start); no step reads a secret from this repository (secrets are minted on
  the hub machine, every chmod-600 target lives outside the repo tree); and
  the runbook + every `templates/runner-monitor/` surface carries no
  committed credential, token value, credentialed URL, private hostname, or
  host IP beyond documentation space and the runbook's one named
  container-internal constant (which the hygiene control pins). 6 passed
  isolated with the three credential-handling support nodes.

## 2. Session rows (DG02-U-165..170)

- [x] 2.1 Read `tests/test_game_session_start.py` in full (real brain
  subprocesses, real `sessions.jsonl`, real scanner reports); every node maps
  to a session-01..06 scenario. Built per-row node sets and ran each row's
  set isolated at a recorded SHA: session-01 9 passed, session-02 9 passed,
  session-03 9 passed, session-04 4 passed, session-05 8 passed, session-06
  3 passed (41 unique nodes). These are row-bound behavioral receipts for the
  lead's bundle; both sealed conjuncts per row ("No accepted
  requirement-specific evidence bundle and trusted expected digest was
  discovered", "No candidate lifecycle transition is proposed") are preserved
  verbatim — the ceremony and the ledger transition are the lead's.
- [x] 2.2 Note honestly: the batch-016 receipt carries NO per-row test IDs
  for these rows (module-level only); the per-row node mapping above is this
  package's contribution so a requirement-specific bundle can name its tests.

## 3. Toolchain rows (DG02-U-173..178)

- [x] 3.1 Re-ran every `row_test_ids` selector the batch-017 receipt names,
  per row, isolated at a recorded SHA: mon-tc-01 5 passed, mon-tc-02 4
  passed, mon-tc-03 6 passed, mon-tc-04 4 passed, mon-tc-05 5 passed,
  mon-tc-06 5 passed (29 nodes).
- [x] 3.2 `mon-tc-01`'s fourth conjunct — "One named selector skipped because
  symlink creation requires a Windows privilege unavailable in this run" — is
  answered on this platform: `tests/test_runner_toolchain_probe.py::test_
  python_is_python3_and_pip_is_the_module_not_the_binary` runs genuinely on
  Linux (stub `python3`, no privilege needed) and PASSES in the row's
  isolated set. The other three conjuncts per row (accepted bundle + digest,
  lifecycle transition, "The original roster supplies no commit citation.")
  are preserved verbatim (lead's ceremony / historical citation).

## 4. Rule rows (DG02-U-068/069)

- [x] 4.1 `rule-config-01` — judged the doc/code mismatch and fixed it
  red-first. Truth: the scenario's promise is the contract —
  `<project>/.guardrails/schema-contract.json` declaring adapter + expected
  columns SHALL activate validation. Red at the unmodified gate (2 failed:
  the specified filename was inert; two disagreeing declarations silently
  validated against one). Fix (`FAIL-4c371782`, `fix_commit: "pending"`):
  `scripts/schema-health-check.mjs` resolves its project config from the
  spec-specified `schema-contract.json` AND the documented
  `schema-health.json`, fails closed on disagreeing dual declarations, and
  keeps every documented behavior unchanged (`tests/test_schema_health_config.mjs`
  7/7, `tests/test_schema_health_exitcodes.py` 7/7). The canonical-name
  question (which name the docs should standardize on) is routed to the lead.
- [x] 4.2 `rule-fresh-01` — judged honestly and reproduced red. The scenario
  ("fresh consumer with no overlay prints the no-families-enabled skip notice
  and exits 0") is UNSATISFIABLE while the shipped
  `.guardrails/prevention-rules/silent-success-rules.json` ships four families
  `enabled: true`: a fresh consumer gets "4 enabled family(ies); scanning …"
  (captured verbatim in evidence.md), exactly the sealed gap. The forced fix
  (baseline ships `enabled: false`) collides with the PREMISE of the shared
  `tests/test_silent_success_gate.py` (three nodes pin "4 enabled
  family(ies)" and copy the shipped rules into their fixture) — an existing
  shared test file this package may not edit. The reproduction control is
  kept in the module as a named xfail and the adjudication (with both options
  and exact node IDs) is routed to the lead. Row stays UNPROVEN.
- [x] 4.3 Historical assessment for both rows: the acceptance conjuncts
  ("No accepted requirement-specific closure bundle and expected digest
  linked to the cited claim in the reviewed tree") are preserved verbatim.

## 5. Fleet row (DG02-U-001)

- [x] 5.1 `fleet-add-01` class-1 conjunct — ran the row's named test
  (`tests/test_template_supply_chain.py::TestFleetAddRunnerWalkthrough::
  test_add_a_runner_walkthrough_and_discoverability`) isolated (1 passed) and
  sealed it as the row-bound receipt the disposition said was missing.
- [x] 5.2 The real behavioral hole — the contract test verifies almost none
  of the operational walkthrough requirements (three substring probes). The
  new module's independent contract control now verifies EVERY operational
  requirement against the shipped walkthrough and quadlet: shared-entrypoint
  bind-mount and no-fork, dedicated work volume, token drop-in writing
  EXACTLY the env file the shipped unit reads, registration + verification
  commands, durability, both submodule transport options (HTTPS zero
  credential; SSH + per-repo deploy key), token hygiene and role placeholders
  (no token value, no host IP outside documentation space, no credentialed
  URL, no real repo names), base-own-01 (never edit inside `.devgate/`), the
  private-infra pointer, and README discoverability. 4 passed; the existing
  unit test was NOT edited (it is shared and carries a concurrent lane's
  landed work).
- [x] 5.3 "changed-file range does not establish an in-range requirement
  source marker" — judged unprovable history: the cited range
  `d743784c..4f6f3bc6` is immutable, and no marker edit today can establish
  an IN-RANGE marker. Preserved verbatim; UNPROVEN permanently.
- [x] 5.4 The acceptance conjunct ("canonical row-specific evidence bundle
  and accepted expected digest remain absent; this batch seal records the
  review disposition only") is preserved verbatim.

## Verification receipts

See [evidence.md](evidence.md) for commands, node IDs, outputs and digests.
Summary:

```text
cited-node selection run (evidence-nodes.txt, 101 nodes)                101 passed
tests/test_mon_session_rule_qualification.py -q       12 passed, 1 xfailed
tests/test_schema_health_config.mjs (node)                            7/7 ok
tests/test_schema_health_exitcodes.py -q                              7 passed
per-row isolated runs (mon-enroll 5 / mon-alert 5 / mon-monitor-hub 6 /
  session 9+9+9+4+8+3 / mon-tc 5+4+6+4+5+5 / fleet 5)            all passed
python3 scripts/failure_registry_check.py          121 entries, 0 errors
python3 scripts/gen-checksums.py generate && … verify           VERIFY OK
```

`tests/expected-counts.json` is untouched; one floor row is reported to the
lead. Registry `FAIL-4c371782` carries `fix_commit: "pending"` for the lead
to stamp. No commits, no pushes, no ledger rows, no spec `Status:` edits.

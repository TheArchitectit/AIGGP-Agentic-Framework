# Synthetic evidence matrix

This matrix records only behavior exercised in the current checkout. The
focused run was:

```text
python3 -m pytest -q tests/test_sweep_transport.py tests/test_sweep_resume.py tests/test_secret_scan_fleet_coverage.py
21 passed in 1.66s
```

It is local synthetic/loopback evidence, not native CI, an App receipt, a live
hub observation, a fleet event, or deployment evidence.

| Requirement | Actual implementation paths | Actual test names | Current result and limits |
|---|---|---|---|
| `sweep-01` | `hub/github_client.py`: `classify_rate_limit`, `retry_after_seconds`, `GitHubClient.request_with_backoff` | `tests/test_sweep_transport.py::test_classification_requires_evidence_and_headers_are_case_insensitive`; `::test_retry_after_accepts_zero_and_http_dates_but_not_body_fields`; `::test_permission_error_is_returned_not_misreported_as_rate_limit`; `::test_ambiguous_403_uses_bounded_fallback_and_never_body_delay`; `::test_secondary_retry_after_is_not_delayed_by_future_primary_reset` | PASS in focused run. Synthetic HTTP/clock behavior only; no live producer or identity-selection proof. |
| `sweep-02` | `hub/github_client.py`: bounded retry and `not_before`; `hub/sweep.py`: `atomic_write_json`, checkpoint loading, resume and declaration digest | `tests/test_sweep_transport.py::test_exhaustion_is_bounded_and_sticky_for_a_repository`; `::test_ordinary_failure_does_not_silence_later_repository_reads`; `tests/test_sweep_resume.py::test_interrupted_pass_resumes_only_unfinished_work`; `::test_changed_declaration_starts_new_cycle_and_names_change`; `::test_completed_same_inputs_start_a_new_cycle_without_change_record`; `::test_fresh_python_process_resumes_after_recorded_global_wait`; `::test_checkpoint_and_report_are_0600_and_credential_free` | PASS in focused run. No deployment or long-running performance claim. |
| `sweep-03` | `hub/sweep.py`: `summarize`; `scripts/installation_reach.py`: `snapshot`; `scripts/hub_alert.py`: feed projection | `tests/test_sweep_resume.py::test_unreachable_and_failed_entries_remain_named`; `tests/test_secret_scan_fleet_coverage.py::test_all_outside_reach_is_not_clean`; `::test_mixed_finding_and_unfinished_remains_incomplete_and_retains_finding`; `::test_missing_authoritative_total_and_selected_mode_mismatch_are_unknown`; `::test_duplicate_membership_cannot_be_presented_as_authoritative` | PASS in focused run. Registry declaration scope and installation reach are separate; no live installation snapshot was collected. |
| `sweep-04` | `hub/sweep.py`: `coverage_complete`, `sweep_exit_code`; `scripts/installation_reach.py`: bounded reach failure; fleet report handoff | `tests/test_secret_scan_fleet_coverage.py::test_six_declared_repositories_rate_limited_are_all_named_and_unfetched`; `::test_scoped_clean_report_and_feed_are_reachable_and_token_free`; `::test_mixed_finding_and_unfinished_remains_incomplete_and_retains_finding` | PASS in focused run. The six-entry incomplete fixture exercises exit 4 and a complete-with-findings fixture exercises non-clean reporting; no fleet event was dispatched. |

## Explicitly unrun

- Native candidate CI and exact-SHA LAB-HOST-2/App companion receipts: `NOT_RUN`.
- Live hub polling, operational fleet workflows, installation enrollment, and
  deployment: `NOT_RUN`.
- Image publication, release publication, and consumer digest promotion:
  `NOT_RUN`.

The existing direct-mode/legacy path remains a compatibility mode: it can scan
the supplied declaration without an installation reach snapshot, but it cannot
claim owner-wide installation reach. A scanner-unusable reach result is a
non-clean bounded failure (exit 2 at the scanner boundary, or exit 4 at the
coverage handoff), never a clean or scanned result.

An independent Luna auditor ran all 21 focused tests and checked the shell entry point separately. A scoped pass with a finding and an unfinished repository returned 4 and retained the finding. A complete pass with a finding returned 1. The auditor also checked the existing monitor callers and the fresh-process restart.

The fleet-sweep battery caught 12 of 12 mutations and its prose control
survived. The implementation commit is `f2a8ed241eb9ad7dcecee6fad21399bb55c1e423`.

The first candidate's evaluator job found that S20 could no longer introduce
the intended fault. The corrected mutation renames the repository field as
the sweep serializes its report. The heartbeat reads that report and detects
the missing field. The report battery caught 18 of 18 mutations and its four
prose controls survived. [Original evaluator job](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46966768486/job/143769821296).

Independent replay also found that the scan-view battery's M4 no longer put
a network request ahead of the local registry check. The revised mutation
does so while preserving the local call. The outage test detected the missing
alert. The battery caught 16 of 16 mutations and both prose controls survived.

## Test-count manifest correction

The self-gates job for `6014da5bab0bc4df2dfef34e099462d5023f1433`
failed because the three new suites were missing from the test-count manifest.
The test-floor command passed on that run. [Failed manifest join](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46966768486/job/143769821419).

Pinned pytest collected seven tests in each new file and 2,252 across 157
suites. The repository's 90% policy gives each new suite a floor of six and
sets the total floor to 2,026. Both the floor check and the bidirectional
manifest join passed locally with the corrected entries.

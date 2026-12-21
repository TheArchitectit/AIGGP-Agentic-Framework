# Tasks

All behavioral work is complete; see [evidence.md](evidence.md) for exact
commands, node IDs, red-first outputs, digests, gates and per-row conjuncts,
and [evidence-nodes.txt](evidence-nodes.txt) for the cited-node selection run
(87 node IDs, 87 passed). No ledger rows, no spec `Status:` edits, no commits.

## 1. Monitoring contracts

- [x] 1.1 Verify API-offline, heartbeat-only stale and healthy controls, including runner and repository details (`mon-online-01`). All three controls name the runner AND its repo; the **complete real dead-quadlet scenario** is now established — real `/enroll` + `/heartbeat` HTTP into a real HubState registry, the container "stops" (heartbeats stop), two heartbeat intervals pass on the real clock (interval 1s), and the hub alerts. Nodes: `tests/test_monitor_online_qualification.py` (4) + the two existing `test_hub_monitor.py` runner-status nodes. The row's "historical receipt" half is the acceptance bundle the lead's ceremony binds.
- [x] 1.2 Match queued jobs to registered runner labels, apply per-repository threshold overrides, and include repository, run, label and age in alerts (`mon-queue-01`). **Red-first fix landed** (registry `FAIL-1027ebbc`): runs are matched via the jobs API against the repo's registered labels; `queue_threshold_min_by_repo` (+ `HUB_QUEUE_THRESHOLD_MIN_BY_REPO`) is the per-repo override; the detail names run id/name, label(s) and age. Matched / unmatched / unknown-label / no-labels / multiple-runner / threshold-boundary / override cases all controlled. The old behavior (same alert with an empty runner list) is reproduced in evidence.md's red block. Nodes: `tests/test_monitor_queue_qualification.py` (7) + 3 existing pins re-expressed under the new contract.
- [x] 1.3 Verify latest gate results per watched and default branch, failure and timeout, and commit identification (`mon-gates-01`). **Red-first fix landed** (`FAIL-df4df98b`): alerts carry the FULL commit SHA (was `sha[:8]`), the `default` sentinel resolves through the API and is named, and only the latest conclusion per check name alerts (re-run semantics). Nodes: `tests/test_monitor_gates_qualification.py` (4) + 2 existing.
- [x] 1.4 Derive or explicitly configure each scheduled drift period and grace, handle absent or unknown schedules honestly, and test hourly and multi-day schedules and failed scans (`mon-drift-01`). **Red-first fix landed** (`FAIL-6ffafc99`): per-workflow period+grace from explicit config (`drift_periods_min`/`drift_graces_min`) or derived from the workflow file's own cron (max consecutive gap over 74 days = one scheduled period); an absent/unreadable/unparseable schedule raises `drift_schedule_unknown` — never an invented 24h window. Hourly (2h silence alerts), weekly (3d quiet / 8d alerts), failed scan, boundary and unknown-schedule cases controlled. Nodes: `tests/test_monitor_drift_qualification.py` (5) + 3 existing.

## 2. Scanner and security contracts

- [x] 2.1 Qualify comment syntax and generated scaffolding per language, scene connection parsing, Rust test scopes and test-file sizing, including positive and negative controls (`rule-marker-01`, `gate-tscn-01`, `gate-rstest-01`, `gate-size-01`).
  - `rule-marker-01`: `//`, `#`, `--` markers counted in BLOCKING mode per language (3 controls), and the scaffold now instructs each affected file in **its own** syntax — **red-first fix landed** (`FAIL-053cc833`; the HEAD scaffold spoke all three syntaxes at once, 5 controls red against it). Nodes: `tests/test_rule_marker_qualification.py` (9) + 3 existing.
  - `gate-tscn-01`: Godot text format proven not-XML (raw `<`/`&` survives a valid scene), nested node-path connections match bare button names, the orphan is reported BY NAME with exit 1. Nodes: `tests/test_scanner_parsing_qualification.py` (2) + 4 existing.
  - `gate-rstest-01`: **red-first fix landed** (`FAIL-55e19017`, runtime/high): `#[cfg(test)] mod tests {` on ONE line left the blanked region open forever and an out-of-line `mod tests;` blanked the rest of the file — production violations silently vanished (probe output in evidence.md). Both opener forms, production-before-and-after, and the declaration case are now controlled. Nodes: `tests/test_scanner_parsing_qualification.py` (3) + the node-suite bridge.
  - `gate-size-01`: **red-first fix landed** (`FAIL-8d81fdb4`): `*_test.rs`, `*.test.*`, `*.spec.*` were judged at SRC_HARD; classification now follows the requirement's naming list exactly (all six forms at 550 lines pass; the non-test twin is flagged at SRC_HARD). Nodes: `tests/test_scanner_parsing_qualification.py` (2) + 3 existing.
- [x] 2.2 Prove contained-path rejection before reads, including exit class, named path and sealed-evidence non-disclosure (`coh-sec-01`). Through the **complete service** (`python3 -m hub.coherence --request`): traversal, absolute, NUL-bearing and escaping-symlink inventory paths exit 30 (invalid-input) with the offending path named in the reason; the selector escape is UNRESOLVED with the stable `selector-escapes-subject:` reason; the planted host secret appears nowhere in stdout, stderr, the result document, findings or any output file. Nodes: `tests/test_coherence_security_qualification.py` (5) + 2 unit-level resolvers.
- [x] 2.3 Reconcile the duplicate-enrollment loser response with atomic token consumption (`mon-sec-01`). The sealed contract is exact and now asserted so: across real races (8 rounds + a two-token race) the loser always receives `409 {"error": "already_enrolled"}` — never 401 — and exactly one registry row results. The old test's permissiveness is removed from `tests/test_hub_hardening.py`; a mutation probe shows the old assertion ACCEPTS a losing 401 while the strict contract rejects it (evidence.md). Body limits and idle SIGTERM remain pinned by the existing hardening nodes. Registry `FAIL-599c7d31`.
- [x] 2.4 Qualify token hashing, revocation and output handling through enrollment and CI logs without exposing token material (`mon-sec-02`). Real `scripts/runner-enroll.sh` against a REAL hub process (real curl, real response): the response's token appears in no stdout/stderr byte (the surface a CI log captures), the 0600 env file holds it, no other file under the host tree carries it, the registry keeps only a salted hash that verifies the token (and not a near-miss), and revocation removes the verifier. **Named residual (this row is PROVABLE-but-gap-remains):** a HOSTED CI-log capture is deployment evidence — **NOT_RUN** on this host; `runner-enroll.ps1` is **NOT_RUN** on this platform. Nodes: `tests/test_hub_security_qualification.py` (3 for this requirement) + 3 registry-schema nodes.
- [x] 2.5 Establish valid provenance for the shipped template locations; correct the stale `ci-sec-01` closure pointer; test immutable action/image references, adjacent version information, health checks and documented secrets drop-in parsing (`ci-sec-01`). **The row is UNPROVEN permanently** — its sealed conjuncts include "The cited templates/github/workflows/ path is absent and is not a commit range; provenance remains rejected." (all three recorded verbatim in evidence.md; no history invented). The behavioral sub-clauses are nonetheless qualified, two with red-first fixes: the runner-monitor HEALTHCHECK is bound to the endpoint the real hub serves; every digest pin now records its human-readable version adjacent (`FAIL-aec2da7a`: 10 gitlab-ci image pins and the runner quadlet had none); the secrets drop-in is ONE canonical form — the docs' verbatim command now writes exactly the file the shipped unit reads (`FAIL-e4079477`: three name shapes existed and the docs' file was never consumed). The stale closure-pointer correction (`templates/github/workflows/` → `templates/github-workflows/` in `openspec/specs/security-boundaries/spec.md`) is a spec-file edit outside this package's write scope — **routed to the lead** (exact edit named in evidence.md). Nodes: `tests/test_template_security_qualification.py` (3) + 5 supply-chain nodes.
- [x] 2.6 Bind each historical claim to accepted, requirement-specific evidence and an expected digest. Independently validate the bundles and submit only qualified transitions to the state gate. Assessment complete (evidence.md "Historical evidence assessment"): none of the reviewed leads is an accepted requirement-specific historical bundle with an expected digest. The binding/acceptance/state-gate ceremony is the lead's after independent acceptance — **no transition submitted, no history invented**. DG02-U-108 is preserved UNPROVEN with its absent conjuncts named verbatim.

## Verification receipts

See [evidence.md](evidence.md) for exact commands, node IDs, red-first output,
file SHA-256 values, gate results and per-row absent conjuncts. Summary:

```text
PYTHONPATH=.:tests python3 -m pytest tests/test_monitor_queue_qualification.py \
  tests/test_monitor_gates_qualification.py tests/test_monitor_online_qualification.py \
  tests/test_monitor_drift_qualification.py -p no:cacheprovider -q
20 passed

python3 -m pytest tests/test_hub_security_qualification.py tests/test_hub_hardening.py -q
11 passed

python3 -m pytest tests/test_coherence_security_qualification.py -q        5 passed
python3 -m pytest tests/test_scanner_parsing_qualification.py \
  tests/test_regression_sizes.py tests/test_guardrails_scan_node.py -q     30 passed
node tests/test_guardrails_scan.mjs                                        exit 0
python3 -m pytest tests/test_rule_marker_qualification.py \
  tests/test_findings_to_spec.py tests/test_spec_traceability.py -q        40 passed
python3 -m pytest tests/test_template_security_qualification.py -q          3 passed

python3 -m pytest tests -p no:cacheprovider -q
2366 passed, 243 subtests passed

PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
490 passed, 622 subtests passed

PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
87 passed
```

Mutation batteries on every changed surface: `monitor_default_deny` 9/9,
`size_scope` 4/4, `zig_comment` 3/3, `image_state` 42/42, `scan_view` 16/16 —
all killed, all negative controls behaved.

Nine failure-registry entries carry `fix_commit: "pending"` (lead stamps).
`CHECKSUMS.sha256` is regenerated for the five changed tracked files; after
staging the new `hub/monitor_policies.py` the lead re-runs
`python3 scripts/gen-checksums.py generate` and commits the manifest. No
commits, no pushes, no ledger rows, no spec `Status:` edits.

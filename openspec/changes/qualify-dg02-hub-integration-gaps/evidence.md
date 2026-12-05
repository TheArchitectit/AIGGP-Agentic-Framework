# Evidence — hub and integration qualification (2026-12-05)

Working head `3a79e6f` plus the uncommitted qualification delta. Python
3.14.10, bash + real systemd user manager, real podman with the PINNED
coherence image (`ghcr.io/thearchitectit/aiggp-agentic-framework/
devgate-coherence@sha256:eb158e06…`, pulled as a consumer does). Runs at
2026-12-05T07:5x–08:3xZ. This record qualifies current behavior for rows
073–084 and **proposes no ledger transition** — the lead performs the ceremony
after independent acceptance. No spec `Status:` line,
`openspec/state-ledger.jsonl`, or other change package was touched.

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
Class labels: **PROVABLE-and-proven** = every behavioral conjunct the row
names is now bound to passing, cited controls; what remains is the acceptance
conjunct ("No accepted requirement-specific historical bundle and expected
digest were discovered") — the lead's ceremony, exactly the pipeline
DG02-U-157..160 closed through. **PROVABLE-but-gap-remains** = behavior proven
but a named residual the ceremony does not create. **UNPROVABLE** = a sealed
historical-provenance conjunct; no test creates history.

| Row | Req | First sealed conjunct (verbatim) | Class |
|---|---|---|---|
| DG02-U-073 | mon-hub-01 | "No reviewed test establishes one deployment and hub-only peer configuration for every runner." | **PROVABLE-and-proven** (one hub deployment unit; every enrolled runner's configuration carries the hub URL as its only monitoring endpoint) |
| DG02-U-074 | mon-channels-01 | "No reviewed control demonstrates API checks for a registered repository runner without a heartbeat and independently establishes heartbeat-only stale detection." | **PROVABLE-and-proven** (all four API-side check classes alert for a never-heartbeated registered runner; heartbeat-only stale proven independently) |
| DG02-U-075 | mon-registry-01 | "Persistent volume deployment and complete committed host-data hygiene need row-bound evidence." | **PROVABLE-but-gap-remains** (persistent-volume placement + hygiene scan + placeholder example proven; named residual: live fleet host data still sits in the ARCHIVED design doc and is quoted in one failure-registry description — historical/append-only content, routed) |
| DG02-U-076 | mon-deadman-01 | "The cited window does not establish installed systemd failure or hosted-runner exclusion." | **PROVABLE-and-proven** (real installed systemd units enter `failed` on a dead hub / unperformable check and pass on polling-disabled; the check and its installer refuse GitHub-hosted runners) — named NOT_RUN below: the `ImageOS` marker's presence on a live GitHub-hosted image is documented, not measured here |
| DG02-U-077 | mon-local-01 | "The local-only listener requirement needs enforced and independently tested address boundaries." | **PROVABLE-and-proven** (red-first fix: bind policy enforced fail-closed at the one server constructor and at startup; direct, environment and resolved-address inputs tested) |
| DG02-U-078 | coh-int-01 | "Equivalent end-to-end canonical results across actual local and CI adapters need row-bound evidence." | **PROVABLE-and-proven** (both actual adapters, identical immutable inputs, real containerized driver on the pinned image: byte-identical canonical results) |
| DG02-U-079 | coh-int-02 | "Preservation of all five required advisory and identity fields through reporting needs proof." | **PROVABLE-and-proven** (red-first fix: the reporting join now preserves the violation, enforcement state, advisory age, exception expiry and every immutable identity) |
| DG02-U-080 | coh-int-03 | "Consumer-level PASS and centrally approved ADVISORY promotion policy needs proof." | **PROVABLE-and-proven** (red-first fix: the consumer seam promotes only PASS; ADVISORY only under explicit central, stage-scoped acceptance; changed candidate invalidates the previous result) |
| DG02-U-081 | coh-int-04 | "The signed-but-unevaluated upstream artifact needs an explicit decision-level rejection control." | **PROVABLE-and-proven** (red-first fix: named decision-level rejection of signed upstream records; the same record stays legal as an explicit assertion input) |
| DG02-U-082 | coh-int-05 | "A row-bound timeout and malformed canonical result receipt is missing." | **PROVABLE-and-proven** (the template's own verdict code over the timeout and malformed shapes reports failed/error, never a pass) — named NOT_RUN below: a CI-platform timeout that creates the shape is platform behavior |
| DG02-U-083 | coh-int-06 | "The reviewed receipt does not demonstrate the entire CI-to-hub nonpassing path." | **PROVABLE-and-proven** (real gate block cannot run → SKIPPED with reason + non-zero → hub records non-passing; skip keeps its own class; absence is non-passing) |
| DG02-U-084 | coh-int-07 | "A two-repository isolation control, including empty watched branches, needs row-bound proof." | **PROVABLE-and-proven** (two real registered repos polled independently; watched-branch filtering; empty watched branches are an explicit no-op; `(repo, check-class, runner)` dedupe key) |

Every row also carries verbatim: **"No accepted requirement-specific
historical bundle and expected digest were discovered."** That conjunct is
closed only by the lead's ceremony (sealed requirement-specific bundle,
independent acceptance, ledger row + spec state edit) — as DG02-U-157..160
demonstrated. Nothing here claims it. None of rows 073–084 belongs to the
campaign's historical-provenance class ("citation is empty" / "provenance
remains rejected"): no row in this package is UNPROVABLE-by-design, and no
historical claim was manufactured.

## Red-first — defects reproduced before any change

Each fix below was reproduced red against the unmodified code (the additive
module present where one was created, exactly as the package-release package
recorded its red-first runs), then landed and re-run green.

### mon-local-01 — the unenforced bind (7 failed, 7 passed)

`git stash push hub/server.py hub/config.py hub/main.py` (the additive
`hub/bind_policy.py` present but HEAD's `create_server` not consulting it):

```text
PYTHONPATH=. python3 -m pytest tests/test_hub_local_network_qualification.py -q
7 failed, 7 passed in 32.39s
```

Red at HEAD: wildcard/public binds ACCEPTED at the server boundary (the exact
batch-007 observation: `HUB_BIND_HOST=0.0.0.0` was accepted and bound), the
environment path accepted `0.0.0.0`, unresolved/invalid names died in raw
socket code instead of a named fail-closed refusal, the IPv6 wildcard `::`
was accepted, no DNS pinning/re-check existed, and hub startup neither failed
closed with a named reason nor left the port unbound. Green at HEAD: the pure
policy-classification controls (loopback acceptance, LAN-range classification,
v4-mapped literals, `localhost` real resolution) — bind_policy was present but
unconsulted.

### mon-registry-01 — committed host data (3 failed, 2 passed)

`git stash push hub/schema/runners.example.json scripts/runner-enroll.ps1
templates/ci/service-endpoint.sh`:

```text
PYTHONPATH=. python3 -m pytest tests/test_registry_hygiene_qualification.py -q
3 failed, 2 passed in 0.99s
```

Red at HEAD: the shipped example carried the live fleet machine alias
`ci-host-a` and a CGNAT address while declaring "placeholder values only"; the
shipped runner-monitor surface carried `100.64.0.101` (a live-usable tailnet
address) in `scripts/runner-enroll.ps1`'s examples and as
`templates/ci/service-endpoint.sh`'s DEFAULT hub URL; the complete-tree scan
therefore found host data outside the named findings.

### mon-deadman-01 — the unenforced hosted exclusion (2 failed, 5 passed)

`git stash push scripts/hub-watchdog.sh scripts/lib/runner-units.sh`:

```text
PYTHONPATH=. python3 -m pytest tests/test_watchdog_deadman_qualification.py -q
2 failed, 5 passed in 3.16s
```

Red at HEAD: the dead-man check RAN on a GitHub-hosted runner (and would have
reported on one), and `install_watchdog` would install the watchdog unit
there — "the check SHALL not run on GitHub-hosted runners" existed only in the
requirement text.

### coh-int-02 — the lossy reporting join (2 failed, 2 passed)

`git stash push hub/coherence/report.py`:

```text
PYTHONPATH=. python3 -m pytest tests/test_fleet_reporting_qualification.py -q
2 failed, 2 passed in 0.22s
```

Red at HEAD: `report.summarize` carried neither the violation and its
enforcement state nor the immutable identities — of coh-int-02's five fields
only advisory age and exception expiry survived ingestion.

### coh-int-03/04 — the ungated promotion seam (3 failed, 3 passed)

`git stash push hub/coherence/attest.py` (the additive
`hub/coherence/consumer_policy.py` present but `verify_promotion` not
consulting it):

```text
PYTHONPATH=. python3 -m pytest tests/test_consumer_policy_qualification.py -q
3 failed, 3 passed in 1.00s
```

Red at HEAD: a FAIL decision PROMOTED its candidate (signature + binding
only), an ADVISORY promoted with no central acceptance (and a
consumer-recorded "acceptance" was equally effective), and a validly signed
upstream artifact met no named decision-level rejection at all.

## Fixes landed (each logged to the failure registry, `fix_commit: "pending"`)

| Registry id | Row | Fix |
|---|---|---|
| `FAIL-6f7ed5a9` | mon-local-01 | `hub/bind_policy.py` (new) + `hub/server.py::create_server` + `hub/config.py` (`allowed_lan_ranges`) + `hub/main.py` (named fatal startup): loopback always allowed; LAN addresses only inside explicitly configured ranges (a range covering non-local space is refused as misconfiguration); wildcard, public, invalid and unresolved binds fail closed with a named reason; DNS answers are all checked (no smuggling a public address beside a local one) and the listener binds the RESOLVED LITERAL (pinned; a DNS change cannot widen a running listener; every restart re-resolves and re-checks). IPv6 classified and bound (AF_INET6) under the same policy. |
| `FAIL-e35dc2c7` | mon-registry-01 | `hub/schema/runners.example.json` (placeholder aliases `example-runner-host` / `example-noimage-host`, TEST-NET address), `scripts/runner-enroll.ps1` and `templates/ci/service-endpoint.sh` (the baked `100.64.0.101` replaced with the IANA documentation address `203.0.113.10`). The example now matches its own "placeholder values only" declaration and the sibling `services.example.json` convention. |
| `FAIL-ce1e1ff1` | mon-deadman-01 | `scripts/hub-watchdog.sh` refuses to RUN and `scripts/lib/runner-units.sh::install_watchdog` refuses to INSTALL on a GitHub-hosted runner (the hosted-image `ImageOS` marker), each with a named NOT-APPLICABLE notice — never a silent pass. |
| `FAIL-307bc0ae` | coh-int-02 | `hub/coherence/report.py::summarize` passes the violation (findings) and the per-assertion outcome + enforcement through VERBATIM and carries the full immutable-identity block (`identities`) alongside the derived advisory-age and exception-expiry views. |
| `FAIL-3d156231` | coh-int-03/04 | `hub/coherence/consumer_policy.py` (new) + `hub/coherence/attest.py::verify_promotion` decision gate (after the candidate-digest check, so every pre-existing reason string is preserved): only a canonical coherence result is admitted as a decision basis (upstream records rejected BY NAME), only PASS on a fresh-promotion run advances, and ADVISORY advances only under explicit CENTRAL, stage-scoped acceptance (`advisory_promotion.accepted_stages` in the central policy document — a field the frozen v1 policy schema cannot carry, so under the shipped contract ADVISORY promotion is fail-closed by design). |

## Per-requirement evidence

Node IDs below are exact pytest node ids; the full cited set is
[evidence-nodes.txt](evidence-nodes.txt) (59 nodes) and its selection run is
recorded in the receipts.

### mon-hub-01 — one deployment, hub-only peer configuration (DG02-U-073)

`tests/test_hub_deployment_qualification.py` (3 nodes):
`test_the_monitor_template_deploys_exactly_one_hub_service` (the shipped
monitor template carries exactly one container unit — one `ContainerName`,
one published port),
`test_a_deployed_runner_template_configures_no_monitoring_endpoint` (a runner
deployed from `templates/runner/` configures NO monitoring endpoint — no peer
list, nothing to connect to besides GitHub registration), and
`test_every_enrolled_runner_on_a_host_is_configured_with_the_hub_url_only`
(TWO runners enrolled on one host by the REAL `scripts/runner-enroll.sh`; the
per-runner env files — the configuration every monitoring unit reads — carry
exactly one endpoint key, `HUB_URL`, and it is the hub; no generated unit
hardcodes any endpoint literal; the unit set is per runner).
Pure qualification — no fix required. 3/3 green.

### mon-channels-01 — dual evidence channels (DG02-U-074)

`tests/test_monitor_channels_qualification.py` (5 nodes), real HubState
registry (a REGISTERED runner whose record has NO heartbeat — the scenario's
case), real MonitorLoop and real HTTP transport:
`test_api_side_checks_alert_for_a_runner_that_has_never_heartbeated` (online,
queue, gates and drift check classes ALL run and alert with zero heartbeats),
`test_the_heartbeat_channel_alone_marks_a_spoke_stale` (API says online, no
heartbeat ever → `runner_offline` with "heartbeat stale (never)" — the
heartbeat channel alone),
`test_the_api_channel_alone_detects_an_offline_runner_with_a_fresh_heartbeat`
and `test_the_api_channel_alone_detects_a_stalled_queue` (polling alone
suffices), plus the negative control
`test_a_runner_present_on_both_channels_and_current_alerts_nothing`.
Pure qualification — no fix required. 5/5 green.

### mon-registry-01 — registry placement and committed host-data hygiene (DG02-U-075)

`tests/test_registry_hygiene_qualification.py` (5 nodes):
`test_the_registry_lives_on_the_hub_s_persistent_volume` (the shipped quadlet
mounts the named persistent volume `devgate-hub-data:/data` at the hub data
dir; a REAL enrollment over the real HTTP `/enroll` intake writes
`runners.json` under the data dir — validating against the shipped schema —
and no registry state lands in the repository),
`test_the_registry_example_is_placeholder_valued_only` (red-first above),
`test_shipped_runner_monitor_files_carry_no_host_data` (every tracked file
under `hub/`, `templates/`, `scripts/`, `container/` scanned for the three
classes the requirement names — tokens, non-placeholder host IPs, credentialed
URLs — clean after the fix),
`test_the_host_data_scan_catches_each_class_it_claims` (NEGATIVE CONTROLS:
each planted class is detected; placeholder-only content is not flagged — the
scan cannot pass vacuously), and
`test_the_complete_committed_tree_carries_only_the_named_historical_host_data`
(the complete tracked tree outside two documented excluded classes —
`tests/`, where fixtures plant host-shaped values by design, and the audit
trail — the failure registry and this package's evidence — which NAMES the
findings it reports; every other tracked file is scanned and the finding set
must equal the named set exactly).

**Named residual (why this row is PROVABLE-but-gap-remains):** the complete
committed tree still carries live fleet host data in content this package may
not touch — the ARCHIVED design doc
`openspec/changes/archive/2026-10-01-devgate-spec-coherence-service/design.md`
(names `workstation-a`, `ci-host-a`, two live tailnet addresses and live runner names in
its fleet-reconnaissance paragraph). It is enumerated in the control's named
set and routed to the lead; a NEW committed host IP anywhere in the scanned
content fails the control. (Two classes are excluded from the complete-tree
equality by design and named in the control: `tests/` fixtures, which plant
host-shaped values deliberately, and the audit trail, which quotes the values
it reports.)

### mon-deadman-01 — installed failure and hosted exclusion (DG02-U-076)

`tests/test_watchdog_deadman_qualification.py` (7 nodes):
`test_a_dead_hub_fails_the_installed_watchdog_unit` — the unit bytes the REAL
`install_watchdog` generates are installed into the REAL systemd user manager
(unique name, removed afterwards) and the manager's own state proves the
contract: a dead hub leaves `ActiveState=failed`, `Result=exit-code`, a
non-zero `ExecMainStatus`;
`test_polling_disabled_passes_the_installed_unit_with_a_warning` — the same
installed unit against the REAL hub's real `/health` with
`polling_enabled: false` passes (`Result=success`) — a hub that was never
given a PAT is not a dead hub (disabled-polling control);
`test_an_unperformable_check_fails_the_installed_unit` — a ticket without
`HUB_URL` fails the unit with status 2 (failure control: the check exits
non-zero rather than pass when it cannot perform the check);
`test_the_check_does_not_run_on_a_github_hosted_runner` (red-first fix) — with
the hosted-image marker set the script reports a named NOT-APPLICABLE skip and
performs NO poll at all (its curl is never invoked);
`test_the_watchdog_is_not_installed_on_a_github_hosted_runner` — the install
path refuses the same host (no unit written);
`test_a_wedged_poll_loop_is_a_failure_and_polling_disabled_is_a_warning` and
`test_unperformable_and_unparseable_checks_never_pass` — the script-level
failure/disabled/malformed controls.

**Named NOT_RUN:** the `ImageOS` marker is GitHub-hosted-runner imagery
documentation (`actions/runner-images`); its presence on a live hosted image
was not measured here (no GitHub-hosted runner on this host). The exclusion
behavior itself is fully exercised over the marker contract.

### mon-local-01 — enforced local-only listener (DG02-U-077)

`tests/test_hub_local_network_qualification.py` (14 nodes), real sockets and
real HTTP. Refusal side: `test_wildcard_and_public_binds_are_refused_at_the_server_boundary`
(`0.0.0.0`, `::`, `""`, `*`, TEST-NET-class public addresses — each refused at
`create_server`), `test_the_environment_path_reaches_the_same_fail_closed_boundary`
(`HUB_BIND_HOST=0.0.0.0` through `Config.from_env` — the batch-007 shape),
`test_unresolved_and_invalid_bind_names_fail_closed`,
`test_a_lan_range_covering_public_space_is_refused_as_misconfiguration`.
Acceptance side: `test_every_loopback_address_is_an_accepted_local_listener`,
`test_ipv6_loopback_is_local_and_ipv6_wildcard_is_refused`,
`test_v4_mapped_v6_literals_are_judged_as_their_v4_address`,
`test_a_lan_address_is_allowed_only_inside_an_explicitly_configured_range`.
DNS: `test_a_resolved_name_is_checked_and_bound_as_the_pinned_literal` (real
`localhost` resolution; the socket binds the resolved literal),
`test_no_answer_can_smuggle_a_public_address_next_to_a_local_one`,
`test_dns_change_handling_pins_the_listener_and_rechecks_on_restart` (the
running listener stays on the startup literal — fail-closed direction — and
the next bind re-resolves and refuses a now-public answer). Startup:
`test_the_hub_process_fails_closed_on_a_wildcard_bind_and_names_the_refusal`
(real `hub.main` subprocess: exit non-zero, named refusal, the port stays
free), `test_the_hub_process_serves_on_loopback_and_shuts_down_cleanly`,
`test_an_unresolvable_startup_name_fails_closed_without_a_listener`.

**Named NOT_RUN (task 1.3's second half):** verifying the running listener,
the required host-firewall rule and the outbound-only assumptions on a
deployed monitor-hub is controlled-environment deployment evidence and was not
run here. The deployment posture itself is routed (below): the runbook and
the hub quadlet still describe the pre-enforcement `0.0.0.0` container bind,
which the enforced boundary now refuses at startup.

### coh-int-01 — equivalent canonical results across adapters (DG02-U-078)

`tests/test_integration_adapters_qualification.py::
TestCohInt01EndToEndEquivalence::
test_the_local_and_ci_adapters_produce_equivalent_canonical_results` —
identical immutable inputs (one real synthetic world) through BOTH actual
adapters: the local adapter is the real `scripts/coherence-local` end to end,
and the CI adapter is the template's OWN builder + driver commands, extracted
verbatim at test time (the `test_coherence_local_wrapper` extraction) and
replayed. Both drive the real containerized service (`-m hub.coherence
--request … --launch-config …`, real podman, the PINNED image digest from the
identity registry). The two runs complete (`decision=PASS`, error null) and
their canonical `result.json` payloads are BYTE-IDENTICAL (equal ERROR
envelopes were explicitly excluded as a vacuous pass). No repository-specific
gate logic exists in either adapter — the single builder
(`hub.coherence.invoke`) is shared.

### coh-int-02 — five fields through reporting (DG02-U-079)

`tests/test_fleet_reporting_qualification.py` (4 nodes), real service run
recording an underlying violation with advisory enforcement (stage 1 + a
covering, unexpired centrally approved exception), then the real
`report.summarize` ingesting result + run metadata:
`test_fleet_reporting_preserves_the_violation_and_its_enforcement_state`
(findings and ledger preserved verbatim; the violated row's outcome and
advisory enforcement survive),
`test_fleet_reporting_preserves_advisory_age_and_exception_expiry` (advisory
age measured against the CONTEXT's evaluation time — 16.0 days — and the
exception's expiry date with its derived remaining life),
`test_fleet_reporting_preserves_every_immutable_identity` (subject, openspec,
policy, context, evaluator-image and evidence-manifest digests), and
`test_a_sealed_result_reports_identically_at_any_wall_clock_time` (the same
sealed result reports identically whenever it is read).

### coh-int-03 — consumer promotion policy (DG02-U-080)

`tests/test_consumer_policy_qualification.py`:
`test_a_pass_result_promotes_the_exact_subject_digest_at_the_consumer` (real
PASS run: the real promotion seam advances the exact subject digest and
refuses every other),
`test_a_non_passing_decision_never_promotes` (red-first above),
`test_advisory_promotes_only_under_explicit_central_stage_scoped_acceptance`
(real ADVISORY run (violation covered by a centrally approved exception):
refused without acceptance, promoted only with central acceptance naming ITS
stage, refused for another stage's acceptance, and a "acceptance" recorded in
the result itself is never consulted — acceptance is central-only), and
`test_a_changed_candidate_invalidates_the_previous_result` (a repair changes
the subject: the previous result is invalid for the new digest
(`candidate-digest-mismatch`) and only a NEW evaluation of the repaired tree
promotes). Scenario 3 (vision advice nondeterminism) is pinned at the
evaluator boundary by the cited 3D-slice nodes:
`TestVisionObservationPosture::test_unpinned_vision_observation_is_advisory_even_at_stage_4`,
`::test_pinned_reproducible_vision_rubric_participates_and_replays_identically`,
`::test_pinned_vision_without_artifacts_fails_loudly` — an unpinned
observation is advisory and can never become an enforced pass, which the
consumer gate above complements (an advisory result never advances absent
central acceptance).

**Established behavior recorded honestly:** the frozen v1 central policy
contract (`policy-bundle.schema.json`, `additionalProperties: false`) carries
NO advisory-acceptance field, so no valid shipped bundle can explicitly accept
ADVISORY promotion — under the shipped central policy only PASS promotes, and
the requirement's "unless" branch is fail-closed by contract, not by accident.
The acceptance reader exists so any future acceptance is central-only and
stage-scoped.

### coh-int-04 — signed-but-unevaluated rejection (DG02-U-081)

`tests/test_consumer_policy_qualification.py`:
`test_a_signed_upstream_artifact_is_rejected_at_the_decision_level` — a REAL
signed upstream artifact (OAP evidence envelope, real Ed25519, provisioned
trust store) VERIFIES as a signature (`verify_envelope` ok, `native_status:
success`) and is nonetheless rejected BY NAME at the decision level
(`upstream-record-is-not-a-coherence-decision`), through
`consumer_policy.admit_decision_record` and through the promotion seam
itself; a bare build/test record is the same named refusal; a canonical
result is admitted (negative control); and
`test_an_upstream_record_is_accepted_only_as_an_explicit_assertion_input` —
the same upstream record as a captured fact (an explicit assertion input,
with its content under the context root and digest-bound) runs to a normal
decision: legal as input, never as decision.

### coh-int-05 — timeout and malformed-result semantics (DG02-U-082)

`tests/test_integration_adapters_qualification.py::
TestCohInt05AdapterErrorSemantics` (5 nodes). The receipt executes the
TEMPLATE'S OWN exit/result agreement code, extracted verbatim, over the real
failure shapes: `test_a_timeout_shape_reports_a_failed_check_never_a_pass`
(the adapter timed out waiting: no canonical result exists — the extracted
verdict code reports `FAIL (… decision UNREADABLE …)` and a non-zero job,
never a neutral or passing check),
`test_a_malformed_canonical_result_reports_a_failed_check_never_a_pass`,
`test_a_disagreeing_exit_and_result_fails_closed` (exit/result disagreement
never resolves toward the permissive signal),
`test_an_agreeing_pass_still_passes` (negative control: the verdict code is
not fail-shaped), and
`test_the_local_adapter_surfaces_error_semantics_for_invalid_input` (the real
wrapper relays invalid input as exit 30 — ERROR class — never default-allow).
The fleet-adapter half of the same requirement (a `timed_out` gate conclusion
surfaces as `coherence_failure`, never silent) is pinned in
`tests/test_hub_monitor_default_deny.py` and exercised in the coh-int-06
path below.

**Named NOT_RUN:** a CI PLATFORM timeout that kills the adapter mid-wait is
platform behavior and cannot be manufactured on this host; the receipt binds
the adapter's handling of the shape through the template's own code.

### coh-int-06 — the entire CI-to-hub nonpassing path (DG02-U-083)

`tests/test_integration_adapters_qualification.py::
TestCohInt06CiToHubNonpassingPath` (2 nodes, 2 subtests):
`test_a_gate_that_cannot_run_reports_skipped_with_a_reason_and_non_zero` —
the template's REAL `Run coherence gate` block (GitHub expressions substituted
exactly as GitHub substitutes them before bash) runs both cannot-run shapes
(pinned-digest disagreement; control-plane inputs not provisioned): each
reports `SKIPPED (…reason…)` in the step summary AND a non-zero job — a named
gate never exits 0 having evaluated nothing;
`test_the_entire_ci_to_hub_nonpassing_path` — CI side (the real block, cannot
run) → the platform conclusion that run records → the REAL hub monitor: the
non-zero job's `failure` conclusion raises `coherence_failure`, a
workflow-level `skipped` keeps its own non-passing class
(`coherence_skipped`), and NO conclusion at all raises `coherence_absent` —
absence is never green.

### coh-int-07 — per-repository fleet independence (DG02-U-084)

`tests/test_repo_isolation_qualification.py` (4 nodes), two REGISTERED
repositories each with its own repo-scoped runner, real `_poll_enrolled_
repositories` iteration and the real `GitHubIssueNotifier` against a local
fake issues API:
`test_two_registered_repositories_are_polled_independently` (A's own
coherence failure alerts under A; B never borrows it),
`test_each_repo_consumes_its_own_watched_branches_only` (a failure on an
unwatched branch is not this repo's finding; the same failure on the watched
branch alerts),
`test_empty_watched_branches_record_an_explicit_no_op_not_a_pass`
(`coherence_unconfigured`, "no-op … not a pass"), and
`test_alert_deduplication_follows_the_repo_check_class_runner_key` (one open
issue per `(repo, check-class, runner)`; the same class+runner under another
repo is a second issue — the existing dedupe key, honored).

## File digests (SHA-256)

```text
5d1e0ebeb88e7aaa98de460c85394249a623221fa8114b050859dcf981940452  hub/bind_policy.py
2406723de6b505fe9209f5e76d8d5b6f1196f7d4e3f242ae68b70b8ec09b11b9  hub/coherence/consumer_policy.py
df634e63fca1a7ca09ce17c543bc69e8b7bef79a38c6e3b2546a5601f397b757  hub/server.py
a8d7e26bd5bb0308764eaf6fb882bed3197ffc3b0918b55c7b84186ed547628c  hub/config.py
9663f4fbf8ba583ccb1f46f1f25cf8134c0e5acd117ae8760dfd1efef4b6d3c2  hub/main.py
a35fef02c6c1b0bc63adc5d391c69bd9c18c39e63fb31b06138f9ee715e5fbf5  hub/coherence/report.py
b34caaef6446e2e09879aa7529dcd49ce956bd1fc091893dcb29fc2ae62d62ee  hub/coherence/attest.py
c062b8b7ae120f132ebdca682c6b277bdb3d35a54c9b4c11b76c15b2cf5f85b1  scripts/hub-watchdog.sh
1d5a976bc404a15ea44ae90c531d4efae14d85c258026588ef2691490ba85301  scripts/lib/runner-units.sh
a9be06c2840354e018c349002ce8c09a8a9b05a1387f529c572dc19552b3106a  scripts/runner-enroll.ps1
b1b8bb38a2cb9d0f295afa3e4cd5ed0dd6b5c19368c85e73aa109fb456edc690  templates/ci/service-endpoint.sh
d6fd6445db0812fe00e0c8f162bdb7809c46772ad1c475f82ad3e5ddc813386b  hub/schema/runners.example.json
46678f5a0c2d17b706f913a687586ac494fa525d02bd0f8ac05145d2812cd260  tests/fixtures/runner_spoke.py
5ed1e3d33ee4f398b43aa35d86a8e19fd16b5a7795062170ff74517be0056e8c  tests/test_hub_watchdog.py
fe6acd12919183fff6f866580fbd172c3c38dbaaee6fc26bd47ddc9893329139  tests/test_hub_local_network_qualification.py
f827f7ce464ce4ef00635ed547af8d588c41b038b2068b2b6a32787dbd957989  tests/test_hub_deployment_qualification.py
57e6c075bc44b169e39ae498fe160e41632562cb81578ccb38b015f41256c7f0  tests/test_monitor_channels_qualification.py
c892611659f72e74f6ffc9f6c2fc409111b7242884ac66882f791aaee5c5b409  tests/test_registry_hygiene_qualification.py
7a85c1640e9c733ee44e1415f22db9e10057a0b9bd1a7fdbb63e6bc970064c7d  tests/test_watchdog_deadman_qualification.py
fda8f8ae49191b9fa410a268ba56a7f3c7add46b8dd6a60bbcb50e7062932781  tests/test_fleet_reporting_qualification.py
991b2b486225082ed3b580937ca2ba740fdc36986b0d7fe36b50bc02605a6559  tests/test_consumer_policy_qualification.py
66f576fa41f376e13214fff95c0ec5eb0a3d02f60bf3835e8be22e4bbb1c5387  tests/test_repo_isolation_qualification.py
f3e9be726f8d5d4a01f558871d9845950dbb96ffed537151783f5727aa969bbf  tests/test_integration_adapters_qualification.py
```

## Historical evidence assessment (task 3.5)

None of rows 073–084 is an accepted requirement-specific historical bundle
with an expected digest. Their review chains cite batch-007 finding documents
(`evidence/evidence/findings/dg02-u-073..084`) and a bundle-manifest digest —
review evidence, not accepted requirement-specific bundles. The second sealed
conjunct on every row ("No accepted requirement-specific historical bundle
and expected digest were discovered") is therefore preserved and is the
acceptance ceremony's to close: sealed requirement-specific bundle →
independent acceptance → ledger row + spec state edit in one commit → state
gate. No transition is submitted here and no history was invented.

## Verification receipts

```text
# qualification suites (this package)
python3 -m pytest tests/test_hub_local_network_qualification.py -q          14 passed
python3 -m pytest tests/test_hub_deployment_qualification.py -q               3 passed
python3 -m pytest tests/test_monitor_channels_qualification.py -q             5 passed
python3 -m pytest tests/test_registry_hygiene_qualification.py -q             5 passed
python3 -m pytest tests/test_watchdog_deadman_qualification.py -q             7 passed
python3 -m pytest tests/test_fleet_reporting_qualification.py -q              4 passed
python3 -m pytest tests/test_consumer_policy_qualification.py -q              6 passed
python3 -m pytest tests/test_repo_isolation_qualification.py -q               4 passed
python3 -m pytest tests/test_integration_adapters_qualification.py -q         8 passed,
                                                                            2 subtests

# cited-node selection run (evidence-nodes.txt, 59 nodes)
PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q  59 passed,
                                                                            2 subtests

# full suites
python3 -m pytest tests -p no:cacheprovider -q                              2495 passed,
                                                                            1 skipped (the rule-
                                                                            enforcement suite's
                                                                            named parser NOT_RUN),
                                                                            248 subtests (305s)
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
                                                                            490 passed,
                                                                            622 subtests

# gates over the delta
python3 scripts/regression_check.py --all --pre-commit                      rc 0
python3 scripts/game_regression.py --all --pre-commit                       2 issues, both
                                                                            pre-existing pattern
                                                                            matches in
                                                                            hub/coherence_view.py
                                                                            (not this diff)
node scripts/guardrails-scan.mjs                                            rc 0 (71 warnings,
                                                                            non-blocking;
                                                                            pattern scan clean)
bash scripts/silent-success-scan.sh                                         rc 0
node scripts/schema-health-check.mjs                                        rc 2 (SKIPPED — no
                                                                            database configured)
node scripts/semantic-scan.mjs                                              rc 1 FAIL-CLOSED
                                                                            (typescript parser
                                                                            absent: "evaluated
                                                                            NOTHING — tooling
                                                                            error")
DEVGATE_SEMANTIC_REQUIRED=0 node scripts/semantic-scan.mjs                  rc 0 (explicit SKIP —
                                                                            evaluated NONE)
python3 scripts/failure_registry_check.py                                   rc 0 (113 merged
                                                                            entries, 0 errors)
python3 tests/gen_floors.py                                                 OK — 188 suites,
                                                                            floors hold (9 new
                                                                            rows added; no
                                                                            existing floor
                                                                            touched)
python3 scripts/gen-checksums.py generate && … verify                       173 checksums,
                                                                            VERIFY OK
```

`CHECKSUMS.sha256` regenerated (173 entries — 171 → 173: the two new
source modules (`hub/bind_policy.py`, `hub/coherence/consumer_policy.py`)
staged `git add -N` plus changed tracked files' new digests).
The lead re-runs `python3 scripts/gen-checksums.py generate` at the landing
commit. `tests/expected-counts.json` gained 9 floor rows (one per new suite)
and no existing row was touched — a full regeneration would have LOWERED
`test_dg02_batch_014_integrity`'s floor, which the campaign rules forbid.

## Routed to the lead (outside this package's write scope)

1. **Stamp 5 `fix_commit: "pending"` entries** (table above) with the landing
   commit SHA: `FAIL-6f7ed5a9`, `FAIL-e35dc2c7`, `FAIL-ce1e1ff1`,
   `FAIL-307bc0ae`, `FAIL-3d156231`.
2. **`CHECKSUMS.sha256`** commits with the changes (already regenerated here).
3. **Live fleet host data in the archived design doc** (mon-registry-01
   residual): `openspec/changes/archive/2026-10-01-devgate-spec-coherence-
   service/design.md` names live machines and tailnet addresses in its
   fleet-reconnaissance paragraph (`workstation-a`, `ci-host-a`, two `100.x` tailnet
   addresses, live runner names). Historical content is not rewritten here;
   decide whether the archive is redacted, annotated or left as sealed
   history — the hygiene control pins the finding set either way.
4. **Registry descriptions quoting removed host data**: `FAIL-e35dc2c7`'s own
   description quotes the literal it records as removed (the registry is
   append-only, so the entry stands; the hygiene control excludes the audit
   trail from its complete-tree equality for exactly this reason). Consider a
   convention that descriptions name such values without quoting them.
5. **Deployment instructions for the enforced bind (mon-local-01 task 1.3)**:
   the hub quadlet (`templates/runner-monitor/devgate-hub.container`) still
   sets `Environment=HUB_BIND_HOST=0.0.0.0` and
   `docs/runner-monitor-monitor-hub.md` ("Firewall — explicit bind, never
   0.0.0.0 by default") still describes that override as deliberate. The
   enforced boundary REFUSES a wildcard bind at startup now, so the
   documented container deployment must move to an explicitly configured LAN
   posture (`HUB_BIND_HOST` = the monitor-hub's LAN address or name,
   `HUB_ALLOWED_LAN_RANGES` = the LAN's CIDR blocks) — the runbook prose is
   outside this package's write scope. Deployment verification of the running
   listener + firewall + outbound-only assumptions is task 1.3's
   controlled-environment half (NOT_RUN here).
6. **Two inert regression patterns**: `FAIL-ce1e1ff1` and `FAIL-307bc0ae`
   carry multi-line `regression_pattern` shapes; the registry scanner matches
   PER LINE (`scripts/game_regression.py`), so those two guards cannot fire.
   Their regression protection is the cited tests. A corrected single-line
   signature, if one can be found, belongs in a follow-up entry (same
   treatment as the package-release package's dead `FAIL-8d81fdb4` pattern).
7. **`templates/ci/service-endpoint.sh` default** (mon-svcdisco-01 family):
   the baked default hub URL is now the TEST-NET placeholder; the deeper
   question — whether a shipped template should carry ANY default endpoint
   rather than failing closed with "set HUB_URL" — is a service-discovery
   policy call.

No ledger rows, no spec `Status:` edits, no commits, no pushes.

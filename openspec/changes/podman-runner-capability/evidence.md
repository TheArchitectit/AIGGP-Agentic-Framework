# Evidence — Podman runner capability

## Focused checks at candidate HEAD

- Command: `python3 -m pytest -q tests/test_monitor_queue_qualification.py
  tests/test_hub_registry.py tests/test_hub_enroll_heartbeat.py
  tests/test_runner_heartbeat_image.py` — 67 passed at the pre-merge candidate;
  after merge, the combined focused set including smoke/workflow controls passed
  72 tests at the candidate SHA recorded in the landing commit.
- `openspec validate podman-runner-capability --type change --strict` — valid.
- Both new requirements are source-marker-bound: `runner-podman-rootless-01`
  on the heartbeat probe and `runner-podman-rootless-02` on the monitor policy.
  Manifest binding proves source identity only, not live host behavior.

## Live smoke and routing evidence

[Measured] Manual CI run `53223598153` at SHA `21022b1bfbe714816868645607f05dc81077b6fe`
completed with overall failure. Its evaluator-image job `164832360017` ran on
runner 28 `ucs03-devgate-podman`, with job labels `['devgate-podman']` (the old
shared selector). The protected-store smoke, image build, schema resolution and
recorded-identity checks passed. The publish job was skipped. This proves that
runner 28 executed the smoke successfully under the old shared label.

A separate run, `53223036402` at the same SHA, failed the rootless check on
runner 34 `ucs03-ci03-podman` under the shared label. The dedicated
`rootless-podman` selector was added later in commit `ea1a296b`; run
`53223598153` predates that selector and is not evidence for it. A prior note
cited run `53226389041` as a selector PASS, but that run is not independently
resolvable from the available GitHub API (`404`) and has no recorded job-label
list/full-SHA evidence. Treat that citation as unverified, not as a live pass.
Runner 28 currently carries `rootless-podman`; persistence at reconfiguration
remains unverified.

## Capability semantics and remaining ownership

The heartbeat reports nullable `podman_rootless` separately from `podman_ok`;
the Hub attributes mismatches only by GitHub's `runner_name` and the job's
`rootless-podman` label. It inspects at most ten completed runs per repository
(one run-list request plus up to ten job-assignment requests per poll). Unknown
is reported as unknown; no runner is inferred from labels alone.

Runner 28 currently carries `rootless-podman` in GitHub; runner 34 remains on
`devgate-podman` for rootful-socket jobs. Persist the distinct label in the
owner-managed registration configuration at the next reconfiguration. Owner:
CI runner maintainer; review by 2027-01-03. No overall CI green is claimed:
run `53223598153` failed Specs, DevGate, and Secret Scan although this
protected-store job passed.

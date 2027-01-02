# podman-runner-capability Delta

## ADDED Requirements

### Requirement: Runner heartbeats report measured rootless Podman capability <!-- id: runner-podman-rootless-01 -->

A Linux runner heartbeat that can invoke Podman SHALL report the measured
boolean from `podman info --format '{{.Host.Security.Rootless}}'` separately
from `podman_ok`. An older spoke that omits the field SHALL mean unmeasured,
not false; a present null SHALL mean the probe is unavailable. Windows spokes
may report null because they do not provide Podman. The Hub SHALL NOT infer
rootless capability from Podman availability or runner labels.

#### Scenario: The host uses rootless Podman
- **WHEN** Podman info succeeds and reports rootless true
- **THEN** the heartbeat records `podman_rootless: true` independently of `podman_ok`

#### Scenario: The host exposes rootful Podman
- **WHEN** Podman info succeeds and reports rootless false
- **THEN** the heartbeat records `podman_rootless: false`

#### Scenario: The probe is unavailable or the spoke is older
- **WHEN** Podman info cannot be queried, the runner is Windows, or the spoke predates this field
- **THEN** the Hub preserves absence/null as unmeasured and never fabricates a boolean

### Requirement: The Hub identifies recent rootless-Podman job capability mismatches <!-- id: runner-podman-rootless-02 -->

For the ten most recent completed workflow runs per registered repository, the
Hub SHALL inspect assignments carrying `rootless-podman`. It SHALL compare the
named enrolled runner's measured `podman_rootless` value; false or unknown
produces a capability-mismatch alert. The Hub SHALL NOT change GitHub scheduling
or runner labels.

When GitHub omits `runner_name`, job data is unreadable, or the API is
unavailable, the Hub SHALL NOT guess which runner executed the job.

#### Scenario: A rootless job ran on a rootful runner
- **WHEN** a recent completed job has the `rootless-podman` label and its named runner reports `podman_rootless: false`
- **THEN** the Hub alerts with the run id, runner name and measured mismatch

#### Scenario: A rootless job ran on a runner with unknown capability
- **WHEN** the job names a runner whose heartbeat omitted or could not measure `podman_rootless`
- **THEN** the Hub alerts that capability is unknown, not that the job definitely ran rootful

#### Scenario: Runner assignment is unavailable
- **WHEN** GitHub job data omits `runner_name` or cannot be read
- **THEN** the Hub makes no runner attribution and emits no fabricated mismatch

#### Scenario: The named runner is not enrolled
- **WHEN** a job names a runner absent from the Hub's enrolled-runner records
- **THEN** the Hub does not infer that runner's capability from labels or another host

#### Scenario: The recent-run scan is bounded
- **WHEN** the Hub polls a registered repository for rootless-Podman mismatches
- **THEN** it inspects at most the ten most recent completed runs, using one run-list request and at most ten job-assignment requests

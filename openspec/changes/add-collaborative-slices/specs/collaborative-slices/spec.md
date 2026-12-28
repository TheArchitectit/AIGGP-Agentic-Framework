# collaborative-slices

## ADDED Requirements

### Requirement: work scope is declared, never inferred
<!-- id: collab-scope-01 -->
Setup SHALL accept only an explicit `devgate.collaboration/v1` manifest whose
packages declare parent slices, disjoint partitions, canonical requirement
bindings, task identities and dependencies, and SHALL refuse duplicate
canonical owners, dependency cycles, unknown task references and unsafe paths
instead of deriving independence from headings, marker order or checkbox
state.

#### Scenario: two partitions name the same requirement
- **WHEN** the manifest assigns one canonical requirement to two partitions
- **THEN** setup fails and names the duplicate owner, and nothing is published

#### Scenario: a task reference is spelled wrong
- **WHEN** a partition lists a task ID the package does not define
- **THEN** setup fails naming the unknown reference

### Requirement: checking out claims a partition and opens a work branch
<!-- id: collab-claim-01 -->
Checkout SHALL atomically validate eligibility, reserve one `PT-nnnn`
partition, record the claim handle only in the checkout's Git metadata
directory, and create a `work/` branch from the claim's fetched metadata
revision; eligibility SHALL honor disposition, parent state, dependencies and
literal blockers.

#### Scenario: a second writer checks out a held partition
- **WHEN** a partition is already claimed, in review or blocked
- **THEN** checkout fails and reports the current holder and state

#### Scenario: a dependency is not accepted
- **WHEN** a partition depends on a partition that is not accepted
- **THEN** checkout refuses and names what the partition waits on

### Requirement: status shows who holds what and what blocks work
<!-- id: collab-status-01 -->
The discovery and status commands SHALL report claimable partitions, holders,
jobs, states, UTC last-activity timestamps, parent slices, blockers and
work sessions, SHALL emit structured JSON by default for agents and `--human`
boards on request, and SHALL treat missing published metadata as an explicit
error rather than an empty successful candidate list.

#### Scenario: an agent asks what is claimable
- **WHEN** an agent runs `next` before choosing work
- **THEN** the result lists only eligible partitions with their parent,
  requirements, task IDs, dependencies and blockers

#### Scenario: the partition metadata was never published
- **WHEN** status runs before setup output is committed
- **THEN** the command fails naming the missing metadata

### Requirement: check-in submits an exact revision and never accepts it
<!-- id: collab-checkin-01 -->
Check-in SHALL require a clean `work/` branch and a matching local claim
handle, push that branch without force, verify the remote ref, and submit the
exact `HEAD` commit for review with `merged` false; it SHALL NOT merge,
accept or approve the work.

#### Scenario: the writer checks in
- **WHEN** check-in succeeds
- **THEN** the returned state is `in_review` with the submitted SHA and a
  verified remote ref, and no acceptance is recorded

#### Scenario: the remote moved after the push
- **WHEN** the pushed ref does not resolve to the submitted revision
- **THEN** check-in fails and submits nothing

### Requirement: acceptance is independent and pinned to the submitted revision
<!-- id: collab-review-01 -->
Acceptance SHALL pin the exact submitted commit rather than the reviewer's
current revision, SHALL refuse a holder or a child worker of the same claim as
reviewer for its partition or its parent integration, and SHALL require every
accepted child commit to be an ancestor of the parent integration commit.

#### Scenario: a reviewer accepts with a different HEAD
- **WHEN** the accept command runs while the reviewer's checkout has moved on
- **THEN** acceptance records the previously submitted SHA, never the new one

#### Scenario: the parent integrates without one accepted partition
- **WHEN** a parent integration commit omits an accepted partition commit
- **THEN** acceptance of the parent is refused and the missing partition is
  named

### Requirement: unfinished claims are returned with a reason and history is append-only
<!-- id: collab-release-01 -->
Release and block SHALL record a non-empty reason and return the claim to the
pool without deleting branches or uncommitted work, and every lifecycle event
SHALL append to the protected ledger branch; no command shall rewrite or
force-push ledger history.

#### Scenario: a holder abandons a claim
- **WHEN** a holder releases a partition with a reason
- **THEN** the partition becomes claimable again and the reason is retained
  on the recorded event

#### Scenario: a ledger push race is detected
- **WHEN** the remote ledger ref advances before the push lands
- **THEN** the operation reports the race and status must be re-read rather
  than history rewritten

### Requirement: agent and subagent work sessions trace child work separately
<!-- id: collab-sessions-01 -->
A partition holder SHALL be able to record named work sessions with worker
labels, assigned task IDs, UTC checkpoints, heartbeats and completed or
abandoned exact revisions under the parent claim; a session check-in SHALL
NOT claim a partition, merge, or accept work, and a parent SHALL close active
sessions and integrate completed child commits before its own check-in.

#### Scenario: a subagent checks in finished child work
- **WHEN** a session checks in with a completed commit and evidence
- **THEN** the trace records the exact revision and the parent must integrate
  it before the parent's own check-in

#### Scenario: a session ends unfinished
- **WHEN** a session is abandoned with a reason
- **THEN** the trace records the reason and the abandoned revision is not
  required in the parent integration

States stay WIRED until an independent audit seals the evidence (task 4.1);
the named tests run in CI.

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `collab-scope-01` | **WIRED** | `scripts/collaborative_slices_setup.py` | `tests/test_collaborative_slices_setup.py` |
| `collab-claim-01` | **WIRED** | `scripts/collaboration_claim.sh`, `scripts/slice_partitions.py` | `tests/test_collaborative_slices_protocol.py` |
| `collab-status-01` | **WIRED** | `scripts/collaboration_view.py`, `scripts/collaboration.py` | `tests/test_collaboration_workflow.py` |
| `collab-checkin-01` | **WIRED** | `scripts/collaboration.py` | `tests/test_collaboration_workflow.py` |
| `collab-review-01` | **WIRED** | `scripts/slice_partition_store.py`, `scripts/slice_partition_replay.py` | `tests/test_collaborative_slices_protocol.py` |
| `collab-release-01` | **WIRED** | `scripts/slice_ledger.py`, `scripts/slice_partitions.py` | `tests/test_collaborative_slices_protocol.py` |
| `collab-sessions-01` | **WIRED** | `scripts/slice_sessions.py`, `scripts/slice_session_state.py` | `tests/test_collaboration_workflow.py` |

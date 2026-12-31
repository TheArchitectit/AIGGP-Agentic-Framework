# collaborative-slices

## ADDED Requirements

### Requirement: work is done when its revision is on the integration line
<!-- id: collab-done-01 -->
A body of agent-written work SHALL be reported complete only when its exact
revision is on the integration line. Every other state SHALL be an open defect
carrying its route (the partition, claim and sessions that will land it) and its
owner. A preservation ref, a stash, an abandoned tip or a note arguing that work
cannot land is not an end state, and a record without a measured defect (a
failing gate, a compile failure, a refused merge) SHALL not close a body.

#### Scenario: a session ends with unlanded commits
- **WHEN** a worker session ends and its commits are not on the integration line
- **THEN** the board carries an open-defect row naming the route and owner, and
  no report of that body says done

#### Scenario: a note argues the work is unlandable
- **WHEN** a record claims a body cannot land because no partition covers it
- **THEN** the workflow requires the registration route instead, and the body
  stays an open defect until it lands; the note is not an endpoint

### Requirement: every body of work has a claim home by registration
<!-- id: collab-register-01 -->
Setup SHALL expose a registration operation that publishes a follow-up partition
— registry and partitions rows with canonical requirement bindings, task
identities and dependencies — when a body of work's owning partition is already
accepted or otherwise closed. The operation SHALL validate its rows exactly as
first registration does (disjoint canonical owners, no dependency cycles, known
task references, safe paths) and SHALL write the rows through the normal commit
route. Check-in SHALL refuse a body whose claim does not cover its requirement.

#### Scenario: the owning partition is accepted and more work exists
- **WHEN** a body of work addresses a requirement whose partition is accepted
- **THEN** registration publishes a follow-up partition bound to that
  requirement, the body claims it, and the work lands through the claim route

#### Scenario: a registration row is hand-edited wrongly
- **WHEN** a follow-up row duplicates a canonical requirement owner, names an
  unknown task or closes a dependency cycle
- **THEN** setup fails naming the defect and publishes nothing

### Requirement: one board is the tracking truth for parallel work
<!-- id: collab-board-01 -->
Every body of work SHALL have exactly one board row carrying its body identity,
its route (partition, claim and worker sessions), its state and, once landed,
its landing SHA and review-record path. The board SHALL be generated or updated
by the tooling from claim and session events. Handoff and narrative documents
SHALL point at the board and SHALL not serve as the tracking source.

#### Scenario: a dozen agents work in parallel
- **WHEN** many bodies are in flight under several claims
- **THEN** each body has its own board row and no body is tracked only in prose

#### Scenario: a body lands
- **WHEN** a body's revision reaches the integration line
- **THEN** its board row records the landing SHA and the independent review
  record path, and the row leaves the open-defect state

### Requirement: a claim hosts parallel worker sessions that land through one route
<!-- id: collab-sessions-02 -->
A live claim SHALL host any number of worker sessions in parallel, each with its
own generated work branch and assigned task identities. Session commits SHALL
reach the integration line only through the claim's check-in, independent review
and finish-work route; direct pushes of session work are refused. Completed
session revisions SHALL be contained in the landed revision before acceptance.

#### Scenario: two workers produce commits under one claim
- **WHEN** two sessions commit under the same claim
- **THEN** both are tracked on the board and both land through the claim's
  reviewed route, never by direct push

#### Scenario: a completed session is missing from the landed revision
- **WHEN** acceptance runs and a completed session's revision is not an ancestor
  of the accepted revision
- **THEN** acceptance is refused naming the missing session

### Requirement: the wrapped gate pair runs once at the frozen landing tip
<!-- id: collab-gates-01 -->
The wrapped pre-push gate pair SHALL run once, at the frozen landing tip, and its
result lines SHALL be quoted at that exact revision. A run at any other revision
supports no landing claim; re-running a battery per session or per draft is not
evidence. Where a gate is honestly `NOT_RUN`, its named blocker SHALL travel with
the quoted lines.

#### Scenario: the landing tip carries several commits
- **WHEN** N commits land at once
- **THEN** the quoted wrapped lines name the landing tip's SHA and no earlier
  revision is cited as the landing evidence

#### Scenario: a gate cannot run at the landing tip
- **WHEN** a wrapped gate lacks its tooling or input
- **THEN** the run records `NOT_RUN` with the named blocker beside the quoted
  lines, and no gate is silently dropped

### Requirement: work is re-cut at the landing tree before merge
<!-- id: collab-recut-01 -->
Body content older than the integration line SHALL be re-cut or rebased at the
landing tree before merge, and every re-anchored hunk SHALL be recorded in the
body's board row or review record. A merge that would place a release tag off the
first-parent line SHALL be refused by the release gate, and the body SHALL be
rebased instead.

#### Scenario: a patch applies only at an older revision
- **WHEN** a recorded patch fails its apply check at the current integration line
- **THEN** it is re-cut at the landing tree, the re-anchors are recorded, and
  only then does it merge

#### Scenario: a merge would move a release tag to a second parent
- **WHEN** a merge-first landing would take the release tag off the first-parent
  line
- **THEN** the release gate refuses and the body is rebased onto the integration
  line

### Requirement: work is pushed before any check runs
<!-- id: collab-push-01 -->
A check run SHALL run only on a commit that already exists on a remote branch.
The work order is: commit and push, record `NOT_RUN` for each check not yet
run, run the checks on that pushed commit, then commit and push the measured
result. A result measured on local-only work is not evidence and the work can
be lost with the checkout.

#### Scenario: a check runs on uncommitted work
- **WHEN** a check sequence is started while the checkout has local changes
- **THEN** the gate refuses before any check runs and names the local change

#### Scenario: a commit exists only locally
- **WHEN** a branch has a commit its remote does not have, or the checked-out
  commit is on no remote branch
- **THEN** the gate refuses and names the branch or commit, and the work is
  pushed before the sequence is re-run

#### Scenario: the order is followed
- **WHEN** a change is committed and pushed, its pending checks recorded as
  `NOT_RUN`, and the checks then run on that pushed commit
- **THEN** the measured result is committed and pushed against that revision,
  and each `NOT_RUN` row is replaced by the measured result

### Requirement: retired tips stay clonable before any ref is deleted
<!-- id: collab-recover-01 -->
Before any branch or ref is deleted, its tip SHALL be recorded under a durable
namespace (for example `preserve/<topic>`) so every agent can clone it, and the
tip SHA SHALL be cited in the body's board row or review record. A body
reachable only by a raw object name SHALL be an open defect until it is reffed
or landed.

#### Scenario: an unlanded branch is retired
- **WHEN** a branch is closed without landing
- **THEN** its tip is reffed under the durable namespace and cited before the
  branch ref is deleted

#### Scenario: a tip exists only as an unreachable object
- **WHEN** a body's content is reachable only by a raw SHA
- **THEN** the recovery check reports it as an open defect until the body is
  reffed or lands

### Requirement: no body of work is discarded on assertion
<!-- id: collab-discard-01 -->
Supersession of agent-written work SHALL be decided by measured evidence (the
capability exists on the integration line in evolved form, quoted by path and
revision) and by independent review, not by assertion. Unique code, tests and
records SHALL be extracted and merged even when their surrounding line is
superseded. Where a supersession verdict is later re-verified and refuted, the
body SHALL reopen as an open defect and land.

#### Scenario: a supersession verdict is re-checked
- **WHEN** an independent review re-measures a discard verdict and finds unique
  content
- **THEN** the unique content is extracted onto the landing route and the
  verdict's record is corrected with the measurements

#### Scenario: a discard is proposed without measurements
- **WHEN** a body is proposed for discard without quoted paths and revisions
- **THEN** the review refuses the discard and the body stays an open defect

# Collaborative slices and agent work sessions

DevGate can coordinate concurrent writers on existing OpenSpec work without
making the writers share a checkout. Parent `SL-nnnn` slices are integration
gates. Distinct `PT-nnnn` partitions within a parent can be held concurrently
when their declared requirements, tasks and explicit blockers are eligible.

**Scope is declared, not guessed.** Setup never decides independence from task
headings, marker order or a fixed number of checkboxes. Canonical requirement
IDs are `change:requirement-id`; stable task IDs are `TK-nnnn`.

This is a Git-backed coordination and audit protocol, not an organization-wide
authorization system. It does not execute manifests, spawn or stop LLMs/agents,
load models, enforce an engine backend or control hardware.

## Install and initialize

First install the complete DevGate checkout as described in the README quick
start, at `.devgate` in each consumer checkout. This also applies to each
child-agent checkout. Keep that tooling checkout out of the consumer's commits.
The collaboration helpers require Git, Python 3 and Bash.

Clone with full history: replay rejects a shallow clone. The examples use
`origin` and `main`, and the high-level checkout starts a work branch from
`origin/main`. The low-level protocol supports other configured refs explicitly;
it must not be mistaken for the fixed high-level origin/main workflow.

```bash
# From your consumer repository root:
python3 .devgate/scripts/collaborative_slices_setup.py \
  path/to/manifest.json --root "$PWD"

# The default above is a dry run. Only after reviewing it:
python3 .devgate/scripts/collaborative_slices_setup.py \
  path/to/manifest.json --root "$PWD" --write
```

`--write` creates a **new** `openspec/slices/` directory. It refuses to replace
an existing directory and stages the directory before publishing it locally.
Set up a fresh staging root rather than overwriting an existing registry.
On repeated source changes, review and commit the intended metadata changes;
do not delete an existing protected ledger to make validation pass.

Keep and commit the source manifest, or the corresponding OpenSpec task/spec
sources, at the published scope revision. Generated task summaries and hashes
are not a complete agent handoff. An agent must read the referenced task text
and spec content in its own checkout.

Publish the generated metadata and any required source references on `main`.
The consuming repository then performs the one explicit initialization:

```bash
git add openspec/slices
git commit -m "Declare collaborative slice scopes"
git push origin main
python3 .devgate/scripts/slice_partitions.py init
```

Initialization creates the remote claim ref `refs/claims/ledger` only after
partition metadata exists. It never overwrites an existing ledger and verifies
the pushed ref. Preserve that protected ref: existing parent events, evidence,
baselines and dependencies remain in `events/`; new PT events use
`partitions/`. Boards are derived files, not authority to edit history.

The ledger is an ordinary Git ref, not a branch, whose protection and
read/write access are configured by the repository owner. Protect the ref
namespace against force pushes and rewrites. Read operations fetch current
refs. Write operations append a commit, use a normal push and verify the new
remote revision. No command in this feature force-pushes or creates a forge
issue or pull request.

A repository that already ran a `slice-ledger` branch migrates by pointing the
claim ref at the branch tip (`git update-ref refs/claims/ledger
refs/heads/slice-ledger`) and pushing it; replay reads the same history, and
the branch can then be deleted without losing claim state.

## Manifest reference

Start with [`templates/collaborative-slices/manifest.example.json`](../templates/collaborative-slices/manifest.example.json).
The schema is `devgate.collaboration/v1`; unknown fields are errors. Input is
data only and is never executed.

| Field | Contract |
|---|---|
| `packages` | Nonempty ordered list. Allocation is deterministic in manifest order. |
| `change` | Unique package identity. A canonical requirement is `change:requirement-id`. |
| `alias` | Unique parent alias. Dependencies name aliases, not arbitrary titles. |
| `integration` | Integration branch, default `main`. The high-level helper starts from `origin/main`; use explicit low-level flags for a different workflow. |
| `disposition` | `active`, `planning-only`, `documentation-workstream`, `labeled-history` or `record-only`. Only active, unblocked parents offer executable partitions. |
| `depends_on` | Parent package aliases, forming an acyclic graph. PT dependencies use partition titles within their package. |
| `partitions` | Nonempty list of author-partitioned scopes. Titles are unique within a package. |
| `requirements` | Optional list for task-only partitions. Each item has safe `id`, optional `title`, contained `spec_path` and nonempty unique `task_refs`. Canonical owners must be unique. |
| `spec_path` | A repository-relative POSIX path to a regular file beneath the project root. Absolute paths, traversal and symlink escapes are refused. The whole file is hashed. |
| `task_refs` | Raw task IDs anywhere in the same package, not just the requirement's own PT. A cross-PT reference creates an explicit derived PT dependency. |
| `tasks` | One or more `{id, text}` objects with optional `section` and boolean `checked`. Raw IDs are unique within a package; the generator allocates global TK IDs and hashes UTF-8 task text. |
| `blocked_on` | Literal blocker names, not partition aliases or titles. These block eligibility and remain distinct from advisory depends_on route metadata. |

Cycles, duplicate canonical owners, duplicate or unknown task references,
unsafe file paths and malformed types are errors. No contradictory blockers or
scope mappings are silently rewritten. `checked` is a source snapshot; session
check-in does not tick task boxes or prove that their acceptance criteria ran.

Setup emits `registry.jsonl`, `partitions.jsonl`, `dispositions.jsonl`,
`task-map.jsonl`, all named by `id`, plus `requirement-tasks.jsonl`,
`requirement-map.md` and `slice-scope.md`. Markdown views are generated views,
not acceptance records.

## Agent and human command surface

Use one entry point from an initialized consumer checkout:

```bash
python3 .devgate/scripts/collaboration.py COMMAND [options]
```

Success and failure use JSON by default. Add `--human` **before** `next` or
`status` for IDs/boards. Important fields are `schema`, `ok`, `operation`, the
operation payload, and on failure `exit_code` and `message`. An `ok` result
concerns the requested protocol operation, not product quality or acceptance.

### Discover and observe

```bash
python3 .devgate/scripts/collaboration.py next
python3 .devgate/scripts/collaboration.py status
python3 .devgate/scripts/collaboration.py status PT-0001
python3 .devgate/scripts/collaboration.py --human status
```

`next` returns a `claimable` array with PT, parent, requirements, task IDs,
dependencies and blockers. `status` contains `slices` and `partitions` maps.
A PT observation includes `state`, `holder`, `job`, `since`, `last`,
`claimable`, `waiting_on`, current claim-scope identity and `sessions`.
Timestamps are UTC audit fields; heartbeat freshness is not a quality result.
Missing metadata is an explicit error, not an empty successful candidate list.

These are observations, not reservations. Re-read status before choosing work
or retrying. A claim is what reserves a partition.

### Check out and check in a partition

```bash
python3 .devgate/scripts/collaboration.py checkout PT-0001 \
  --agent writer-one --job example-task
```

Checkout atomically validates eligibility, reserves the PT and creates a
generated `work/<UTC date>-pt-0001-<claim handle>` branch from the claim's
fetched metadata revision. Branch names are generated, never chosen: a
caller-supplied `--slug` is refused, and an `SL-nnnn` parent id is not
claimable because slice state is derived from its partitions. Checkout writes
the claim handle only to that checkout's Git metadata directory. Find the handle
path with `git rev-parse --git-path slice-claims/PT-0001`. The accompanying
`.env` contains `PARTITION_ID`, `SLICE_ID` and `SLICE_CLAIM`; no script exports
variables into your shell. Do not commit claim files or share a checkout
between concurrent sessions.

Each PT claim binds a full metadata commit (`scope_commit`) and a digest
(`scope_sha256`) of its partition, task, requirement/spec bindings and
dispositions. An unrelated commit does not invalidate it; a change to that
scope requires release and revalidation. Claims are not device or execution
authorization.

Work in that branch, commit intended files, then check in:

```bash
python3 .devgate/scripts/collaboration.py check-in PT-0001 \
  --agent writer-one --evidence evidence/example-review.md
```

Check-in requires a clean `work/` branch and a matching local claim handle. It
pushes that exact branch without force, verifies its remote ref, and submits
its exact `HEAD` commit. It returns `state: in_review`, `merged: false` and
`pushed_ref_verified: true`. It **does not merge, accept or approve the work**.

For a long claim, `heartbeat PT-0001 --agent writer-one` records liveness.
`release PT-0001 --agent writer-one --reason "reason"` returns a claim or
blocked claim to the pool. It does not delete the branch or uncommitted work.
An in-review claim is first rejected by the independent reviewer, then the
holder can correct and resubmit it or release it with a reason. A blocked
claim retains its recorded reason separately from metadata blockers. A claim
is a 24-hour lease, not ownership: another session may release it after 24
hours without activity, and the lead may release another holder's claim
before that threshold only with `release --override --reason`, which records
the override, reason and agent in the ledger. Active delegated work sessions
still block release, and no override authorizes device, model or driver work.
`depends_on` is route metadata, not a claim gate: a proposed partition is
claimable even when another partition or slice is unfinished, so independent
work can run in parallel. Unknown dependencies are still metadata findings,
and an explicit `blocked_on` hold still prevents a claim.

Review and integrate the source using the repository's normal controls before
recording acceptance. The submitted commit must be reachable from the
configured integration branch; acceptance does not merge it for you. Use a
history-preserving merge/fast-forward rather than squash/rebase substitution
if the exact submitted SHA is your review subject.

```bash
python3 .devgate/scripts/collaboration.py accept PT-0001 \
  --agent independent-reviewer --note evidence/example-review.md
```

Acceptance uses the previously submitted SHA, never the reviewer's current
`HEAD`. An optional explicit `--commit` must equal that SHA. `--note` names an
evidence file already present in that commit; acceptance records the review
actor but does not create or sign that file. File presence alone is not proof
of meaningful tests or genuine review. A holder or a child worker from the same
claim cannot accept their own PT. Repository owners must also enforce actual
reviewer independence, not merely different audit labels. Use `reject --reason`
instead when the reviewer requests changes.

After all required PTs are accepted the parent slice's derived state becomes
accepted on the same commit; a parent is never claimed and has no integration
branch of its own. Every accepted PT commit must be an ancestor of the
integration branch, and the reviewer of each PT must be independent of its
holders and workers. Slice-level events under `events/<SL>.jsonl` are
archived history: they stay readable for replay and are never extended.

Finally, request the replay gates at the actual revision:

```bash
python3 .devgate/scripts/slice_ledger.py check
python3 .devgate/scripts/slice_partitions.py check
```

## Separate section: agents and subagents checking work in and out

A parent agent can hold a PT while subagents check out smaller work units
inside it. **Work-session check-in is not PT check-in.** It records child
progress; it neither claims another partition nor merges or accepts work.
Each child needs its own checkout and local DevGate installation, and must be
told its assigned task content explicitly; TK assignments are not inferred
file-ownership guarantees.

After claiming the PT, the holder starts a named work session:

```bash
python3 .devgate/scripts/collaboration.py session-checkout PT-0001 \
  --holder writer-one --worker subagent-one --tasks TK-0001
```

The returned `session.session_id` is `WRK-<12 hex>` and `session.claim` is the
parent claim. A worker label identifies an agent/subagent invocation for audit,
for example `subagent-one`, not a vendor, host or machine. Default tasks are the
whole parent PT scope; name a smaller subset explicitly when delegating one
part. Assignment alone does not prove task/file independence.

In the child's **separate** checkout, record checkpoints using the returned
session and parent claim:

```bash
python3 .devgate/scripts/collaboration.py session-checkpoint PT-0001 \
  --holder writer-one --worker subagent-one --session WRK-0123456789ab \
  --claim PARENT_CLAIM --summary "Completed the assigned parser fixture"
```

Use the real returned `WRK-...` and claim values, not the illustration above.
At handoff, record the completed child revision:

```bash
python3 .devgate/scripts/collaboration.py session-check-in PT-0001 \
  --holder writer-one --worker subagent-one --session WRK-0123456789ab \
  --claim PARENT_CLAIM --summary "Assigned parser fixture committed" \
  --commit HEAD --evidence evidence/child-fixture.md --push
```

The optional `--push` publishes and verifies the child's current `work/`
branch. Without `--push`, only the local revision-trace event is recorded; the
parent still needs an authorized way to obtain that revision. An added evidence
path must exist at the named commit. A session heartbeat records liveness;
a checkpoint records a meaningful milestone rather than pretending it is test
acceptance. `agent-checkout`, `agent-status`, `agent-checkpoint`,
`agent-heartbeat`, `agent-check-in` and `agent-release` are aliases of the
corresponding `session-` commands.

```bash
python3 .devgate/scripts/collaboration.py session-status PT-0001 \
  --worker subagent-one
```

Status distinguishes active, completed and abandoned sessions, their worker,
parent agent, assigned TK IDs, UTC timestamps, summary, evidence and exact
completed commit. Abandon an unfinished session explicitly:

```bash
python3 .devgate/scripts/collaboration.py session-release PT-0001 \
  --holder writer-one --worker subagent-one --session WRK-0123456789ab \
  --claim PARENT_CLAIM --reason "Superseded before integration"
```

The parent closes all active sessions before checking in its PT. Completed
child commits of that claim must be ancestors of the PT's submitted revision.
The tool checks this on submit, accept and replay. It does not merge child
revisions automatically; the parent integrates and reviews them through the
child's authorized branch/object-sharing workflow. Abandoned child revisions
need not be included. Releasing the PT means abandoning that unaccepted claim
and its possible integration, not retroactively erasing its child trace.

A child worker may not accept the PT, nor may any PT holder or child worker
accept its parent integration. This is in addition to, not a replacement for,
host-level agent lifecycle controls and independent repository review.

## Agent checklist and safety boundaries

1. Read status and the actual task/spec scope in your own full-history
   checkout. Run `next`; do not manufacture a partition or assume its
   requirements from nearby headings.
2. Check out once, and preserve your local claim handle. Do not share a
   checkout with another session.
3. Keep actor/job/worker labels truthful and free of private infrastructure
   details. Do not add credentials or local notes to summaries or evidence.
4. For delegated work, record a separate session, delegate explicit task
   content, and have the child check it in or abandon it with a reason.
5. Integrate completed child revisions, push and check in the actual PT commit.
   Review it independently and merge it using the consumer's authorized
   process; then accept that exact commit.
6. Integrate the parent only after every PT is accepted, and obtain an
   independent parent review. Both command checks and replay enforce the
   revision and reviewer constraints.
7. After any failed write, re-read status. A remote may have advanced after a
   push or ref verification; do not blindly retry or force-push. Reconcile the
   actual accepted/submitted state rather than deleting or rewriting history.

Audit labels and timestamps are coordination evidence, not cryptographic
identities, trusted clocks, license to execute work, or a security kernel.
Trace events and file paths do not prove tests meaningful or an agent's prose
true. Independent reviewers still inspect the actual source and evidence.

## Retiring and recovering a work branch

Run `bash scripts/retire-work.sh work/<branch> <full-sha>` for a landed
tip. For an unlanded tip, supply `--abandon` to preserve it under
`preserve/`, or `--preserve <namespace>` to choose the archive namespace.
Origin must support atomic pushes. The archive branch and a
`retirement-review/` branch are published in the same transaction that removes
the reviewed work ref. The receipt commit has the exact tip as its parent and records its source,
archive ref, integration revision and disposition in its message. After a
fresh clone, read it with `git show -s --format=%B origin/retirement-review/<tip>/<attempt>`.

In a full checkout, run `python3 scripts/check-work-branches.py --recover`
to inspect unreachable commits in the local object database. Supply one or
more full commit IDs after `--recover` to check specific known bodies. A
candidate is retained when a published branch or tag contains it. A candidate
outside every advertised branch and tag is an open defect. An empty candidate
inventory reports `NOT_RUN`.

# Scoped writer queue — integration CI

## Queue behavior test

[Measured] Candidate `86c545e72577b21886d0e0c1c832ec9bea78d539` adds two
behavioral checks to `tests/test_publish_trigger.py` for `collab-queue-01`.
Command: `python3 -m pytest -q tests/test_publish_trigger.py` — **11 passed**.
The positive test reads the actual workflow concurrency block and verifies manual
dispatch uses a `github.sha` + `inputs.publish` group, branch pushes use
`github.ref`, and manual dispatch is not cancelled. Three negative controls
mutate the actual workflow text and assert each mutation violates that contract.

The marker-backed proof ledger reports `collab-queue-01: PROVEN` through
`tests/test_publish_trigger.py`. At the regenerated branch head the general
proof gate reports 8 unproven `collaborative-slices/*` requirements: the queue
row is closed by this test; the remaining board, discard, done, gates, push,
recut, register and sessions requirements remain red and owned by their
existing packages. This focused change does not waive or claim to resolve
those implementation gaps. Full main CI at the integration candidate remains
separately NOT_RUN pending push and execution.

## Existing release / CI context

| Check | State | Blocker | Owner | Revisit |
| --- | --- | --- | --- | --- |
| Main CI at `13db5d65` | FAIL | Specs proof gate, DevGate completion-audit/regeneration/self-gate, and evaluator image smoke on rootful runner (historical run `53214308110`) | Collaborative-slices + framework + CI runner owners | 2027-01-03 |
| Release Coverage at `13db5d65` | FAIL | Main HEAD newer than latest annotated release v1.11.2 | Framework release owner | 2027-01-03 |

[Measured] CI run `53214308110` at main SHA `13db5d65` initially routed the
protected-store smoke to `ucs03-ci03-podman` (runner 34), where it failed with
`euid=0`, `CONTAINER_HOST_set=True`, `rootless_result='false'`. Infra inspection
confirmed runner 34 uses the rootful host socket and runner 28
(`ucs03-devgate-podman`) is rootless. On 2027-01-02, runner 28 received the
`rootless-podman` label; runner 34 kept only `devgate-podman`, and the workflow
selector was changed to `rootless-podman`.

[Unverified] A prior note cited CI run `53226389041` as passing the
protected-store smoke on runner 28, but the run is not independently resolvable
from the available GitHub API (`404`), and no recorded job-label list or full
SHA supports an assertion that this execution used the dedicated
`rootless-podman` selector. Do not count this as proof of selector routing or
live smoke closure. The measurable smoke failure at `53214308110` remains the
last independently resolvable **failure**. The later run `53223598153` is a
measured protected-store PASS on runner 28 under the old shared
`devgate-podman` job label; it predates the dedicated selector and is not proof
of selector routing. Runner 28 currently has the `rootless-podman` label;
persistence on re-registration remains owned by the CI runner maintainer
(review 2027-01-03).

[Changed] `tests/protected_store_smoke.py` now emits safe diagnostics on a
rootless failure: effective uid, executable basename, environment-presence
booleans, rootless result and exit code; Podman stderr is redacted.
`tests/test_protected_store_smoke.py` checks diagnostics and secret redaction.
The unit test is distinct from the measured runner pass. Main CI dispatch `53236387373` and `53235884619` both point to pre-diagnostic
SHA `13db5d65`; the latter is an Open-item-gates workflow, not the full CI, and
did not execute the protected-store smoke. They cannot adjudicate the
follow-up diagnostics. A full CI run at a commit containing `e802e183` or its
path-redaction follow-up remains NOT_RUN until the evaluator-image job actually
executes.

## Hub capability observation (work in progress, 2027-01-02)

[Measured] Runner 34 and runner 28 had different Podman capabilities despite
sharing a GitHub job label. Hub enrollment stored only `podman_ok` (availability),
not the separately measured rootless capability. The proposed Hub extension adds
a nullable rootless heartbeat field and alerts only when GitHub supplies the
actual runner name for a `rootless-podman` job. Focused Hub tests are in progress;
this work is not yet audited or deployed, and it does not alter GitHub scheduling.

## Review follow-ups (open, framework maintainers)

- Validate the submitted integration base against authoritative remote history. Exercise a rename of a pre-existing out-of-scope file and concurrent writers sharing only a generated output.
- Test workflow concurrency expressions directly. A work-branch push does not trigger framework CI, so its coexistence with a dispatch is not a cancellation test.
- Distinguish path collisions and missing legacy branch receipts in refusal messages. Check worktree discovery support before publishing main on older Git versions.

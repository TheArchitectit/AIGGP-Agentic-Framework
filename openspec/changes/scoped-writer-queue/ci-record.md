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
| Main CI at `76f7894513576ab745473497bb3641f589ec2658` | FAIL | OpenSpec proof gate: nine collaborative-slices rows; DevGate completion audit/regeneration/self-gate also red | Collaborative-slices + framework owners | 2027-01-02 |
| Release Coverage at 76f78945 | FAIL | Main HEAD newer than latest annotated release v1.11.2 | Framework release owner | 2027-01-02 |

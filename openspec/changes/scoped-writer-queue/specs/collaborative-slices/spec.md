## ADDED Requirements

### Requirement: A declared path set bounds a writer
<!-- id: collab-paths-01 -->
A partition MAY list exclusive files or directory prefixes as `write_paths` and explicitly shared outputs as `shared_paths`. A declared scope SHALL exclude other paths on submission and acceptance. Concurrent writers SHALL NOT share an exclusive path. Absent declarations retain legacy operation.

#### Scenario: A rename crosses scope
- **WHEN** a writer moves an undeclared file into an allowed directory
- **THEN** the deletion outside the scope prevents submission

#### Scenario: A generated output is shared
- **WHEN** both partitions name the same shared output and their exclusive roots are disjoint
- **THEN** that output alone does not block the second claim

### Requirement: Finish respects linked checkouts
<!-- id: collab-linked-01 -->
Finishing a reviewed tip SHALL preserve the contents, index and branch of a different worktree holding main. Archive and receipt requirements still apply.

#### Scenario: A dirty primary checkout holds main
- **WHEN** the writer finishes from a clean linked checkout
- **THEN** the remote advances and retirement completes without touching the primary checkout

### Requirement: Manual verification survives later pushes
<!-- id: collab-queue-01 -->
The framework CI workflow SHALL separate manual verification by revision and publish intent from automatic branch runs.

#### Scenario: New push during a manual verification
- **WHEN** a newer commit is pushed to the same branch
- **THEN** it cannot cancel the existing manual job through the concurrency group

#### Verification

`tests/test_publish_trigger.py::test_manual_dispatch_concurrency_is_revision_and_intent_scoped` and
`tests/test_publish_trigger.py::test_manual_dispatch_concurrency_negative_controls` exercise the workflow reader against the actual CI declaration and three changed workflow copies. Run: `python3 -m pytest -q tests/test_publish_trigger.py` (11 passed at candidate `86c545e72577b21886d0e0c1c832ec9bea78d539`).

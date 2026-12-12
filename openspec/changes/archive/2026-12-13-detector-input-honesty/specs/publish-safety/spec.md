# publish-safety Specification

## ADDED Requirements

### Requirement: A fix_commit is verified by reachability
<!-- id: rel-fixcommit-02 -->
Fix_commit verification SHALL test REACHABILITY from the repository's refs,
not object presence. Absence in a shallow checkout SHALL be reported as
unverifiable, never as evidence about the commit. An unverifiable row SHALL
fail in the repository that owns it, and SHALL be NOT_RUN (exit 3, naming the
row, sha and owner) in a consumer checkout that cannot re-base it — never a
verified claim, never a green pass.

#### Scenario: a rebase orphaned a bundled row
- **WHEN** a bundled row cites a commit that exists as an object but that no ref
  carries
- **THEN** the owner's checkout fails naming the row and the re-base remedy, and
  a consumer reports NOT_RUN for that row

#### Scenario: a shallow checkout
- **WHEN** the checkout's history is bounded and the commit is simply not there
- **THEN** the finding says the checkout cannot verify it, not that the commit
  does not exist

#### Scenario: a verified row
- **WHEN** the commit is reachable from a ref
- **THEN** the gate reports no finding for that row

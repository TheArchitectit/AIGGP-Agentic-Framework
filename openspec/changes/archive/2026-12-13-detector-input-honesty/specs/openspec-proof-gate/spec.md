# openspec-proof-gate Specification

## ADDED Requirements

### Requirement: The acceptance claim is re-derivable
<!-- id: rule-proof-08 -->
The sealed acceptance claim SHALL record the entries it bound (id, path,
sha256) and the commands a later auditor re-runs. A check mode SHALL re-resolve
them without writing: exit 0 only when every binding still matches and the
manifest still digests to the anchored entries, exit 1 on drift, exit 3 when no
seal exists. The claim SHALL keep its honest scope label and SHALL NOT read as
verifying the behavior.

#### Scenario: the seal is re-derived
- **WHEN** an auditor runs the claim's own recorded check command
- **THEN** it reports the bindings as still resolving, and says that this is
  re-derivability, not the behavior claim

#### Scenario: an artifact drifted after the seal
- **WHEN** a bound artifact's bytes change
- **THEN** the check fails naming the file and the sha256 drift

#### Scenario: no seal exists
- **WHEN** there is no acceptance claim in the tree
- **THEN** the check reports NOT_RUN and exits 3, never 0

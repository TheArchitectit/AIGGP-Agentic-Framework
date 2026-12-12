# openspec-proof-gate Specification

Status: CLOSED (4 of 4 requirements terminal 2026-12-10; ledger rows opened `7652c6d2`, landed per row in openspec/state-ledger.jsonl).

<!-- The Status count is as of the 2026-12-10 closure (the spec-state gate
     freezes the Status line at closure: editing it changes every
     requirement's state signature and demands a ledger row per requirement —
     rows express cell transitions, which a count-only rewrite cannot carry).
     The requirement set grew the same day: rule-proof-05..06 landed with
     their own closure cells and ledger rows in the truth-binding wave — the
     Requirement Closure table below is the current truth. -->

## Purpose
Bind every openspec requirement to the coded work that implements it: requirement id -> source file(s) -> sha256, verified at the current tree by a hard gate that refuses green without a digest-bound proof. The proof and the coverage read one discovery scan, so they can never disagree about what covers a requirement.

## Requirements

### Requirement: Every requirement binds to its coded work
<!-- id: rule-proof-01 -->

Every openspec requirement id SHALL be bound to the source file(s) carrying
its `spec:` marker and to those files' sha256, recorded in a proof ledger
built from the same discovery scan the traceability gate uses. A requirement
whose binding cannot be resolved is not proven.

#### Scenario: the marker's file resolves and hashes
- WHEN a requirement's `spec:` marker sits in a scanned source file
- THEN the ledger binds the requirement id to that file and its sha256

#### Scenario: one discovery serves both consumers
- WHEN the traceability gate and the proof gate read the tree
- THEN both resolve the requirement ids from the same discovery scan

### Requirement: The check re-resolves and re-hashes the current tree
<!-- id: rule-proof-02 -->

The check SHALL re-resolve the markers and re-hash the source files at the
current tree. A requirement without a proof, a recorded hash that drifted
from the current bytes, a current requirement missing from the ledger, or a
ledger entry whose requirement left the tree SHALL fail the hard gate.

#### Scenario: hash drift is caught
- WHEN a proven source file's bytes change after the ledger was built
- THEN the check fails with the drift named

#### Scenario: a new requirement without a ledger entry fails
- WHEN a requirement appears that the ledger has never recorded
- THEN the check fails as not-in-ledger

### Requirement: The proof surface is digest-bound
<!-- id: rule-proof-03 -->

A document-side implementation SHALL be proven by a gap-manifest
implementation entry that binds its bytes (path + sha256). An entry without a
digest binding is not a proof; a circular entry — the requirement's own spec
or the gate's own records — is not a proof; a recorded absence is a gap
record, never a proof.

#### Scenario: a sha-less entry fails
- WHEN an implementation entry names a path but no sha256
- THEN the requirement is not proven and the gate fails

#### Scenario: a circular entry fails
- WHEN an implementation entry cites the requirement's own spec
- THEN the gate rejects it as a circular proof

#### Scenario: a recorded absence fails the check
- WHEN a gap entry records an absence with a named reason
- THEN the gap audit reports it as absent and the check does not accept it
  as a proof

### Requirement: An empty scan is never green
<!-- id: rule-proof-04 -->

The gate SHALL refuse green when the scan finds nothing — no spec files and
no requirement ids — an empty scan is a failure, never a green pass. The
gap-feature audit SHALL report every gap-analysis feature as implemented
(hash matches) or explicitly absent (a named reason); a feature that is
neither SHALL fail.

#### Scenario: the empty tree fails
- WHEN the tree carries no spec files and no requirement ids
- THEN the check and the gap audit exit nonzero

#### Scenario: an unrecorded feature fails the audit
- WHEN a gap feature has neither an implementation entry nor a recorded absence
- THEN the gap audit fails naming the feature

### Requirement: The artifact names the requirement
<!-- id: rule-proof-05 -->

A gap-manifest implementation entry SHALL cite an artifact whose content
references the requirement id — the document-side marker. A citation whose
artifact never names the requirement is a bare claim and SHALL NOT prove.

#### Scenario: the artifact names the requirement
- WHEN the cited artifact's text contains the requirement id
- THEN the entry's citation is content-bound

#### Scenario: an artifact that never names the requirement fails
- WHEN the cited artifact's text omits the requirement id
- THEN the requirement is not proven and the gate fails

### Requirement: The manifest's entries carry an independent acceptance
<!-- id: rule-proof-06 -->

The gap manifest SHALL carry an acceptance claim: a sealed claim in the
verification claim format, at state VERIFIED with an independent
verification record, bound to a digest of the entries. The claim is the
audit role's truth check — the writer SHALL NOT self-certify it.

#### Scenario: the acceptance holds
- WHEN the claim binds the current entries digest and records the independent verification
- THEN the entries' citations are accepted

#### Scenario: the acceptance is missing or self-certified
- WHEN the manifest carries no claim, or the claim is verified without an independent record
- THEN every entry's proof is void and the gate fails

#### Scenario: the acceptance is stale
- WHEN the entries changed after the claim was verified
- THEN the gate refuses until a fresh claim is sealed

### Requirement: The acceptance claim states the bindings it verified
<!-- id: rule-proof-07 -->
The gap-manifest acceptance claim SHALL state the binding facts the seal
re-resolved: each entry's cited artifact exists, its sha256 matches, the
artifact names the requirement id, and no citation is circular. It SHALL NOT
claim the entries are "realized" or that a proof gate ran green, because the
seal neither checks behavior nor runs that gate. It SHALL record its proximate
invoker (`sealed_by`) and that its independence is process-enforced, not
mechanic.

#### Scenario: the regeneration seals the claim
- **WHEN** `regenerate_openspec.py` runs the acceptance seal
- **THEN** the claim records `sealed_by=regenerate_openspec.py`, states that the bindings were verified, and does not assert a gate run it did not perform

#### Scenario: a writer labels itself the verifier
- **WHEN** the seal is invoked with the actor's own role as the verifier
- **THEN** it refuses to seal, and the refusal names the independence requirement

#### Scenario: the procedure records the residual
- **WHEN** the regeneration seals the acceptance inside the writer's session
- **THEN** the agent procedure records that an independent audit role, a different session that re-runs the gates and reads the artifacts, is what makes the claim an acceptance rather than a signature

#### Scenario: the claim is read as proof of behavior
- **WHEN** a reader takes a VERIFIED acceptance claim as evidence that the requirement's behavior exists
- **THEN** the procedure's residual paragraph and the claim's own observation say otherwise: the behavior proof is the completion audit and the named tests, not the seal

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

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `rule-proof-01` (Every requirement binds to its coded work) | **EXERCISED** | `scripts/openspec-proof-negative-control.sh`, `scripts/openspec_proof_gate.py` | `tests/test_coherence_image_identity.py`, `tests/test_openspec_proof_gate.py`, `tests/test_run_tests_runner.mjs`, `tests/test_scanner_root_anchor.mjs` |
| `rule-proof-02` (The check re-resolves and re-hashes the current tree) | **EXERCISED** | `scripts/openspec-proof-negative-control.sh`, `scripts/openspec_proof_gate.py` | `tests/test_openspec_proof_gate.py` |
| `rule-proof-03` (The proof surface is digest-bound) | **EXERCISED** | `scripts/openspec-proof-negative-control.sh`, `scripts/openspec_proof_gate.py` | `tests/test_openspec_proof_gate.py` |
| `rule-proof-04` (An empty scan is never green) | **EXERCISED** | `scripts/openspec_proof_gate.py` | `tests/test_openspec_proof_gate.py`, `tests/test_release_pipeline_qualification.py`, `tests/test_repo_isolation_qualification.py`, `tests/test_schema_health_exitcodes.py` |
| `rule-proof-05` (The artifact names the requirement) | **EXERCISED** | `scripts/openspec_proof_gate.py` | `tests/test_openspec_proof_gate.py` |
| `rule-proof-06` (The manifest's entries carry an independent acceptance) | **EXERCISED** | `scripts/openspec_proof_gate.py`, `scripts/seal-gap-acceptance.py` | `tests/test_openspec_proof_gate.py` |
| `rule-proof-07` (The acceptance claim states the bindings it verified) | **EXERCISED** | `scripts/seal-gap-acceptance.py`, `docs/OPEN-SPEC-WORK-PROCEDURE.md` | `tests/test_acceptance_seal_claim.py` |
| `rule-proof-08` (The acceptance claim is re-derivable) | **EXERCISED** | `scripts/seal-gap-acceptance.py`, `scripts/regenerate_openspec.py` | `tests/test_detector_honesty.py` |

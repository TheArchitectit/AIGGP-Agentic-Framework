# adapters-and-loops Specification

## Purpose
Ingesting findings from outside tools and deciding what an agent loop may claim: identity is preserved through ingestion, and a loop cannot promote its own prior output as a verdict.

## Requirements

### Requirement: identity-preserving ingestion
<!-- id: adapter-01 -->

External tool results SHALL be ingested with tool identity, version, and raw output reference. They SHALL NOT be re-issued as AIGGP-originated findings.

#### Scenario: adapter output

Given an ingested external scanner result, when evidence is queried, then it SHALL show the original tool identity and version.

### Requirement: agent-loop verdict contract
<!-- id: adapter-02 -->

Coding-agent loops SHALL consume promote/halt verdicts through the AIGGP-02 contract, keyed to subject digests. Loop-produced changes SHALL re-enter as unverified subjects.

#### Scenario: loop self-certification attempt

Given a loop presenting its own prior output as verified input, when evaluated, then it SHALL be treated as a new unverified change.

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `adapter-01` (identity-preserving ingestion) | **EXERCISED** | `hub/adapters.py` | `fleet-manager/tests/test_adapters_qualification_v1.py`, `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_lifecycle_v1.py`, `fleet-manager/tests/test_operations_qualification_v1.py` |
| `adapter-02` (agent-loop verdict contract) | **EXERCISED** | `hub/adapters.py` | `fleet-manager/tests/test_adapters_qualification_v1.py`, `fleet-manager/tests/test_adapters_v1.py`, `fleet-manager/tests/test_lifecycle_v1.py`, `fleet-manager/tests/test_operations_qualification_v1.py` |

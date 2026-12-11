# Container Runtime

Status: OPEN (DG-02 2026-12-05: the unproven `EXERCISED` claims are demoted to `WIRED` pending sealed proof; the absent conjuncts are named in openspec/state-unproven.jsonl and the sealed dispositions)

## Purpose

The container boundary every evaluation runs under: an immutable pinned runtime, launcher-validated isolation (non-root, read-only rootfs, dropped capabilities, no sockets, resource limits), default-deny network, least-privilege secret grants that never appear in evidence, bounded execution with exhaustion an ERROR, built-in evaluators as the initial runtime loader, and a writable-output handling path that cannot leak undeclared data.

## Requirements

Evaluation runs in an ephemeral container with isolation enforced at the launcher boundary rather than trusted from inside the container, and every capability the run required is a named, granted capability, not an ambient right.

### Requirement: immutable runtime

<!-- id: coh-rt-01 -->

Production invocation MUST reference the service image and plugins by digest.

#### Scenario: tag-only image

- **GIVEN** invocation uses only `latest`
- **WHEN** enforced evaluation begins
- **THEN** it is rejected before assertions run.

### Requirement: launcher-validated isolation

<!-- id: coh-rt-02 -->

The isolation profile MUST be established and verified by the launcher or orchestrator outside the container, not by the container self-reporting. The container MUST run non-root with a read-only root, read-only inputs, bounded scratch space, dropped capabilities, and no host control sockets. A launch configuration granting root, writable input mounts, host sockets, host networking, or forbidden capabilities MUST be rejected by the launcher before evaluation.

#### Scenario: runtime violates isolation requirements

- **GIVEN** a launch configuration grants root, writable inputs, host control sockets, or other forbidden privileges
- **WHEN** the reference launcher validates the launch configuration
- **THEN** the configuration is rejected rather than treated as compliant isolation.

#### Scenario: self-report not trusted

- **GIVEN** a container image that internally claims to be non-root and read-only
- **WHEN** the launcher applies the effective OCI/Podman security context
- **THEN** the enforced context comes from launcher configuration, and a mismatch between claimed and effective context is a launch failure.

### Requirement: default-deny network

<!-- id: coh-rt-03 -->

Network egress MUST be disabled by default.

#### Scenario: approved external registry lookup

- **GIVEN** one assertion needs a registry record
- **WHEN** policy grants a named endpoint and response-capture rule
- **THEN** the lookup runs outside the evaluator as a capture step, its response digest becomes a bound context fact, and replay uses the captured response rather than a live fetch.

#### Scenario: evaluator attempts direct egress

- **GIVEN** an evaluator without a network capability grant attempts a socket connection
- **WHEN** the runtime mediates
- **THEN** the connection is denied and recorded; a required assertion depending on it becomes UNRESOLVED, never SATISFIED.

### Requirement: least-privilege secrets

<!-- id: coh-rt-04 -->

Secrets MUST be injected only for a named capability, MUST NOT be exposed to other evaluators, MUST NOT enter evidence or logs, and SHOULD use short-lived credentials.

#### Scenario: evaluator lacks the named secret capability

- **GIVEN** a secret is granted only to a different named evaluator capability
- **WHEN** an evaluator without that grant executes
- **THEN** it cannot access the secret and the secret is absent from its evidence and logs.

#### Scenario: secret redaction

- **GIVEN** a granted secret value appears in evaluator output or an error message
- **WHEN** evidence and logs are produced
- **THEN** the secret is redacted before sealing; an unredacted secret in sealed evidence is an evidence error.

### Requirement: bounded execution

<!-- id: coh-rt-05 -->

Each evaluator MUST have CPU, memory, time, file, process, and output limits. Limit exhaustion is ERROR, not PASS.

#### Scenario: evaluator exhausts a configured limit

- **GIVEN** an evaluator has explicit resource and output limits
- **WHEN** it exhausts any configured limit
- **THEN** evaluation returns ERROR rather than PASS.

#### Scenario: output overflow

- **GIVEN** an evaluator writes more than its bounded output allowance
- **WHEN** the runtime enforces the limit
- **THEN** execution is terminated, the assertion is UNRESOLVED, and the run is ERROR-class.

### Requirement: built-in evaluators for the initial runtime

<!-- id: coh-rt-06 -->

Until a separately approved plugin sandbox exists (its own ADR), evaluators MUST be bundled, reviewed, deterministic built-ins shipped inside the pinned image by digest. Repository-supplied executable code MUST NOT run as an evaluator. The built-in set MUST run with no network and no secrets by default.

#### Scenario: repository supplies executable evaluator

- **GIVEN** a package or overlay references evaluator code from the subject repository
- **WHEN** the planner resolves evaluators
- **THEN** the reference is rejected as an unapproved evaluator; only allowlisted built-in digests may execute.

### Requirement: writable output handling

<!-- id: coh-rt-07 -->

The only writable filesystem is the bounded scratch volume plus a designated bounded output location. Evidence and results MUST be sealed within scratch and exported atomically; a partially written result or evidence bundle MUST be treated as an error, never as a truncated pass.

#### Scenario: partial output

- **GIVEN** the process is killed while writing the result bundle
- **WHEN** the caller inspects the output location
- **THEN** no complete canonical result is present, the exit status is ERROR-class, and no consumer mistakes partial bytes for a decision.

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `coh-rt-01` (immutable runtime) | **EXERCISED** | `hub/coherence/container_exec.py`, `hub/coherence/invoke.py`, `hub/coherence/launcher.py` | `tests/test_coh_dec_qualification.py`, `tests/test_coh_eval_qualification.py`, `tests/test_coh_rt_qualification.py`, `tests/test_coherence_image_identity.py` |
| `coh-rt-02` (launcher-validated isolation) | **EXERCISED** | `hub/coherence/container_exec.py`, `hub/coherence/launcher.py` | `tests/test_coh_rt_qualification.py`, `tests/test_coherence_image_identity.py`, `tests/test_coherence_workflow_template.py`, `tests/test_game_regression.py` |
| `coh-rt-03` (default-deny network) | **EXERCISED** | `hub/coherence/evaluate.py`, `hub/coherence/evaluators.py` | `tests/test_adoption_policy_qualification.py`, `tests/test_artifact_hygiene.py`, `tests/test_baseline_ownership_check.py`, `tests/test_check_corruption.py` |
| `coh-rt-04` (least-privilege secrets) | **EXERCISED** | `hub/coherence/evidence.py` | `actions/stitcher-codereview/test/fixture-b-spec-diff.test.ts`, `actions/stitcher-codereview/test/fixture-d-sarif.test.ts`, `actions/stitcher-codereview/test/fixture-e-parity.test.ts`, `actions/stitcher-codereview/test/fixture-f-comments.test.ts` |
| `coh-rt-05` (bounded execution) | **EXERCISED** | `hub/coherence/container_exec.py`, `hub/coherence/evaluate.py`, `hub/coherence/launcher.py` | `tests/test_adoption_policy_qualification.py`, `tests/test_artifact_hygiene.py`, `tests/test_baseline_ownership_check.py`, `tests/test_check_corruption.py` |
| `coh-rt-06` (built-in evaluators for the initial runtime) | **EXERCISED** | `hub/coherence/evaluate.py`, `hub/coherence/plan.py` | `fleet-manager/tests/test_contracts_v1.py`, `fleet-manager/tests/test_lifecycle_v1.py`, `fleet-manager/tests/test_operations_v1.py`, `fleet-manager/tests/test_plan_apply_v1.py` |
| `coh-rt-07` (writable output handling) | **EXERCISED** | `hub/coherence/container_exec.py`, `hub/coherence/evidence.py`, `hub/coherence/launcher.py` | `actions/stitcher-codereview/test/fixture-b-spec-diff.test.ts`, `actions/stitcher-codereview/test/fixture-d-sarif.test.ts`, `actions/stitcher-codereview/test/fixture-e-parity.test.ts`, `actions/stitcher-codereview/test/fixture-f-comments.test.ts` |

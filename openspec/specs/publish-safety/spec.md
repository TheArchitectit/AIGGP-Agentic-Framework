# Publish leg safety

Status: CLOSED (3 of 3 requirements terminal 2026-12-05; ledger rows opened `383eb4dc`, landed per row in openspec/state-ledger.jsonl).

## Purpose

Make the publish leg of the release pipeline idempotent and safe: exactly-once upload semantics and honest failure behavior.

## Requirements

The deploy pipeline orders every reversible step before the one immutable publish: clean tree, gates, version bump, commit, tag, push, tag-reached-remote verification, and artifact verification all precede publishing, so any failure aborts with nothing published.




### Requirement: Upload exactly once
<!-- id: rel-upload-01 -->
For every registry leg, a successful upload SHALL be attempted exactly once;
a failed upload SHALL abort the pipeline before any byte is published; the
pipeline's exit status SHALL be 0 only when the publish fully succeeded and
every post-publish step succeeded.

#### Scenario: successful PyPI publish
- **WHEN** `twine upload` succeeds
- **THEN** no second upload of the same artifact is attempted and the
  pipeline continues to the release step

#### Scenario: failed build
- **WHEN** the build step fails
- **THEN** no upload is attempted and the pipeline exits non-zero

### Requirement: No vacuous artifact verify
<!-- id: rel-artifact-01 -->
When a release-artifact contract file exists, it SHALL declare at least one
`must_contain` entry; otherwise the stage SHALL fail as a configuration
error. When no contract file exists, the stage SHALL print its documented
skip notice and continue.

#### Scenario: empty contract
- **WHEN** `.guardrails/release-artifact-contract.json` exists with an empty
  or missing `must_contain`
- **THEN** deploy.sh exits 1 naming the contract file as misconfigured

### Requirement: fix_commit verification
<!-- id: rel-fixcommit-01 -->
Any hex `fix_commit` of 7-40 characters SHALL be verified to exist in the
git history of the repository that owns the registry entry; documented
sentinel values are exempt.

#### Scenario: abbreviated SHA
- **WHEN** an entry's fix_commit is a valid 7-character abbreviation
- **THEN** the hygiene gate accepts it; a non-existent abbreviation errors

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `rel-upload-01` (Upload exactly once) | **EXERCISED** | `scripts/deploy.sh`, `scripts/publish_pypi.sh` | `fleet-manager/tests/test_contracts_v1.py`, `fleet-manager/tests/test_plan_apply_v1.py`, `fleet-manager/tests/test_plan_capacity_controls_v1.py`, `tests/test_coherence_image_identity.py` |
| `rel-artifact-01` (No vacuous artifact verify) | **EXERCISED** | `scripts/deploy.sh` | `fleet-manager/tests/test_plan_apply_v1.py`, `fleet-manager/tests/test_plan_capacity_controls_v1.py`, `tests/test_gitlab_forge_deployment.py`, `tests/test_hub_deployment_qualification.py` |
| `rel-fixcommit-01` (fix_commit verification) | **EXERCISED** | `scripts/failure_registry_check.py` | `tests/test_failure_registry_check.py`, `tests/test_fixcommit_verification_qualification.py`, `tests/test_log_failure.py`, `tests/test_python_root_anchor.py` |

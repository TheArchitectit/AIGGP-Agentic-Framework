## ADDED Requirements

### Requirement: Protected smoke packages a self-contained evaluator
<!-- id: scan-corruption-reviewed-smoke-01 -->

The protected-store smoke SHALL package its reporting and scope dependencies explicitly, run the isolated evaluator from the synthetic subject, and provide an empty subject allowlist without copying real policy files or changing protected input checks.

#### Scenario: Strict and clean controls run from the packaged payload

- **WHEN** the packaged CLI scans a synthetic substitution and a separate clean addition in ordinary mode
- **THEN** it reports the substitution as blocking with exit 1 and the addition as clean with exit 0, each with a nonzero subject count
- **AND** the diagnostic allowlist exists with no entries

#### Scenario: Protected smoke runs in a disposable namespace

- **WHEN** the rootless smoke runs with no host mounts, networking disabled and verified empty policy tmpfs mounts
- **THEN** only the exact synthetic protected grant yields a visible advisory, revocation restores blocking, and writable or symlinked catalogs and missing bindings remain errors

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `scan-corruption-reviewed-smoke-01` | **WIRED** | `tests/protected_store_smoke.py` | `tests/test_protected_store_smoke.py` |

# gate-execution-contract Specification

## ADDED Requirements

### Requirement: An audit finding names every offending path
<!-- id: audit-impl-04 -->
The completion audit SHALL name every offending path in a finding, not a
truncated prefix. A closure cell whose verification names several files that
collect tests but do not cite the requirement SHALL produce one finding that
names all of them, so a reader can tell the whole binding from the part. The
same SHALL hold for the finding that reports a named verification collecting
no tests.

#### Scenario: a cell names four uncited carriers
- **WHEN** a requirement's Verification cell names four files that collect tests and none cites the requirement
- **THEN** the UNCITED-BINDING finding names all four paths

#### Scenario: a cell names several empty carriers
- **WHEN** a requirement's Verification cell names several files that collect no tests
- **THEN** the TEST-MISSING finding names all of them

### Requirement: Test collection is cached per file
<!-- id: audit-impl-05 -->
The completion audit SHALL collect a verification file's tests at most once
per run, keyed by the resolved file path, so the same carrier named by many
requirements does not spawn a collection per requirement. The cached count
SHALL be the count the collection produced for that file: a missing file
SHALL still be reported as uncollected, and a second, different file SHALL be
collected on its own.

#### Scenario: two requirements name the same carrier
- **WHEN** two requirements name one verification file and the audit evaluates both
- **THEN** the file is collected once and both requirements read the same count

#### Scenario: the cached file does not exist
- **WHEN** a named verification path does not exist
- **THEN** the audit reports it as uncollected, and the cache does not turn it into a positive count

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `audit-impl-04` (An audit finding names every offending path) | **EXERCISED** | `scripts/implementation_audit.py` | `tests/test_audit_binding_honesty.py` |
| `audit-impl-05` (Test collection is cached per file) | **EXERCISED** | `scripts/implementation_audit.py` | `tests/test_audit_binding_honesty.py` |

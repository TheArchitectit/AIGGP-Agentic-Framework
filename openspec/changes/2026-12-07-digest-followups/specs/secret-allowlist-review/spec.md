# Secret allowlist review

## Purpose

Make a suppression in .guardrails/secret-allowlist.json visible when it has not been verified recently.

## ADDED Requirements

### Requirement: Allowlist entries carry a verification date and are reported when overdue
<!-- id: allowlist-review-01 -->
Each allowlist entry SHALL have a verification date, taken from `reviewed` or from the leading ISO date of `recorded`. The review script SHALL report entries older than the review window and SHALL exit non-zero on an undatable entry, and on an overdue entry when asked to fail.

#### Scenario: Overdue entry is reported
- **WHEN** an entry was last verified more than the window ago
- **THEN** the script names its rule, path and index, never a value
- **AND** exits 1 under --fail-on-overdue

#### Scenario: Undatable entry is refused
- **WHEN** an entry has no reviewed date and no dated recorded field
- **THEN** the script exits 2

## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `allowlist-review-01` (Allowlist entries carry a verification date and are reported) | **EXERCISED** | `scripts/secret_allowlist_review.py` | `tests/test_secret_allowlist_review.py` |

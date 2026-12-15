## ADDED Requirements

### Requirement: Rehearse one observed synthetic substitution
<!-- id: scan-review-plan-01 -->
The offline planner SHALL accept only a reserved fixture subject, canonical checkout at the requested head, and a single exact substitution with matching ordered blobs in a real committed range. It SHALL NOT provision authority or change the default gate.

#### Scenario: A simulated exact decision
- **WHEN** a matching synthetic decision is rehearsed on a disposable checkout
- **THEN** the ordinary scan fails and the protected test seam reports a visible advisory

#### Scenario: Unrelated authority or finding
- **WHEN** checkout, subject, commits, approver, raw catalog digest, finding identity or cardinality differs
- **THEN** the planner refuses to return a binding

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `scan-review-plan-01` | **WIRED** | `scripts/review_controller.py` | `tests/test_review_controller.py` |

### Requirement: Bound the synthetic run lifetime
<!-- id: scan-review-plan-02 -->
The planner SHALL reject nonpositive or over-900-second requests and expired decisions. The run expiry SHALL not exceed the decision or catalog grant expiry.

#### Scenario: Short-lived decision or revocation
- **WHEN** a grant expires earlier than requested or the catalog changes after planning
- **THEN** the earlier expiry applies and the evaluator refuses any changed catalog

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `scan-review-plan-02` | **WIRED** | `scripts/review_controller.py` | `tests/test_review_controller.py` |

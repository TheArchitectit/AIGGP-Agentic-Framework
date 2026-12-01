# Tasks

## 1. Contract

- [x] 1.1 Add the exact historical disposition requirements and scenarios
  (`scan-history-01`, `scan-history-02`).
- [x] 1.2 Record the distinction between legacy rule-plus-path coverage and
  exact history coverage in the design.

## 2. Implementation

- [x] 2.1 Validate history records fail closed before gitleaks runs.
- [x] 2.2 Match history records by rule, path, full commit SHA and exact line;
  preserve the twelve-character public report contract.
- [x] 2.3 Keep stale accounting on the same shared matcher and retain legacy
  semantics without scanner-rule or path-class exclusions.

## 3. Tests and evidence

- [x] 3.1 Add focused positive, mismatch, prefix-collision, mixed-stale,
  malformed, duplicate and redaction controls.
- [x] 3.2 Run the pinned gitleaks 8.30.1 full-history and pushed-range scans;
  record the 42/42 immutable-source classification without values.
- [x] 3.3 Independently review the matcher and all 42 historical matches. Reintroduce a reviewed synthetic file in a disposable checkout and confirm the working-tree and new-commit scans both fail. See the [independent replay](evidence.md#independent-replay).

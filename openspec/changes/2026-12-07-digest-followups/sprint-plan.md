# Sprint plan — digest follow-ups

One bounded slice: the secret allowlist review window (NEXT-744).

## Roles

- Writer: scripts/secret-allowlist-review.py and tests/test_secret_allowlist_review.py only.
- Independent auditor: reruns the six tests and confirms a mutation of the window check turns one red.
- Lead: confirms same-commit CI before the tracker row is flipped.

## S1 — script and tests

- Date every allowlist entry from `reviewed` or the leading date of `recorded`.
- Report overdue entries and refuse undatable ones; exit codes 0, 1, 2.

## S2 — deferred

- Schedule the review as a CI job (workflow change, not done).
- NEXT-233 evaluator revocation waits on the owner (decision of 2026-09-26 stands until changed).

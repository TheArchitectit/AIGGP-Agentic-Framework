# Digest follow-ups (hit list), AIGGP-Agentic-Framework, 2026-12-07

Source: repo-developement digests/backlog/BACKLOG.md (4a0f5c4), items mapped to Project N54.
Assumption A1: backlog ids are not edited; closure is recorded here and in the tracker Sheet.

| Item | Disposition | Evidence |
|---|---|---|
| NEXT-744 | DONE | scripts/secret-allowlist-review.py dates every allowlist entry (reviewed, else the leading date of recorded), reports overdue entries past a 90 day window and fails on an undatable entry. tests/test_secret_allowlist_review.py has 6 cases; a mutation of the window check turns one red. All 230 current entries are datable and inside the window. CI wiring as a scheduled job is not added. |
| NEXT-233 | CONFLICT, needs owner | acceptance.md records the owner decision of 2026-09-26: evaluator revocation is scoped to the pinned-image lifecycle (re-pin), and no control-plane revocation record is built. The item asks for revocation plus a refusal test, which reverses that decision. Not implemented. |
| NEXT-553 | HOST-ONLY | Confirming that a credential was rotated needs the credential owner. |
| NEXT-460, 466, 481, 490, 506, 513, 519, 560, 586, 592 | HOST-ONLY | Local-only branches on the user001 hosts. |

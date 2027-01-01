# Keep changes inside the declared partition

## Why
A claim binds requirements but not the paths the writer changes. A second checkout owning main can interrupt retirement after publication. A push can cancel a manual verification of a different revision.

## What Changes
Add optional path ownership to the partition manifest, enforce it in existing claim and submission transactions, and keep manual verification separate from push concurrency. Finish a linked checkout without switching someone else's branch. No extra gate suite, hardware policy or change to the protected ledger format.

## Impact
Collaborative slice setup, command line, landing helper and framework CI. Unscoped consumers retain their existing claims.

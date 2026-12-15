## Decision

A historical path is a coordinate in a pinned Git tree, not a link to the current checkout. On archive, retain its rule, original path, full source SHA and positive line set. Check the source object and redacted scanner coordinates before restoring any previously reviewed location. Do not copy a path-wide permission back to the original tree. Treat archive locations separately.

## Verification and rollback

Exercise the real gate with isolated scanner input, including an archived pathname at the same SHA. Reconcile the unchanged full scan separately. Reject path aliases: they could cover a later occurrence. Revert only the data correction if review finds a mismatch; keep the gate blocking instead of widening coverage.

## Path validation
The old-path regression FAIL-eb8a3629 protects current, path-wide entries. Encode new historic coordinates as `source_path` only on history records, and normalize them before the existing canonical-path, duplicate and exact-match checks. Never relax the regression signature. Reject a history coordinate on a current entry or alongside a second path. Existing historical `path` entries remain valid. The new records require a scanner supporting this form; older validators refuse a missing path.

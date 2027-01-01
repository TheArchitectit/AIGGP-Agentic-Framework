# Scoped writer queue

Set `write_paths` on a partition in the setup manifest to opt in. Example: `"write_paths": ["src/cache/", "tests/cache.rs"], "shared_paths": ["CHECKSUMS.sha256"]`. Names are literal, repository-relative POSIX paths. A trailing slash includes descendants. No globs. Shared/shared overlaps are permitted, not exclusive/shared. Unlisted partitions retain legacy behavior and do not reserve paths. Include generated files and evidence explicitly. Apply changes before claiming; the existing scope digest covers both lists.

The claim transaction checks competing writer scopes on every ledger retry. A blocked or submitted partition retains its reservation. Check-in compares the local generated branch receipt before pushing. The protocol compares the submitted tree with the fetched integration revision, not every intermediate commit. Both sides of moves count. Acceptance reuses that revision even after main advances. This protects collaboration through the protocol, not arbitrary raw Git pushes. It does not authorize two writers to share a checkout.

A manual CI run uses the revision and publish flag in a separate group. A newer push cannot cancel it. GitHub may still coalesce pending jobs in the same group. Do not redispatch when the exact SHA already has a matching run. This is queue isolation, not a fleet-wide scheduler.

On finish, if another checkout holds main, leave it untouched. Retire through the same archive and receipt helper as a single checkout. The owner of the other checkout can fast-forward when clean.

# Monitor template design

The shared implementation is `scripts/not_run_monitor.py`, not a second parser in CI. GitHub checks out a reviewed framework revision under `.devgate` and downloads the current run's `gate-fleet` artifact separately under `fleet`. Standalone dispatch has no producer job, so it reads the selected ref's `gate-fleet.tsv` instead. Rotate checkout and download actions by resolving official release tags to commit objects and checking the recorded SHA and version together.

GitLab requires a producer job named `gate-fleet` that publishes the report at the project root or a configured subpath. The consumer supplies the framework commit through the existing `DEVGATE_SHA` bootstrap. It may set `NOT_RUN_REPORT`, `NOT_RUN_REQUIRE_OWNER` and `NOT_RUN_REQUIRE_EXPIRY`; the policy switches accept only `true` or `false`.

Both jobs canonicalize report paths and reject paths outside their report root. The shell never evaluates input text as commands. A missing report, a violation or no evaluated skips remains nonzero. Hermetic tests run the shell and CLI, not remote artifact transfer, job scheduling or runner provisioning.

Rollback should revert the templates and inventory together; removing only the mirror would restore the original inventory failure.

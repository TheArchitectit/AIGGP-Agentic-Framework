# Tasks

## 1. The gate-script contract

- [x] Publish `gate-script-01` (every gate is a scripts/ entry reporting
      through the uniform report) as an ADDED requirement of the
      `gate-execution-contract` capability.
- [x] Promote the 28 inline gate instances to `scripts/lane/*.sh` (the
      bodies byte-for-byte; the verdicts wrapped in subshells so an inner
      `exit` still reaches the report; the interpolations moved to `env:`).
- [x] Harden the report coupling: the enforcement never depends on the
      reporter (the graceful-degradation note instead of a verdict
      overwrite — the fixture suite's 15 failures were the reporter's exit
      code replacing the gate's).
- [x] Archive the change and merge the delta; update the capability's
      closure table, the plan rows, and the ledger rows with the sealed
      evidence bundles.

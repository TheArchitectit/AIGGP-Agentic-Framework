# Tasks

## Contract and implementation boundary

- [x] 1.1 Review `sweep-01` through `sweep-04` against the current hub,
  transport, installation-reach producer, and existing secret/spec report stages.
- [x] 1.2 Implement PRIMARY/SECONDARY/UNKNOWN classification from status and
  headers; keep the optional primary-only identity-selection alternative out of
  the wait-only implementation.
- [x] 1.3 Implement header-driven bounded backoff and credential-free atomic
  progress after every repository, including failure; cover durable not-before,
  restart, and declaration-change invalidation.
- [x] 1.4 Add declared/reached/scanned accounting, outside-reach naming, and
  exit 4 for incomplete coverage; preserve findings as exit 1 only after complete coverage.

## Evidence and review

- [x] 2.1 Run synthetic transport, fake-clock, checkpoint, six-entry incomplete
  feed, resume, and complete-with-findings tests; record live hub, App, fleet,
  credential, and publication paths as `NOT_RUN`. See
  [synthetic evidence](synthetic-evidence.md).
- [ ] 2.2 Collect native candidate CI and exact-SHA companion App readback using
  the established owner process, without enabling image publication.
- [x] 2.3 Have an independent auditor replay the fixture matrix and inspect the
  diff, state transitions, and negative controls without relying on writer
  reasoning.
- [ ] 2.4 Lead reconciles the audit and records unresolved live-environment
  claims explicitly; no requirement is promoted from synthetic evidence alone.

## Closeout

- [ ] 3.1 Run strict OpenSpec validation, traceability, index check, and the
  applicable DevGate gates at the reviewed head.
- [x] 3.2 Update the public README and generated index; keep private paths,
  credentials, internal aliases, and row-level fleet data out of the package.
- [ ] 3.3 Archive only after task completion and accepted evidence bundles are
  available; preserve `NOT_RUN` for unexecuted live adapters.

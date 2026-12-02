# Sprint plan — bounded sweep hardening

This plan follows the four-gate Write → Audit → Review → Commit process. The
implementation lane exercises the real hub paths with synthetic transport
responses and clocks; live fleet work is a separately authorized activity.

## Roles

- Writer: implement only the transport, sweep, reach, and report files named in
  the approved task slice.
- Collector: run synthetic fixtures and prepare machine-readable receipts;
  collect native CI/App readback only through the established owner process.
- Independent auditor: replay the candidate from a separate session, inspect
  negative controls and limits, and issue an explicit verdict.
- Lead: reconcile findings, rerun gates at the reviewed head, and decide what
  remains open.
- Accountable owners: hub operator owns live hub observations; fleet/report
  owners own existing report stages; release owner owns any later publication.
  Session-carrier work, if selected, follows the adapter assignments in
  [SPRINTS.md](../../SPRINTS.md#session-adapter-matrix).

## S1 — intake and design

- Confirm the four requirement IDs and map each to code, tests, and evidence.
- Treat current transport, hub, and fleet-report behavior as baseline inputs,
  not as proof of the new contract.
- Agree PRIMARY/SECONDARY/UNKNOWN classification, checkpoint schema,
  declared/reached/scanned vocabulary, exit 4/1 semantics, and public/private
  evidence boundary.

## S2 — synthetic implementation and collection

- Exercise rate-limit classification with fake headers and clocks; keep the
  wait-only implementation from rotating identity on secondary limits.
- Exercise header delay, bounded fallback, atomic credential-free progress,
  restart, failed repository persistence, and declaration-change invalidation.
- Exercise declared/reached/scanned accounting, outside-reach naming, the
  six-entry incomplete feed with exit 4, resumed complete coverage, and
  complete-with-findings exit 1.
- Record live hub, real fleet reports, credential paths, and publication as
  `NOT_RUN` in the evidence handoff.

## S3 — independent audit

- Auditor replays the synthetic matrix from the candidate tree and confirms no
  network, dispatch, credential, publication, or uncontrolled write side effect.
- Auditor checks that header delay and bounded fallback are demonstrated by a
  fake clock, not a timing-only assertion.
- Auditor verifies that partial reach cannot become fleet-clean and that
  outside/unfinished entries remain named.

## S4 — review and handoff

- Lead reconciles the writer and auditor results and reruns strict OpenSpec,
  traceability, index, and applicable DevGate checks.
- Native CI/App receipts, if collected, identify the exact head SHA, runner,
  workflow event, attempt, and companion check. They do not establish a live
  fleet sweep.
- Handoff includes requirement mapping, fixture matrix, receipt digests, audit
  verdict, explicit `NOT_RUN` items, and owner decisions. Archive only after
  all accepted evidence is durable.

## 1. Review prerequisites

- [ ] 1.1 Lead: reconcile the parent draft, assign owners and independent reviewers, and record decision expiry and fixture build identities.
- [ ] 1.2 Packet custodian: inventory synthetic inputs by digest and verify isolated clocks, counters, visible controls and disabled external transport.

## 2. Proposed offline exercises

- [ ] 2.1 Hub maintainer: exercise ci-001–006, concurrent duplicates, restart and failed atomic writes against a scoped verifier and replay store.
- [ ] 2.2 Hub and fleet leads: join both J05 copies and ci-013–017; compare original, replay, conflicting digest, wrong revision and authorized rerun.
- [ ] 2.3 CI integration owner: exercise ci-007–012 plus competing feeds, uncertain delivery and epoch turnover with a counting fake broker.
- [ ] 2.4 Quality owner: exercise ci-018–022, incomplete gate sets, expiry boundaries and missing skip metadata against an exact-attempt positive control.

## 3. Independent review

- [ ] 3.1 Auditor: rerun each pair, join receipts and counter snapshots through retry, verify canary coverage and report any missing observations.
- [ ] 3.2 Lead: resolve findings and determine whether further work is justified; keep unmeasured behaviors pending and separate design validation from behavioral acceptance.

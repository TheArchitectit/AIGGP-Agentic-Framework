# Delivery tasks

## 1. Tenant-local CI feed (`hub-msp-01`)
- [ ] Hub maintainer: The hub must bind each runner and collector to a verified tenant, project and environment and distinguish registrations, reporting hosts, available workers and completed jobs.
- [ ] Exercise the positive and denial scenarios with synthetic fixtures; retain the result, scope and exact revision.

## 2. One owner per upstream feed (`hub-msp-02`)
- [ ] CI integration owner: The hub must share a scoped feed lease and budget accounting with the tenant broker, never a signing key or global credential.
- [ ] Exercise the positive and denial scenarios with synthetic fixtures; retain the result, scope and exact revision.

## 3. Attributable CI outcomes (`hub-msp-03`)
- [ ] Quality owner: The hub must emit immutable tenant-scoped job and gate receipts including exact revision, producer, input count, result, evidence digest and blocker.
- [ ] Exercise the positive and denial scenarios with synthetic fixtures; retain the result, scope and exact revision.

## Release review
- [ ] Verify exact peer revisions, contracts, migrations, restore and rollback in an isolated lab.
- [ ] Independent audit: reconcile findings; retain command, timestamps, digests, expected and actual outcomes and owners for blocked checks.
- [ ] Obtain owner review before admitting draft IDs; publish only with real implementation bindings, closure rows, evidence and archive path updates.

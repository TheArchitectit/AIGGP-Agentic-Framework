# Offline CI evidence sprints

All behavior is **BEHAVIOR-PENDING**. Roles are proposed, not assigned. Entry requires a lead decision naming owners, independent reviewers, review expiry and compatible synthetic fixture builds. No live integration is in scope.

| Sprint | Accountable role | Status and blocker | Exit observation for independent review |
|---|---|---|---|
| 1 · hub-msp-04 | Hub maintainer | NOT_RUN — no scoped verifier and replay fixture | A local event advances once; revoked retry and tenant swap have no state effects or upstream calls. |
| 2 · hub-msp-05 | Hub ingestion lead with fleet lead | NOT_RUN — no joint process, registration and attempt simulator | After sprint 1, reproduce both J05 counter sets and reject slot conflicts across restart. |
| 3 · hub-msp-06 | CI integration owner | NOT_RUN — no shared budget and fenced lease simulator | Independently of sprint 2, observe one last-unit call, no cross-customer debit, no stale-owner publication or cooldown retry. |
| 4 · hub-msp-07 | Quality owner | NOT_RUN — no authenticated projection fixture | After sprints 1–3, replay expiry, skip, failure, unsupported, empty and missing coverage alongside a passing control. |

An independent session must inspect observed effects and re-run the named synthetic cases. The lead reconciles discrepancies and decides whether to advance or return the work. Missing measurements block advancement. No sprint outcome constitutes production authority or release acceptance.

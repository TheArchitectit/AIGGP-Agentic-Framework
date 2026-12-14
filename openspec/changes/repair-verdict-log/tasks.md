## 1. Verify
- [x] 1.1 Reproduce the invalid job context with actionlint.
- [x] 1.2 Check isolated files, late anonymous skips and full workflow ordering.
- [ ] 1.3 Independently review, record the fix SHA and check the upstream run.

Independent local review: actionlint and actual shell steps verified unique private paths, ordering, malformed and missing reports, multiword names and explicit no-skip notices. Eight strict CLI cases passed. Remote scheduling remains a separate check.

- [ ] Reproduce the five CI findings, verify each fixture and prove stale bytes and ordinary source still fail.

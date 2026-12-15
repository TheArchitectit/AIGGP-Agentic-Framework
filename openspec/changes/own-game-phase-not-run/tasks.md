## 1. Producer and regression
- [x] 1.1 Reproduce the anonymous fallback with a real `GATE_REPORT_LOG`.
- [x] 1.2 Add role and blocker to no-manifest diagnostics without changing the count or exit code.
- [x] 1.3 Run the strict owner CLI on the resulting row and an owner-stripped negative; check explicit missing paths still fail.

## 2. Acceptance
- [ ] 2.1 Independent auditor reruns the CLI cases and verifies the protected files are unchanged.
- [ ] 2.2 Lead reviews the integrated tree, regenerates shared bindings, records the fix SHA and checks hosted CI before archive.

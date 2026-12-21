# Tasks

- [x] 1.1 Inspect the four owner workflows and preserve App-pair fail-closed
  and repository-token parity behavior.
- [x] 1.2 Add canonical mode/tier/selection readback and remove fixed quota
  claims, retaining secret-fleet's `default-only` compatibility.
- [x] 1.3 Execute every resolver block in hermetic tests for App and fallback
  inputs; verify no synthetic token is printed.
- [x] 1.4 Record the isolated evidence and keep live fallback/fleet work
  `NOT_RUN`.
- [ ] 1.5 Independent audit and owner CI/App readback (lead-owned). **Audit half performed by an independent session 2026-12-20 at the 1.9.14 release head:** `tests/test_auth_selection_readback.py` passed 7/7 and the evidence's claims were read against the four workflows. **Remaining deliverable:** the owner CI/App readback (owner: AIGGP CI/App operator), which needs live App receipts and was not performed; `NOT_RUN` for the live half.

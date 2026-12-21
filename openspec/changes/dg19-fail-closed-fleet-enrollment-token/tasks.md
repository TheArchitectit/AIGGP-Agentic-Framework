# Tasks

## 1. Trace and repair the authentication boundary

- [x] 1.1 Inspect the two required configuration inputs, the exact pinned
  issuer transport, token selection, and reconciler handoff.
- [x] 1.2 Refuse missing configuration or an empty mint result before any
  enrollment call. Remove the fallback identity and duplicate token output.
- [x] 1.3 Verify the issuer's own transport against the existing file-handling
  requirement. Record any unresolved boundary in DG-05 and in this change.

## 2. Verify locally and record evidence

- [ ] 2.1 Exercise missing pair, empty token, and valid synthetic handoff
  cases through the actual workflow or process boundary. Verify that no raw
  values reach captured output or written artifacts. Workflow-authored shell
  cases are tested; issuer-owned token output/state files remain an open
  boundary and this task is not claimed complete.
- [x] 2.2 Verify the input and trigger contract, run the focused enrollment
  suite and pinned repository gates, and obtain independent review. **CLOSED by
  independent audit 2026-12-20 at the 1.9.14 release head:** the focused
  suites `tests/test_fleet_app_enroll_workflow.py` +
  `tests/test_fleet_app_enroll.py` passed 24/24; the input/trigger contract
  was read directly (pinned `actions/create-github-app-token`,
  `FLEET_APP_TOKEN` fed from the pinned action output, empty-mint refusal
  before the reconciler, no `github.token` fallback); and the pinned
  repository gates ran green at the audit head. Task 2.1 (issuer-owned
  output/state transport) remains open and is not claimed here.

## Local verification

See the [local verification evidence](local-token-handoff-verification.md) for the offline fixture scope and open acceptance.

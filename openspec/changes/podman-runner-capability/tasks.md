# Tasks

- [x] 1.1 Add presence-aware `podman_rootless` heartbeat storage and schema.
- [x] 1.2 Probe the actual Podman rootless field from the runner heartbeat without failing the heartbeat when unavailable.
- [x] 1.3 Add Hub capability mismatch policy using job `runner_name` plus `rootless-podman` job labels; never infer the runner from labels.
- [x] 1.4 Add tests for true/false/null/omitted capability reports and matching/missing runner assignment.
- [ ] 1.5 Independent audit of exact candidate; rerun focused and full CI.
- [ ] 1.6 Manual protected-store smoke on the rootless-labeled runner; record terminal result. Keep FAIL/NOT_RUN until this succeeds.
- [x] 1.7 Add `rootless-podman` to the live runner-28 label set and document it in infra-info.
- [ ] 1.8 Persist the label in the owner-managed runner registration/service configuration and verify it survives runner re-registration.

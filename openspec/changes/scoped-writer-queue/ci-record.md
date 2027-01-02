# Scoped writer queue — integration CI

[Inspected] 2027-01-01. Proposed revision `6fad1fe10f3f88e772ac55e3c467056f281587b0`. No change to the protected-store requirements.

| Check | State | Blocker | Owner | Revisit |
| --- | --- | --- | --- | --- |
| Main CI | NOT_RUN | Awaiting reviewed integration revision | Framework lead | 2027-01-02 |
| [Protected-store smoke](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125/job/164565344957) | FAIL | `protected-store smoke: FAIL - podman must be rootless` | Runner maintainer | 2027-01-02 |
| [Secret scan](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125/job/164565344674) | FAIL | `printf: write error: Broken pipe` and `gate-report: secret-scan FAIL`; root cause unverified | Scanner maintainer | 2027-01-02 |

[Measured] Interim snapshot of [branch CI 53143176125](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125) from the jobs API and the two completed job logs. At inspection the gate job was running; tests, specs, evaluator attacks and coverage were queued. Publication was skipped. No test-suite verdict was available. The 84 targeted tests of the development tree on a CPU runner are not a full CI verdict. Record terminal results and the main run separately by exact revision. Neither a cancellation nor a known failure is a pass.

## Protected-store smoke follow-up (2027-01-01)

[Measured] Main CI run `53214308110` at `13db5d65` routed the protected-store
smoke to `ucs03-ci03-podman` (runner 34). The step failed with `euid=0`,
`CONTAINER_HOST_set=True`, `rootless_result='false'`; the image build, schema
and identity steps were skipped. The sibling `ucs03-devgate-podman` runner (28)
is rootless, but both runners initially shared the same GitHub label. Read-only
host inspection confirmed runner 28's service account reports rootless=true,
and runner 34 uses the rootful host socket per
`infra-info/ci-fleet/ucs-ci03-runbook.md`.

[Measured] On 2027-01-02, the runner API showed both registered runners online.
The `rootless-podman` label was added to runner 28 using the supported
`PUT .../actions/runners/28/labels` API; runner 34 retains only the shared
`devgate-podman` label. The smoke job is routed to `rootless-podman` only, and a
workflow test guards that selector. Infra records that the label must persist
in runner registration configuration at the next reconfigure.

[Historical] Diagnostic CI dispatch `53223598153` at `21022b1b` remained
pending with no jobs assigned. The earlier same-SHA dispatch `53223036402` ran
the smoke on runner 34 and failed the rootless check. The pending dispatch was
serialized behind that run by the manual concurrency group, not blocked by
runner pickup.

[Measured] After runner 28 was isolated with the `rootless-podman` label, CI
run `53226389041` at the Podman-capability candidate ran the evaluator image
job on `ucs03-devgate-podman` (runner id 28). Protected-store smoke, image
build, schema resolution and recorded-identity checks all passed. This closes
the live rootless-smoke failure for that run. Label persistence at next runner
reconfiguration is still owned by the CI runner maintainer (review 2027-01-03).

[Changed, not yet re-run] `tests/protected_store_smoke.py` emits safe diagnostics
(effective uid, executable basename, environment-presence booleans, rootless
result and exit code); Podman stderr is redacted. `tests/test_protected_store_smoke.py`
checks diagnostic behavior and secret redaction. That unit test remains
separate from the measured live run above.

## Hub capability observation (work in progress, 2027-01-02)

[Measured] The rootless Podman smoke failure was assigned to runner id 34,
`ucs03-ci03-podman`, which the CI runbook documents as using the rootful host
socket. Runner id 28, `ucs03-devgate-podman`, is the rootless host. Hub enrollment
stores `podman_ok` but did not store the separately measured
`podman_rootless` capability, so queue/runner monitoring could not explain this
capability mismatch. A proposed Hub extension is under test: report a nullable
rootless probe from heartbeat and alert when a job bearing `rootless-podman`
is observed on a runner measured false/unknown. Focused Hub tests currently
pass 54/54. Full CI and implementation audit are NOT_RUN; no capability gate or
live smoke is claimed as complete. The existing release/proof gates remain red.

## Review follow-ups (open, framework maintainers)

- Validate the submitted integration base against authoritative remote history. Exercise a rename of a pre-existing out-of-scope file and concurrent writers sharing only a generated output.
- Test workflow concurrency expressions directly. A work-branch push does not trigger framework CI, so its coexistence with a dispatch is not a cancellation test.
- Distinguish path collisions and missing legacy branch receipts in refusal messages. Check worktree discovery support before publishing main on older Git versions.

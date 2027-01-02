# Scoped writer queue — integration CI

[Inspected] 2027-01-01. Proposed revision `6fad1fe10f3f88e772ac55e3c467056f281587b0`. No change to the protected-store requirements.

| Check | State | Blocker | Owner | Revisit |
| --- | --- | --- | --- | --- |
| Main CI | NOT_RUN | Awaiting reviewed integration revision | Framework lead | 2027-01-02 |
| [Protected-store smoke](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125/job/164565344957) | FAIL | `protected-store smoke: FAIL - podman must be rootless` | Runner maintainer | 2027-01-02 |
| [Secret scan](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125/job/164565344674) | FAIL | `printf: write error: Broken pipe` and `gate-report: secret-scan FAIL`; root cause unverified | Scanner maintainer | 2027-01-02 |

[Measured] Interim snapshot of [branch CI 53143176125](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125) from the jobs API and the two completed job logs. At inspection the gate job was running; tests, specs, evaluator attacks and coverage were queued. Publication was skipped. No test-suite verdict was available. The 84 targeted tests of the development tree on a CPU runner are not a full CI verdict. Record terminal results and the main run separately by exact revision. Neither a cancellation nor a known failure is a pass.

## Protected-store smoke follow-up (2027-01-01)

[Measured] CI run `53214308110` at main SHA `13db5d65` routed the smoke to the
online `devgate-podman` runner but the disposable protected-store check exited
FAIL: `podman must be rootless`. The failing step stopped the image build,
schema and recorded-identity checks. The exact host-side `podman info` result
was not captured in that run.

[Changed, not yet re-run] `tests/protected_store_smoke.py` now reports safe
runtime diagnostics on this branch (effective uid, podman executable basename,
whether `CONTAINER_HOST`/`DOCKER_HOST` are set, rootless result and exit code);
Podman stderr content is redacted. `tests/test_protected_store_smoke.py`
validates the diagnostic and secret redaction with a stubbed failure. This test
is not a live runner check. The two registered `devgate-podman` runners share the same labels, but
`ucs03-ci03-podman` intentionally uses a rootful socket while
`ucs03-devgate-podman` is rootless. GitHub matches labels, not runner names, and
the runner-group API is unavailable to this repo token, so workflow YAML cannot
safely select the rootless runner today. Next step (owner: CI runner maintainer,
review 2027-01-03): register a distinct `rootless-podman` label on the dedicated
`cipodman` runner using its owner-managed runner procedure, verify the label by
API and rootless info check, then target that label in CI and rerun. Until that
infra registration and live rerun pass, the protected-store smoke remains FAIL;
the diagnostic unit test is not a live pass.

[NOT_RUN] Manual diagnostic dispatch `53223598153` at candidate
`21022b1bfbe714816868645607f05dc81077b6fe` is still `pending` with no jobs
assigned. Both registered `devgate-podman` runners are online and idle with
matching labels; the runner pickup did not occur, so the diagnostic code has
not run live. Owner: CI runner maintainer; revisit 2027-01-03. No pass is
inferred from the host-side rootless check.

## Review follow-ups (open, framework maintainers)

- Validate the submitted integration base against authoritative remote history. Exercise a rename of a pre-existing out-of-scope file and concurrent writers sharing only a generated output.
- Test workflow concurrency expressions directly. A work-branch push does not trigger framework CI, so its coexistence with a dispatch is not a cancellation test.
- Distinguish path collisions and missing legacy branch receipts in refusal messages. Check worktree discovery support before publishing main on older Git versions.

# Scoped writer queue — integration CI

[Inspected] 2027-01-01. Proposed revision `6fad1fe10f3f88e772ac55e3c467056f281587b0`. No change to the protected-store requirements.

| Check | State | Blocker | Owner | Revisit |
| --- | --- | --- | --- | --- |
| Main CI | NOT_RUN | Awaiting reviewed integration revision | Framework lead | 2027-01-02 |
| [Protected-store smoke](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125/job/164565344957) | FAIL | `protected-store smoke: FAIL - podman must be rootless` | Runner maintainer | 2027-01-02 |
| [Secret scan](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125/job/164565344674) | FAIL | `printf: write error: Broken pipe` and `gate-report: secret-scan FAIL`; root cause unverified | Scanner maintainer | 2027-01-02 |

[Measured] Interim snapshot of [branch CI 53143176125](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125) from the jobs API and the two completed job logs. At inspection the gate job was running; tests, specs, evaluator attacks and coverage were queued. Publication was skipped. No test-suite verdict was available. The 84 targeted tests of the development tree on a CPU runner are not a full CI verdict. Record terminal results and the main run separately by exact revision. Neither a cancellation nor a known failure is a pass.

## Review follow-ups (open, framework maintainers)

- Validate the submitted integration base against authoritative remote history. Exercise a rename of a pre-existing out-of-scope file and concurrent writers sharing only a generated output.
- Test workflow concurrency expressions directly. A work-branch push does not trigger framework CI, so its coexistence with a dispatch is not a cancellation test.
- Distinguish path collisions and missing legacy branch receipts in refusal messages. Check worktree discovery support before publishing main on older Git versions.

# Scoped writer queue — integration CI

[Inspected] 2027-01-01. Proposed revision `6fad1fe10f3f88e772ac55e3c467056f281587b0`. No change to the protected-store requirements.

| Check | State | Blocker | Owner | Revisit |
| --- | --- | --- | --- | --- |
| Main CI | NOT_RUN | Awaiting reviewed integration revision | Framework lead | 2027-01-02 |
| Protected-store smoke on the proposed branch | FAIL | Job 164565344957: podman must be rootless | Runner maintainer | 2027-01-02 |

[Measured] [Branch CI 53143176125](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/53143176125) reported that failure. The 84 targeted tests of the development tree on a CPU runner are not a full CI verdict. Record the main run and exact revision separately after landing. A skipped job or a known failure must not become a pass.

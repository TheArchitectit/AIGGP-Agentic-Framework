# Observe Podman runner capabilities from the Hub

## Why

Two runners shared the GitHub job label `devgate-podman` while providing
different engines: `ucs03-devgate-podman` had rootless Podman and
`ucs03-ci03-podman` exposed a rootful host socket. A protected-store job
requiring rootless Podman was scheduled to the rootful runner and failed. A
later run passed on runner 28 under the same shared job label, proving runner
28 itself can execute the smoke but not proving the dedicated selector.
GitHub runner labels remain the scheduler's routing authority, but the Hub had
only a boolean `podman_ok` (availability), so it could not distinguish this
capability mismatch in runner health evidence.

## What changes

Add a presence-aware `podman_rootless` heartbeat observation sourced from the
actual `podman info --format '{{.Host.Security.Rootless}}'` result. Preserve
older-spoke omission semantics and Windows/null behavior. The Hub monitors
completed/started jobs using GitHub's actual `runner_name` and job labels, then
alerts when a job carrying `rootless-podman` ran on an enrolled runner whose
measured capability is false or unknown. It does not infer the assigned runner
from labels alone. The workflow routes the protected-store job only to the
owner-registered `rootless-podman` label; the Hub does not mutate scheduling or
runner labels.

## Current status assessment

- `runner-podman-rootless-01`: WIRED; the heartbeat field and Hub schema/storage
  exist, with focused tests in `tests/test_hub_registry.py` and
  `tests/test_hub_enroll_heartbeat.py`.
- `runner-podman-rootless-02`: WIRED; capability comparison and alert exist,
  with focused tests in `tests/test_monitor_queue_qualification.py`.
- The protected-store smoke PASS is measured in run `53223598153` at SHA
  `21022b1b` on runner 28 `ucs03-devgate-podman`, but the job labels were the
  old shared `devgate-podman` label. The dedicated `rootless-podman` workflow
  selector remains NOT_RUN; a later same-SHA manual dispatch was serialized
  pending behind that run. Owner: CI runner maintainer; review by 2027-01-03.

## Scope boundary

This change diagnoses capability mismatch; it does not repair host services
or restart a runner. The protected-store smoke passed on runner 28 under the
old shared job label, while the new dedicated `rootless-podman` workflow
selector still requires a run at a commit that contains that selector.
Rootless observations are heartbeat measurements, not self-declared
capabilities. A successful old-label run does not prove future selector
routing.

# Change: Restore NOT_RUN monitor template parity

## Why

The reusable monitor shipped without its GitLab counterpart and referenced two moving action tags. Both the exact mirror inventory and the supply-chain checks reject that combination.

## What Changes

- Pin GitHub actions and the monitor source, separate report data from code, and pass report and policy inputs as data.
- Add a GitLab job consuming the gate-fleet artifact through the shared bootstrap and declaring the monitor script.
- Extend the exact mirror inventory and exercise the shipped shell blocks with the real monitor.

## Impact

- Affected specs: monitor-template-parity (new); implements the existing forge parity, bootstrap and supply-chain contracts without changing those requirements.
- Affected code: `templates/github-workflows/not-run-monitor.yml`, `templates/gitlab-ci/not-run-monitor.gitlab-ci.yml`, `tests/test_gitlab_forge_support.py`, `tests/test_gitlab_template_bootstrap.py`.
- No change to report format, monitor policy or the CI gates themselves.

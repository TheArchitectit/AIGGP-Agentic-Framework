# Topology hygiene gate

## Why
Every existing gate is silent about infrastructure names. Runner names, host
labels, overlay addresses and internal DNS suffixes reach repositories and
their history, and only surface when someone reviews a repository before
publishing it. By then the fix is a history rewrite.

## What Changes
- Add `scripts/topology_hygiene.py`: a per-organization deny-list scanned
  against tree, staged, commit message, pushed range and full history.
- Ship GitHub and GitLab CI templates, pre-commit hooks and an operator guide.
- Run a negative control in this repository's CI.

## Capabilities
### New Capabilities
- `topology-hygiene`: fail-closed deny-list scanning of committed content.
### Modified Capabilities
None.

## Impact
Consumers adopt it per repository.

## Suite membership
The gate is listed in the fleet gate suite (`topology-suite-01`). Without a
deny-list the suite run is NOT_RUN; the standalone job and hooks fail closed.

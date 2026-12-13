# Proposal: hub-host-capacity-budget

## Why

CI-HOST-A reached load 85 on 40 cores and production stalled while every hub
check read healthy. The hub could not manage what it could not see:
heartbeats carried disk, podman, image and toolchain state, but no CPU, load
or memory, and the hub had no way to tell a host how many runners it should
be running. The monitor's `runner-monitoring` requirements were CLOSED and
their tests passed; the deployed service was blind to the failure that
actually happened.

This change closes that gap on the channel that already exists. The host
reports a bounded capacity sample on its heartbeat; the hub returns a runner
budget on the response; the host converges to it. The hub never connects to
a host (fleet-004-01) — the host pulls its budget.

## What Changes

- `hub/capacity.py`: bounded sample parsing (malformed is refused, never
  coerced) and the per-host budget (saturated keeps only busy runners; above
  target sheds one; below target ramps back geometrically; a host with no
  sample gets no budget).
- `hub/registry.py` + `hub/schema/runners.schema.json`: the sample is a
  declared runner field, UNREPORTED-aware like the image fields.
- `hub/server.py`: validates the sample, refuses a malformed one without
  discarding the last good one, and returns `capacity.runner_slots` on the
  heartbeat response.
- `hub/monitor.py`: `host_saturated` is recorded in the hub's own state even
  when no alert channel is configured.
- `scripts/runner-heartbeat.sh`: reports the sample and writes the returned
  budget for the host enforcer.
- Host actuator (infra-info): `runner-budget.sh` converges the running pool
  to the budget; the lane autoscaler treats it as a host-wide ceiling.

## Impact

- No runner is stopped by the hub. The host enforcer stops only idle
  runners, spares first, and never a runner with a live job.
- A hub that is down or stale changes nothing: missing/stale budgets are
  no-ops and the local autoscaler's fast signal remains authoritative.

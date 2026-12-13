"""hub.capacity — host capacity samples and the runner budget (mon-capacity-01).

The hub could not manage what it could not see. Heartbeats carried disk,
podman, image and toolchain state, but nothing about CPU, load or memory, so
a host could sit at load 85 on 40 cores while every hub check read healthy.
This module is the missing sense and the decision that follows it:

- ``parse_host_capacity`` validates the bounded sample a spoke reports. A
  malformed sample is REFUSED (None), never coerced: a host that cannot
  describe itself must not be budgeted from a guess.
- ``host_budget`` turns one sample into the number of runners that host
  should have RUNNING. It is a slow loop (heartbeat cadence) and moves by at
  most one slot per tick: a runner's cost is only known after it takes a job,
  so a proportional jump would oscillate.

The hub never stops a runner. It publishes a budget; the host's own enforcer
converges to it, and the host's autoscaler remains the fast loop that may
always shed load on its local signal. A hub that is unreachable or stale
therefore never leaves a host unprotected (fleet-004-01: the manager never
initiates contact with a host).
"""
from __future__ import annotations

# spec: mon-capacity-01

TARGET_UTIL = 0.75       # aim below saturation so a burst has headroom
SATURATED_UTIL = 0.90    # the host is full: keep only runners doing work
PSI_SATURATED = 40.0     # tasks stalling on CPU for 40% of the 10s window
MEM_SATURATED = 90.0
BELOW_TARGET_FRACTION = 0.8
PSI_QUIET = 20.0

MAX_CORES = 4096
MAX_LOAD = 100000.0
MAX_RUNNERS = 100000


def _number(value, lo, hi):
    """A finite int/float in [lo, hi], else None. bool is not a number here."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    if value != value or value in (float("inf"), float("-inf")):
        return None
    if value < lo or value > hi:
        return None
    return value


def _count(value, lo=0, hi=MAX_RUNNERS):
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < lo or value > hi:
        return None
    return value


def parse_host_capacity(value) -> dict | None:
    """Normalize a heartbeat's host_capacity object, or None if it is not one.

    Absent and malformed both mean "this host has no opinion this tick": the
    caller leaves the stored sample alone. Nothing here invents a zero, which
    would read as an idle host.
    """
    if not isinstance(value, dict):
        return None
    cores = _count(value.get("cores"), 1, MAX_CORES)
    load1 = _number(value.get("load1"), 0.0, MAX_LOAD)
    load15 = _number(value.get("load15"), 0.0, MAX_LOAD)
    psi10 = _number(value.get("psi10"), 0.0, 100.0)
    mem_pct = _number(value.get("mem_pct"), 0.0, 100.0)
    defined = _count(value.get("runners_defined"))
    running = _count(value.get("runners_running"))
    busy = _count(value.get("runners_busy"))
    if None in (cores, load1, load15, psi10, mem_pct, defined, running, busy):
        return None
    if running > defined or busy > running:
        return None
    return {
        "cores": cores,
        "load1": load1,
        "load15": load15,
        "psi10": psi10,
        "mem_pct": mem_pct,
        "runners_defined": defined,
        "runners_running": running,
        "runners_busy": busy,
    }


def is_saturated(sample: dict | None) -> bool:
    """Whether a stored sample says the host is full right now."""
    if not sample:
        return False
    cores = sample["cores"]
    return (
        sample["load1"] >= cores * SATURATED_UTIL
        or sample["psi10"] >= PSI_SATURATED
        or sample["mem_pct"] >= MEM_SATURATED
    )


def host_budget(sample: dict | None, *, target_util: float = TARGET_UTIL,
                min_slots: int = 1) -> dict | None:
    """The runner budget for one host sample, or None when there is no sample.

    The budget is a ceiling on RUNNING runners (base + spares). Counting idle
    containers as capacity is what let 62 runners become 62 dispatched jobs on
    a 40-core host, so the budget is derived from the load the CURRENT jobs
    actually put on the host:

    - a busy runner costs ``load / busy`` cores of runnable work, so the number
      of runners that fits the target is ``target_util * cores / per_job``;
    - a host with no work in flight has no evidence of job cost, so it scales
      DOWN (halving) rather than guessing that idle capacity is free;
    - a saturated host keeps only the runners doing work.

    Busy runners are never budgeted away: the hub does not kill work it cannot
    prove finished.
    """
    if not sample:
        return None
    cores = sample["cores"]
    defined = sample["runners_defined"]
    running = sample["runners_running"]
    busy = sample["runners_busy"]
    load = max(sample["load1"], sample["load15"])

    if is_saturated(sample):
        slots = max(min_slots, busy)
        reason = "host saturated: keep only runners doing work"
    elif busy > 0:
        per_job = load / busy
        measured = int(target_util * cores / max(per_job, 0.25))
        target_slots = max(busy, min(defined, measured))
        if target_slots > running:
            slots = running + max(1, (target_slots - running) // 2)
            reason = "below measured capacity: ramp toward it"
        elif target_slots < running:
            slots = target_slots
            reason = "above measured capacity: shed"
        else:
            slots = running
            reason = "at measured capacity: hold"
    else:
        slots = max(min_slots, running // 2)
        reason = "no work in flight: scale down"
    slots = max(0, min(slots, defined))
    return {"runner_slots": slots, "reason": reason}


def heartbeat_capacity(data, unreported):
    """(sample, error) for a heartbeat body's host_capacity key.

    Absent means an older helper: (unreported, None). An explicit null means
    the host checked and has no sample: (None, None). A valid sample is
    (dict, None). A malformed one is (None, detail) so the caller can refuse
    it without discarding the last good sample.
    """
    if "host_capacity" not in data:
        return unreported, None
    raw = data.get("host_capacity")
    sample = parse_host_capacity(raw)
    if raw is not None and sample is None:
        return None, "host_capacity must be a bounded host sample"
    return sample, None


def budget_response(result, sample):
    """Attach the runner budget to a heartbeat response when there is one."""
    if isinstance(sample, dict):
        budget = host_budget(sample)
        if budget is not None:
            return {**result, "capacity": budget}
    return result

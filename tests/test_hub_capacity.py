# spec: mon-capacity-01
"""Tests for hub/capacity.py — the hub's missing sense and its budget.

The hub could not manage load because it could not see it: heartbeats carried
disk, podman, image and toolchain state, but no CPU, load or memory. These
controls pin the two halves of the fix: a bounded sample that refuses to
guess, and a budget that sheds idle runners before it ever touches work.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.capacity import (  # noqa: E402
    host_budget,
    is_saturated,
    parse_host_capacity,
)


def sample(**over):
    base = {
        "cores": 40,
        "load1": 10.0,
        "load15": 12.0,
        "psi10": 2.0,
        "mem_pct": 20.0,
        "runners_defined": 70,
        "runners_running": 20,
        "runners_busy": 5,
    }
    base.update(over)
    return base


# --- the sample is bounded and refuses to guess ----------------------------

def test_a_complete_sample_is_accepted():
    parsed = parse_host_capacity(sample())
    assert parsed is not None
    assert parsed["cores"] == 40
    assert parsed["runners_running"] == 20


def test_a_missing_sample_is_no_opinion():
    assert parse_host_capacity(None) is None
    assert parse_host_capacity({}) is None
    assert parse_host_capacity("load 10") is None


def test_a_bool_is_not_a_number():
    assert parse_host_capacity(sample(cores=True)) is None
    assert parse_host_capacity(sample(load1=False)) is None


def test_out_of_range_fields_are_refused_not_clamped():
    assert parse_host_capacity(sample(cores=0)) is None
    assert parse_host_capacity(sample(cores=5000)) is None
    assert parse_host_capacity(sample(psi10=101)) is None
    assert parse_host_capacity(sample(mem_pct=-1)) is None
    assert parse_host_capacity(sample(load1=-0.5)) is None


def test_inconsistent_runner_counts_are_refused():
    assert parse_host_capacity(sample(runners_running=71, runners_defined=70)) is None
    assert parse_host_capacity(sample(runners_busy=21, runners_running=20)) is None


def test_non_numeric_fields_are_refused():
    assert parse_host_capacity(sample(load1="10")) is None
    assert parse_host_capacity(sample(runners_busy=1.5)) is None


# --- saturation ------------------------------------------------------------

def test_saturation_is_load_or_psi_or_memory():
    assert is_saturated(sample(load1=36.0)) is True       # 90% of 40 cores
    assert is_saturated(sample(psi10=40.0)) is True
    assert is_saturated(sample(mem_pct=90.0)) is True
    assert is_saturated(sample(load1=20.0, psi10=5.0, mem_pct=50.0)) is False


def test_no_sample_is_never_saturated():
    assert is_saturated(None) is False
    assert is_saturated({}) is False


# --- the budget ------------------------------------------------------------

def test_no_sample_means_no_budget():
    assert host_budget(None) is None


def test_saturated_host_keeps_only_busy_runners():
    b = host_budget(sample(load1=38.0, load15=30.0, runners_running=20, runners_busy=5))
    assert b["runner_slots"] == 5
    assert "saturated" in b["reason"]


def test_saturated_host_never_budgets_away_busy_work():
    b = host_budget(sample(load1=39.0, load15=30.0,
                           runners_running=30, runners_busy=30))
    assert b["runner_slots"] == 30


def test_heavy_jobs_get_few_slots():
    # 5 jobs putting 32 runnable threads on 40 cores: each costs 6.4 cores, so
    # only 4 fit the 75% target -- and the 5 already running stay.
    b = host_budget(sample(load1=32.0, load15=12.0,
                           runners_running=20, runners_busy=5))
    assert b["runner_slots"] == 5
    assert "shed" in b["reason"]


def test_light_jobs_ramp_toward_measured_capacity():
    # 2 jobs costing 2 cores each: 15 fit, but the budget moves halfway there
    # so a wrong estimate cannot double the pool in one heartbeat.
    b = host_budget(sample(load1=4.0, load15=4.0,
                           runners_running=2, runners_busy=2))
    assert b["runner_slots"] == 8
    assert "ramp" in b["reason"]


def test_at_measured_capacity_holds():
    b = host_budget(sample(load1=12.0, load15=12.0,
                           runners_running=12, runners_busy=5))
    assert b["runner_slots"] == 12
    assert "hold" in b["reason"]


def test_no_work_in_flight_scales_down():
    # No job has demonstrated a cost, so the pool shrinks rather than assuming
    # idle runners are free -- 62 idle runners become 62 dispatched jobs.
    b = host_budget(sample(load1=1.0, load15=1.0,
                           runners_running=20, runners_busy=0))
    assert b["runner_slots"] == 10
    assert "scale down" in b["reason"]


def test_budget_never_exceeds_defined_runners():
    b = host_budget(sample(load1=1.0, load15=1.0, runners_defined=3,
                           runners_running=3, runners_busy=1))
    assert b["runner_slots"] == 3


def test_budget_never_goes_below_one_slot():
    b = host_budget(sample(load1=39.0, load15=30.0,
                           runners_running=1, runners_busy=0))
    assert b["runner_slots"] == 1


def test_zero_defined_runners_is_zero_budget():
    b = host_budget(sample(load1=1.0, load15=1.0, runners_defined=0,
                           runners_running=0, runners_busy=0))
    assert b["runner_slots"] == 0

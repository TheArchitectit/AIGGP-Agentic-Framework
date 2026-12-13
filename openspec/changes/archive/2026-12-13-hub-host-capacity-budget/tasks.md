# Tasks: hub-host-capacity-budget

- [x] `hub/capacity.py`: bounded sample parser + per-host budget
- [x] `hub/registry.py` + schema: `host_capacity` declared and UNREPORTED-aware
- [x] `hub/server.py`: validate on heartbeat, return the budget
- [x] `hub/monitor.py`: record `host_saturated` from the stored sample
- [x] `scripts/runner-heartbeat.sh`: report the sample, write the budget
- [x] Host enforcer + autoscaler ceiling (infra-info `runner-budget.sh`)
- [x] Controls: `tests/test_hub_capacity.py` (17),
      `tests/test_hub_monitor_capacity.py` (3),
      `tests/test_hub_enroll_heartbeat.py` (capacity round-trip),
      infra-info `test-runner-budget.sh` (8), `test-runner-autoscale.sh` (14)
- [x] Deployed: hub image rebuilt with the capacity logic; host heartbeat,
      enforcer timer, and autoscaler updated on CI-HOST-A

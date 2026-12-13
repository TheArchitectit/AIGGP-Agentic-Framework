# runner-monitoring Delta

## ADDED Requirements

### Requirement: Host capacity is seen and budgeted
<!-- id: mon-capacity-01 -->
The hub SHALL accept a bounded host-capacity sample on the runner heartbeat
(cores, 1-minute and 15-minute load, CPU pressure, memory, and runner counts),
SHALL refuse a malformed sample without discarding the last valid one, and
SHALL return a per-host runner budget on the heartbeat response. The budget
SHALL NOT be lower than the runners currently doing work, and a host that has
reported no sample SHALL NOT be budgeted.

#### Scenario: saturated host

- **WHEN** a heartbeat reports load or CPU pressure at saturation
- **THEN** the hub records the host as saturated and returns a budget that
  keeps only the runners doing work

#### Scenario: malformed sample

- **WHEN** a heartbeat carries a host-capacity sample outside its bounds
- **THEN** the hub refuses it and keeps the last valid sample

#### Scenario: host that cannot describe itself

- **WHEN** a heartbeat omits the sample
- **THEN** the hub returns no budget and does not treat the host as idle

## ADDED Requirements

### Requirement: Apply exclusions only within the checkout
<!-- id: fw-corruption-03 -->
The content gate SHALL evaluate the repository-relative names returned by Git directly against the configured directory exclusions and SHALL reject zero scanned text files.

#### Scenario: Checkout nested under an excluded ancestor
- **WHEN** a checkout resides below an ancestor named `node_modules` and a tracked text file contains a replacement character
- **THEN** the scan reports the relative filename and corruption, without raising a path conversion exception

#### Scenario: Excluded directory inside the checkout
- **WHEN** a tracked fixture under the checkout's own `node_modules` contains a replacement character and an ordinary text file is clean
- **THEN** the ordinary file is scanned and the excluded fixture does not generate a finding

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `fw-corruption-03` | **WIRED** | `scripts/check_corruption.py` | `tests/test_check_corruption.py` |

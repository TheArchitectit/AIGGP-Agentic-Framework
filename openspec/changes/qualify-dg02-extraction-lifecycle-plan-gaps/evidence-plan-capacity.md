# Fleet plan capacity qualification

OpenSpec task 3.1 covers present behavior for `fleet-002-01` (ledger row `DG02-U-153`). The [tested source commit](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/commit/e807ce950158e421265d928eb7e4e5f259906521) has Git tree `6deedadc72fe59ce796af817fa9de1d39dab39aa` and parent `8d62d6415061110762893b4092cd8f2e785073a6`. The checks below ran on Windows with CPython 3.12.10 and pytest 8.4.2 using in-memory fleet states.

## Results

| Entry point and control | Expected and observed result |
| --- | --- |
| `build_plan` and `dataclasses.replace` | One assignment consumes one of two available slots. Replacing 2 and 1 with 20 and 19 on a planner-built value produces canonical 2 and 1 at construction. Both documents agree, and both retain plan ID `plan:087a59264c33a46d41436fe10fb26be0`. Ordered change simulation and indexed diagnostics remain covered by the existing plan suite. |
| Direct `Plan(...).document(state=base)` | The document derives capacity from the supplied base state. Rendering a directly constructed plan without a base state raises `PlanError`. A planner-built value rejects a conflicting explicit state. |
| `apply_plan` with a two-host state | Fully omitted rows are computed. Partial, wrong-host, reversed, false or inconsistent populated rows receive a refusal. The independent check inspected the initial state document, audit entries and idempotency ledger before and after refusal. Only the returned refusal log acquires an event. |
| Replaying a successful key | Retrying omitted rows succeeds both at the same base and after its revision advances. Changed asserted capacity is refused. A changed same-revision base also fails when it disagrees with the recorded capacity. An older receipt without capacity can be checked at the original base. When both base and capacity evidence are unavailable the replay is refused. |

The unchanged batch-013 probe displays 20 to 19 on the parent and 2 to 1 on the tested commit for the identical edit and plan ID. Its canonical JSON digest changes from `bc35365a98788b7d45db87fc33086c2f49cc4171b906df097254b1721a7dcd4e` to `ef7a75c3b6838b5acd085d732a1dc198612e6fdda0729515d4b27e4e74bfe3dc`.

## Reproduction

From the repository root, run these commands with pytest and PyYAML installed. The first command passed all 50 plan/apply tests. The second passed all 431 boundary-package tests. Both exited 0.

```text
python -m unittest discover -s fleet-manager/tests -p "test_plan*_v1.py"
python -m pytest fleet-manager/tests -q
```

The six controls in `fleet-manager/tests/test_plan_capacity_controls_v1.py::TestPlanCapacityControls` cover typed immutable inputs, direct documentation, two-host capacity comparisons, refusal and legacy evidence, and both successful retry paths. The existing tests and fixtures are in `fleet-manager/tests/test_plan_apply_v1.py`. To reproduce the batch probe and digest without running unrelated extraction checks, execute the following Python from the repository root.

```python
import hashlib
import importlib.util
import json
from pathlib import Path

root = Path.cwd()
path = root / "fleet-manager/scripts/dg02-batch-013-controls.py"
spec = importlib.util.spec_from_file_location("batch013", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
result = module.plan_control(root)
canonical = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
print(canonical.decode())
print(hashlib.sha256(canonical).hexdigest())
```

| Input in the tested Git tree | SHA-256 of Git blob contents |
| --- | --- |
| `fleet-manager/tests/test_plan_capacity_controls_v1.py` | `0aae4703813d92bb250eb022175bba3ae53008995bdad8478eb16018042b90a9` |
| `fleet-manager/tests/test_plan_apply_v1.py` | `885f0be060c5bfc3c088dae08b6c1d62fc83d8ba3a81fc445f43becef8fb8575` |
| `fleet-manager/scripts/dg02-batch-013-controls.py` | `d48474eaa8aa8e6a7651eb94e725fa5cbac096867b74cfdef639d633682e30e7` |

Historical provenance and ledger qualification remain open under tasks 4.1 through 4.3. `DG02-U-153` remains `UNPROVEN`. This receipt covers model behavior with synthetic inputs. Live fleet execution and adopter acceptance remain open.

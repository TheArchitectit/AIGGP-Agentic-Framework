# Evidence plan

Batch-014 is the first bounded review for this qualification package. It
records the live main head, the recovered historical range, exact source/test
markers, two clean 29-test runs, a nine-fixture full-document replay digest,
four row findings, and a shared receipt finding. The evidence validator seals
the five finding objects. The batch manifest separately hashes the raw
disposition JSONL, receipt JSON, and evidence-manifest bytes because those
outer files are not objects inside the evidence bundle.

The current receipt records that the expected manifest seal accepts, a wrong
expected seal rejects, individual finding mutations reject, and mutations of
the outer receipt/disposition require the batch manifest raw-byte checks. No
state transition is proposed. The remaining contract and safety controls are
explicit blockers, not inferred closure.

## Task 1.2 execution receipt — 2026-12-01

This bounded implementation lane started from exact public-main parent
`22f70250967443d2d18960ec65940ebeae597058`. It changes only the public
`Reconciliation` result ownership boundary and its focused regression suite.
`Reconciliation.__post_init__` retains the existing explicit immutable-tuple
contract for `observations`, `drifts`, `candidates`, and `changes`. The one
legacy list-shaped result collection, `deferred`, is defensively copied to a
tuple before type/order/accounting validation. Direct construction and
`dataclasses.replace` therefore retain stable accounting after callers mutate
an allowed deferred list; unsupported generators, sets, maps and other invalid
collection shapes produce field-named `ReconcileError` failures. The ordinary
`reconcile()` factory, tuple inputs, serialized document shape, and candidate
submitted/deferred partition remain unchanged.

Portable native commands and results:

```text
python3 -m pytest fleet-manager/tests/test_reconcile_v1.py fleet-manager/tests/test_reconcile_ownership_v1.py -q
34 passed in 0.51s

python3 -m pytest fleet-manager/tests -q
436 passed in 4.26s
```

The four ownership controls cover direct allowed-deferred-list construction,
`dataclasses.replace` list copying, candidate/submit/defer consistency, and
named refusals for previously unsupported collection shapes. No historical
ledger promotion, halt/drain policy change, hosted mutation, or deployment
action is claimed by this task.

An independent control also found a separate pre-existing partition issue:
duplicate candidates `(A, A)` combined with deferred `(A, B)` can satisfy the
current aggregate checks while `B` is absent and no change is submitted. This
is recorded as follow-up task 1.5; the ownership fix deliberately does not
claim to repair arbitrary duplicate/partition corruption.

## Task 1.2 structural repair receipt — 2026-12-01

The hosted size gate identified the pre-existing `reconcile.py` hard-limit
failure on the exact parent `e29bbe238cb2505a48bbb8fb3e02a61645182ee8`.
The reconciliation value objects, deterministic identity, and observation
document projection now live in the sibling `reconcile_values.py`; the diff
engine remains in `reconcile.py`. Both production modules stay below the
500-line hard limit. The original `fleet_manager.reconcile` names remain
re-exported, and the fleet suite verifies unchanged construction,
serialization, fixtures, and exception behavior. This is a structural
qualification only: it does not alter task 1.2 ownership semantics, promote
historical evidence, or claim the separate partition/silent-drain controls.

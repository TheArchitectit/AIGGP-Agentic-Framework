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

## Task 1.5 execution receipt — 2026-12-01

The candidate-accounting invariant in the public `Reconciliation` constructor
now compares the multiplicity of every candidate with the submitted changes
plus deferred changes. This preserves normal ordered tuples and factory output,
while refusing the reproduced `(A, A)` candidate tuple paired with deferred
`(A, B)` where `B` was absent and no change was submitted. The fix is limited
to candidate membership/counting; it does not alter halt identity, silent-host
policy, or historical sealed audit entries.

Native verification:

```text
python3 -m pytest fleet-manager/tests/test_reconcile_ownership_v1.py fleet-manager/tests/test_reconcile_v1.py -q
35 passed

python3 -m pytest fleet-manager/tests -q
437 passed
```

The existing nine-fixture replay remains covered by the reconciliation suite;
its expected full-document digest is unchanged. No contract contradiction was
found: the active `fleet-003-02` scenario explicitly requires each candidate
to appear exactly once as submitted or deferred, which is the invariant this
control now enforces.

## Tasks 1.1 and 1.3 execution receipt — 2026-12-01

The existing identity implementation treats `halted` as an identity input;
the edited-reconciliation scenario and the identity-only-halt regression are
retained for compatibility. The active safety policy now requires a positive
observation before a draining host can produce `complete_drain`. A missing
observation produces the existing `drain_blocked` drift and no candidate, even
when the host has no desired assignments. An explicit empty observation is
distinct evidence and continues through the ordinary convergence caps.

Controls cover an active silent host, a draining host with a reported runner,
a draining host with an explicit empty report, and a silent draining host's
no-candidate/no-change negative path. The established nine-fixture full
document replay remains unchanged; its recorded digest is
`c02e48a30847384e7a6d99d696e642587d9905e14ed9d9affb90c77d89777cb9`.
Canonical OpenSpec synchronization is intentionally deferred until the
qualification change is evidence-complete and eligible for the repository's
archive workflow; no historical ledger promotion is proposed here.

Native result for the follow-up controls after the task-1.3 behavior change:

```text
python3 -m pytest fleet-manager/tests/test_reconcile_v1.py fleet-manager/tests/test_reconcile_ownership_v1.py -q
36 passed

python3 -m pytest fleet-manager/tests -q
438 passed
```

The existing two-kind ordering control now supplies an explicit empty report
for the draining host, making the positive evidence boundary intentional
rather than relying on a missing report.

Task 1.4 canonical replay receipt, captured at
`2026-12-01T20:18:58.3208173Z` UTC:

```text
python3 -c "import sys; sys.path[:0]=['fleet-manager','fleet-manager/tests']; import hashlib,json; import test_reconcile_v1 as t; cases=t._cases(); documents={name:t._ran(case) for name,case in cases.items()}; canonical=json.dumps(documents,sort_keys=True,separators=(',',':')).encode('utf-8'); print(len(documents)); print(len(canonical)); print(hashlib.sha256(canonical).hexdigest())"
9
10673
c02e48a30847384e7a6d99d696e642587d9905e14ed9d9affb90c77d89777cb9
```

The canonical input is the insertion-ordered fixture-name-to-full-document
map; JSON keys are sorted and separators are compact, then the UTF-8 bytes are
SHA-256 hashed. Each full document contains 11 envelope keys. The four
hand-written fixture assertions are `drifts`, `changes`, `deferred` and
`converged`; the other seven keys are covered by the full-document replay, not
claimed as separately pinned fields.

## Independent historical and corrected replay

On December 1, 2026, Python 3.12.10 replayed the 18 pytest node IDs recorded for DG02-U-157 through DG02-U-160 and the complete `fleet-manager/tests/test_reconcile_v1.py` suite. Each run started from a fresh export of the revision’s `fleet-manager/` and `hub/` trees. The corrected package can be identified with `git rev-parse HEAD:fleet-manager` at the integrated revision.

| Snapshot | UTC interval | Named row selections | Complete reconciliation file |
| --- | --- | ---: | ---: |
| Historical implementation `30bd2174e2266c56f92583b845cb2908f0e900e1` | 20:22:57–20:22:59 | 18 passed | 29 passed |
| Batch review `3d60adf6672809baba03000727a459f10ac1c42b` | 20:22:59–20:23:01 | 18 passed | 29 passed |
| Corrected `fleet-manager/` Git tree `3f54c863512c999a33697a67cf7b7b86f243a5a1` | 20:23:01–20:23:03 | 18 passed | 30 passed |

The command for each suite was `python -m pytest -p no:cacheprovider -q` followed by the recorded node IDs or the file path. The full-document replay above yielded the same 10,673 bytes for each snapshot. Independent probes reproduced both defects at the historical and batch-review revisions. The corrected tree rejected an unlisted deferred change, reported a silent draining host as blocked, and submitted completion after an explicit empty observation.

The [batch-014 integrity checks](../../../tests/test_dg02_batch_014_integrity.py) bind four individual findings and their shared test receipt to evidence-manifest seal `sha256:ab73b2c36af2eb2ce8055502ff202f22d7717ea85b67436b358e950dca6939f9`. These records preserve the historical `UNPROVEN` dispositions.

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

## Historical evidence search and tamper controls

On December 1, 2026 the independent review checked batch 014 from Git tree
`6338d06e2d28b8b5e608a149621df63e70e6f97f`. This directory has the same
bytes at the fleet candidate and audit commit
`ad5a3ed0710cbef087a1553a23c3e061ade6f7d8`. Both repository binding
tests passed. They check the predecessor seal, batch-manifest and disposition
bytes, four individual findings and the shared test receipt.

At candidate `c98554e2e8a24cec6ccec7be08f1bea9a9a61b05`, the tree contains 15
files named `evidence-manifest.json`. The full reachable Git history contains
17 distinct blob versions at those paths. Inspecting their assertion IDs
found zero matching `fleet-003-01` through `fleet-003-04`. One manifest
records the four review findings `dg02-u-157` through `dg02-u-160`.
The state ledger has zero matching records. Its raw SHA-256 is
`94dcc7211c33f64946499d77fe1f38fbf5c307d85ddfe09ce5868343acc4d386`.

The independent validator accepted all 15 sealed review bundles present at
the audit commit, which includes batch 015. For every bundle, the reviewer
changed one finding in a temporary copy, then tested a second copy with a
matching recalculated object digest in its manifest. The validator rejected
all 30 copies against the original expected seals. The four historical
requirements retain their `UNPROVEN` dispositions.

## Acceptance (2026-12-04)

An independent adversarial reviewer accepted the requirement-specific closure
bundles for DG02-U-157..160: seal `sha256:ab73b2c3…` validated (and rejected a
tamper probe), every named qualification gap closed by the sealed content,
digest bindings recomputed and matched, and the original-citation chain
(source_record_sha256 → state-unproven.jsonl rows) verified at head. The
acceptance record and 36 fresh passed test records are sealed in
[openspec/evidence/fleet-manager-reconciliation](../../evidence/fleet-manager-reconciliation/)
(digest `sha256:b508fbf4…`). Three acceptance conditions are honored here: the
binding-test evidence is the pytest run (2 passed), never the vacuous
unittest invocation; the task-1.5 duplicate/partition follow-up is tracked in
[qualify-dg02-duplicate-partition-gaps](../qualify-dg02-duplicate-partition-gaps/proposal.md)
and is not closed by these transitions; and the published spec's identity-list
wording is not claimed fixed (the reconciliation lives in this change's delta).

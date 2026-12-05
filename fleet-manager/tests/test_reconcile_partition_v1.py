# spec: fleet-003-02
"""Candidate/deferred/changes partition controls (FLEET-003).

DG-02 task 1.5 closed one duplicate-candidate repro and scoped its claims to
"candidate membership/counting". This suite names the corruption classes that
scope leaves open and gives each one a behavioral negative control: the corrupt
shape is built from REAL fixture values through the public constructors (no
mocks) and must be refused by name, while the clean model keeps constructing.

Class map (evidence: openspec/changes/qualify-dg02-duplicate-partition-gaps/
evidence.md):

  D1  duplicate candidates, both submitted          (double submission)
  D2  duplicate candidates, both deferred           (contradictory deferrals)
  D3  duplicate candidate split submitted+deferred  ("never both")
  D4  one candidate duplicating an outcome alone    (invented outcome copies)
  L1  one change both submitted and deferred        (cross-list leakage)
  L2  an outcome change that is not a candidate     (cross-list leakage)
  L3  the task-1.5 masking shape                    (duplicate hides a stranger)
  C1  a proposed occurrence vanishing from both     (counting mismatch)
  C2  an outcome occurrence invented                (counting mismatch)
  O1  submitted changes out of candidate order      (ordering mismatch)
  O2  deferrals out of candidate order              (ordering mismatch)
  O3  outcomes pinned to the candidates, not to     (decided boundary: the
      their absolute order                           batch order is engine
                                                     policy — residual)
  S1  the batch splitter fed a duplicate candidate  (partition producer seam)
  S2  a state document with two same-host active    (factory reachability)
      drains reaching duplicates end to end
"""
from __future__ import annotations

import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
PKG_ROOT = TESTS.parent
REPO_ROOT = PKG_ROOT.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(PKG_ROOT))

from test_reconcile_v1 import (  # noqa: E402
    _cases,
    _complete_drain,
    _drain_state,
    _observations,
    _run,
)
from fleet_manager import documents  # noqa: E402
from fleet_manager.reconcile import (  # noqa: E402
    ConvergenceLimits,
    Deferred,
    ReconcileError,
    Reconciliation,
    bound_candidates,
    reconcile,
)


def _result() -> Reconciliation:
    """The clean model: three distinct candidates, two submitted, one deferred."""
    return _run(_cases()["bounded-by-host-mutations"])


def _build(result: Reconciliation, **over) -> Reconciliation:
    """Construct the public value from real fields, overriding named lists."""
    fields = {
        "reconciliation_id": result.reconciliation_id,
        "base_revision": result.base_revision,
        "observations": result.observations,
        "limits": result.limits,
        "halted": result.halted,
        "drifts": result.drifts,
        "candidates": result.candidates,
        "changes": result.changes,
        "deferred": result.deferred,
    }
    fields.update(over)
    return Reconciliation(**fields)


def _refused(field: str, result: Reconciliation, **over) -> None:
    """The corrupt shape must be refused by name, never accepted."""
    try:
        _build(result, **over)
    except ReconcileError as exc:
        assert field in str(exc), f"{field} not named in: {exc}"
    else:
        raise AssertionError(f"corrupt partition was accepted ({sorted(over)})")


def _clean(result: Reconciliation) -> None:
    """The clean model must still construct and serialize unchanged."""
    assert _build(result).document() == result.document()


# --- D: duplicates within a list -------------------------------------------


def test_d1_a_change_cannot_be_submitted_twice_in_one_batch() -> None:
    """D1: candidates (A, A) with both copies submitted is a double apply."""
    result = _result()
    a = result.changes[0]
    _clean(result)
    _refused("reconciliation.candidates", result,
             candidates=(a, a), changes=(a, a), deferred=())


def test_d2_a_change_cannot_be_deferred_twice_in_one_batch() -> None:
    """D2: candidates (A, A) with both copies deferred, one reason or two."""
    result = _result()
    a = result.changes[0]
    _clean(result)
    for reasons in (("cap reached", "the reconciler is halted"),
                    ("cap reached", "cap reached")):
        _refused("reconciliation.candidates", result,
                 candidates=(a, a), changes=(),
                 deferred=tuple(Deferred(change=a, reason=r) for r in reasons))


def test_d3_a_duplicated_candidate_cannot_be_split_across_both_outcomes() -> None:
    """D3: the same change cannot be submitted once and deferred once."""
    result = _result()
    a = result.changes[0]
    _clean(result)
    _refused("reconciliation.changes", result,
             candidates=(a, a), changes=(a,),
             deferred=(Deferred(change=a, reason="cap reached"),))


def test_d4_one_candidate_cannot_duplicate_an_outcome_on_its_own() -> None:
    """D4: one candidate cannot produce two submissions or two deferrals."""
    result = _result()
    a = result.changes[0]
    _clean(result)
    _refused("reconciliation.changes", result,
             candidates=(a,), changes=(a, a), deferred=())
    _refused("reconciliation.candidates", result,
             candidates=(a,), changes=(),
             deferred=(Deferred(change=a, reason="cap reached"),
                       Deferred(change=a, reason="halted")))


# --- L: cross-list leakage -------------------------------------------------


def test_l1_a_change_cannot_be_both_submitted_and_deferred() -> None:
    """L1: one candidate occurrence in both outcome lists is refused."""
    result = _result()
    a = result.changes[0]
    _clean(result)
    _refused("reconciliation.changes", result,
             candidates=(a,), changes=(a,),
             deferred=(Deferred(change=a, reason="cap reached"),))


def test_l2_an_outcome_cannot_carry_a_change_that_is_not_a_candidate() -> None:
    """L2: neither outcome list may carry work the batch did not propose."""
    result = _result()
    a, b, stranger = result.changes[0], result.changes[1], result.deferred[0].change
    _clean(result)
    _refused("reconciliation.changes", result,
             candidates=(a,), changes=(a, b), deferred=())
    _refused("reconciliation.candidates", result,
             candidates=(a, b), changes=(a,),
             deferred=(Deferred(change=b, reason="cap reached"),
                       Deferred(change=stranger, reason="not a candidate")))


def test_l3_the_task_1_5_masking_shape_stays_refused() -> None:
    """L3: duplicate (A, A) cannot hide a deferred stranger B.

    The worked repro from the reconcile-proof review, at the public
    constructor: the accounting only counts out if B's deferral is allowed to
    stand for a candidate the batch never proposed.
    """
    result = _result()
    a, stranger = result.changes[0], result.changes[1]
    _clean(result)
    _refused("reconciliation.candidates", result,
             candidates=(a, a), changes=(),
             deferred=(Deferred(change=a, reason="already deferred"),
                       Deferred(change=stranger, reason="not a candidate")))


# --- C: counting mismatches ------------------------------------------------


def test_c1_a_proposed_occurrence_cannot_vanish_from_both_outcomes() -> None:
    """C1: a candidate accounted for in neither list is refused."""
    result = _result()
    a, b = result.changes[0], result.changes[1]
    _clean(result)
    _refused("reconciliation.changes", result,
             candidates=(a, b), changes=(a,), deferred=())


def test_c2_an_outcome_occurrence_cannot_be_invented() -> None:
    """C2: an outcome count the candidates do not back is refused."""
    result = _result()
    a, b = result.changes[0], result.changes[1]
    _clean(result)
    _refused("reconciliation.candidates", result,
             candidates=(a, b), changes=(a,),
             deferred=(Deferred(change=b, reason="cap reached"),
                       Deferred(change=b, reason="halted")))
    _refused("reconciliation.changes", result,
             candidates=(a, b), changes=(a, b, b), deferred=())


# --- O: ordering mismatches ------------------------------------------------


def test_o1_submitted_changes_out_of_candidate_order_are_refused() -> None:
    """O1: the submitted half keeps candidate order (a reorder is refused)."""
    result = _result()
    a, b = result.changes[0], result.changes[1]
    _clean(result)
    _refused("reconciliation.changes", result,
             candidates=(a, b), changes=(b, a), deferred=())


def test_o2_deferrals_out_of_candidate_order_are_refused() -> None:
    """O2: the deferred half keeps candidate order, alone or beside kept work."""
    halted = _run(_cases()["halted"])
    assert len(halted.deferred) == 3
    _clean(halted)
    _refused("reconciliation.deferred", halted,
             deferred=tuple(reversed(halted.deferred)))

    result = _result()
    kept, crossed = result.changes[0], result.changes[1]
    b = result.deferred[0].change
    _clean(result)
    _refused("reconciliation.deferred", result,
             changes=(kept,),
             deferred=(Deferred(change=b, reason="cap reached"),
                       Deferred(change=crossed, reason="budget")))


def test_o3_outcomes_are_pinned_to_the_candidates_not_to_their_absolute_order() -> None:
    """O3 (decided boundary): the lists agree with the candidates' own order.

    The candidates' absolute order — the batch's documented total order — is
    the diff engine's submission policy, not a value-boundary invariant. The
    boundary pins both outcome lists to whatever candidate order it is given;
    a consistently reordered value stays internally consistent. Whether the
    requirement text should also name the batch's total order is routed to
    the lead (that wording lives in fleet-003-01's order scenario, owned by
    the sibling active change).
    """
    halted = _run(_cases()["halted"])
    reordered = tuple(reversed(halted.candidates))
    rebuilt = _build(halted, candidates=reordered,
                     deferred=tuple(reversed(halted.deferred)))
    assert tuple(item.change for item in rebuilt.deferred) == reordered
    assert rebuilt.document() != halted.document()


# --- S: the partition producer seam ---------------------------------------


def test_s1_the_batch_splitter_refuses_a_duplicate_candidate_by_name() -> None:
    """S1: bound_candidates must not split one change into both outcomes."""
    state = _drain_state("ci-host-a", "ucs04")
    first, second = _complete_drain("ci-host-a"), _complete_drain("ucs04")

    # Clean model: the exact split is still accepted and counted.
    submitted, deferred = bound_candidates(
        state, [first, second],
        limits=ConvergenceLimits(max_drains=5, max_host_mutations=5),
    )
    assert submitted == (first,)
    assert [item.change for item in deferred] == [second]

    try:
        bound_candidates(
            state, [first, first, second],
            limits=ConvergenceLimits(max_drains=5, max_host_mutations=5),
        )
    except ReconcileError as exc:
        assert "bound_candidates.candidates" in str(exc)
        assert "duplicates" in str(exc)
    else:
        raise AssertionError("the splitter accepted a duplicated candidate")


def test_s2_a_state_with_two_active_drains_never_yields_a_duplicated_batch() -> None:
    """S2: the factory cannot emit the same change twice, in any limit posture.

    A desired-state document carrying two same-host draining drains is
    constructible today; the drain loop then proposes the same completion
    twice. The batch must fail closed naming the duplicate — never submit it
    twice (max_drains >= 2), never defer it twice (halted), and never die in
    the value with a complaint about a different list (default caps).
    """
    case = _cases()["drain-completable"]
    state_doc = case["state"]
    two_drains = dict(
        state_doc,
        drains=list(state_doc["drains"]) + [dict(state_doc["drains"][0])],
    )
    state = documents.from_document(two_drains)
    reports = _observations(case)
    for limits, halted in (
        (ConvergenceLimits(), False),
        (ConvergenceLimits(max_drains=2), False),
        (ConvergenceLimits(), True),
    ):
        try:
            reconcile(state, reports, limits=limits, halted=halted)
        except ReconcileError as exc:
            assert "bound_candidates.candidates" in str(exc), exc
            assert "duplicates" in str(exc), exc
        else:
            raise AssertionError(f"a duplicated batch was returned (halted={halted})")

    # Clean model: the single-drain fixture still reconciles end to end.
    clean = _run(case)
    assert clean.candidates == (_complete_drain(state_doc["drains"][0]["host_id"]),)

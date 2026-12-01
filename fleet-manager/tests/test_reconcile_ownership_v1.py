"""Public reconciliation result ownership and accounting controls."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

TESTS = Path(__file__).resolve().parent
PKG_ROOT = TESTS.parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(PKG_ROOT))

from test_reconcile_v1 import _cases, _run, _state, _observations, _limits  # noqa: E402
from fleet_manager.reconcile import Deferred, ReconcileError, Reconciliation  # noqa: E402


def test_public_constructor_owns_allowed_deferred_list() -> None:
    result = _run(_cases()["bounded-by-host-mutations"])
    deferred = list(result.deferred)
    owned = Reconciliation(
        reconciliation_id=result.reconciliation_id,
        base_revision=result.base_revision,
        observations=result.observations,
        limits=result.limits,
        halted=result.halted,
        drifts=result.drifts,
        candidates=result.candidates,
        changes=result.changes,
        deferred=deferred,
    )
    original = owned.document()
    deferred.clear()
    assert owned.document() == original
    assert isinstance(owned.deferred, tuple)
    assert all(isinstance(getattr(owned, name), tuple) for name in (
        "observations", "drifts", "candidates", "changes"
    ))


def test_dataclasses_replace_copies_allowed_deferred_list() -> None:
    result = _run(_cases()["bounded-by-host-mutations"])
    deferred = list(result.deferred)
    copied = replace(result, deferred=deferred)
    deferred.clear()
    assert copied.document() == result.document()
    assert isinstance(copied.deferred, tuple)


def test_list_inputs_keep_candidate_submit_defer_consistency() -> None:
    result = _run(_cases()["bounded-by-host-mutations"])
    copied = replace(result, deferred=list(result.deferred))
    assert copied.changes == result.changes
    assert copied.deferred == result.deferred
    bad_changes = [result.changes[0], result.deferred[0].change]
    try:
        replace(result, changes=list(result.changes))
    except ReconcileError as exc:
        assert "reconciliation.changes" in str(exc)
    else:
        raise AssertionError("mutable changes input was accepted")
    try:
        replace(result, changes=tuple(bad_changes))
    except ReconcileError as exc:
        assert "reconciliation.changes" in str(exc)
    else:
        raise AssertionError("inconsistent submitted/deferred candidates were accepted")


def test_duplicate_candidate_cannot_hide_unlisted_deferred_change() -> None:
    result = _run(_cases()["bounded-by-host-mutations"])
    first = result.deferred[0].change
    second = result.changes[0]
    try:
        Reconciliation(
            reconciliation_id=result.reconciliation_id,
            base_revision=result.base_revision,
            observations=result.observations,
            limits=result.limits,
            halted=result.halted,
            drifts=result.drifts,
            candidates=(first, first),
            changes=(),
            deferred=(Deferred(change=first, reason="already deferred"),
                      Deferred(change=second, reason="not a candidate")),
        )
    except ReconcileError as exc:
        assert "reconciliation.candidates" in str(exc)
    else:
        raise AssertionError("duplicate/mismatched candidate partition was accepted")


def test_malformed_collection_types_are_named_reconcile_errors() -> None:
    result = _run(_cases()["bounded-by-host-mutations"])
    invalid = (
        ("observations", list(result.observations)),
        ("drifts", (item for item in result.drifts)),
        ("candidates", set(result.candidates)),
        ("changes", {item for item in result.changes}),
        ("deferred", (item for item in result.deferred)),
    )
    for field, value in invalid:
        try:
            replace(result, **{field: value})
        except ReconcileError as exc:
            assert f"reconciliation.{field}" in str(exc)
        else:
            raise AssertionError(f"malformed {field} input was accepted")


def test_factory_tuple_and_serialized_document_behaviour_remain_stable() -> None:
    case = _cases()["warm-shortfall"]
    expected = _run(case).document()
    generated = _run(case)
    assert generated.document() == expected
    rebuilt = replace(generated, limits=_limits(case))
    assert rebuilt.document() == expected
    assert isinstance(rebuilt.document()["drifts"], list)

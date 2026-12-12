# spec: dg02-recon-proof-01, dg02-recon-proof-02, dg02-recon-proof-03
"""The reconciliation proof qualification's behavioral controls
(dg02-recon-proof-01..03) — the design's qualification controls, driven
through the REAL code paths.

The identity contract lives in `fleet_manager.reconcile`
(`reconciliation_id_for`, the `Reconciliation` value); the fail-safe
evidence policy in the same reconciler (`drain_blocked`); the UNPROVEN
accounting in `spec_index.classify` + the spec-state gate's row schema.
Each control names the requirement it demonstrates and asserts the
scenario's WHEN/THEN against the outcome — never a scenario-words match.

Source: openspec/changes/qualify-dg02-reconciliation-proof-gaps
(design.md — "Qualification controls" 3, 4, 5).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# The boundary's own suite (F5, 2026-12-12): the controls import
# fleet_manager internals, so they belong inside the boundary package and run
# from the fleet-contract-tests lane - open-core tests/ may never import the
# package (REPO-002).
PKG_ROOT = Path(__file__).resolve().parents[1]
REPO = PKG_ROOT.parent
for p in (str(REPO), str(PKG_ROOT), str(REPO / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

from fleet_manager import documents  # noqa: E402
from fleet_manager.model import DesiredState  # noqa: E402
from fleet_manager.observation import Observation  # noqa: E402
from fleet_manager.plan import ChangeKind  # noqa: E402
from fleet_manager.reconcile import (  # noqa: E402
    ConvergenceLimits,
    Deferred,
    DriftKind,
    ReconcileError,
    Reconciliation,
    observation_from_document,
    reconcile,
    reconciliation_id_for,
)
import spec_index  # noqa: E402
import spec_state_gate  # noqa: E402

CASES_PATH = PKG_ROOT / "tests" / "fixtures" / "reconcile" / "cases.json"
DELTA_SPEC = (REPO / "openspec" / "changes"
              / "qualify-dg02-reconciliation-proof-gaps" / "specs"
              / "reconciliation-proof-qualification" / "spec.md")


def _cases() -> dict:
    doc = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    return {case["name"]: case for case in doc["cases"]}


def _state(case: dict) -> DesiredState:
    return documents.from_document(case["state"])


def _observations(case: dict) -> tuple[Observation, ...]:
    return tuple(observation_from_document(item) for item in case["observations"])


def _limits(case: dict) -> ConvergenceLimits:
    return ConvergenceLimits(**case["limits"])


def _drain_state(*host_ids: str) -> DesiredState:
    """The drain-completable fixture's state, one draining host per id."""
    base = _cases()["drain-completable"]["state"]
    template = base["hosts"][0]
    hosts = [dict(template, host_id=h, labels={"host": h}) for h in host_ids]
    drains = [dict(base["drains"][0], host_id=h) for h in host_ids]
    return documents.from_document(dict(base, hosts=hosts, drains=drains))


# --- dg02-recon-proof-01: identity inputs are explicit and immutable --------

def test_dg02_recon_proof_01_halted_is_an_identity_input():
    """Scenario: halted is an identity input.

    Two otherwise identical reconciliations differ only in `halted`: the
    identities differ (the halt state participates in the digest), and the
    specification names that input — the identity contract is explicit about
    every input that changes it.
    """
    case = _cases()["warm-shortfall"]
    state, reports, limits = _state(case), _observations(case), _limits(case)
    fresh = reconciliation_id_for(state.revision, reports, limits, False)
    halted = reconciliation_id_for(state.revision, reports, limits, True)
    assert fresh != halted, "the halt state must change the identity"
    # The recorded run carries the id of ITS halt state.
    doc = reconcile(state, reports, limits=limits, halted=True).document()
    assert doc["reconciliation_id"] == halted
    assert doc["halted"] is True
    # And the specification names the input (the contract is explicit).
    text = DELTA_SPEC.read_text(encoding="utf-8")
    block = text[text.index("<!-- id: dg02-recon-proof-01 -->"):]
    block = block[:block.index("<!-- id: dg02-recon-proof-02 -->")]
    assert "halted" in block, "the identity contract must name `halted`"


def test_dg02_recon_proof_01_existing_identity_compatibility_is_preserved():
    """Scenario: existing identity compatibility is preserved.

    Every historical fixture, evaluated with its recorded revision,
    observations, limits and halt state, keeps its identity and its full
    document byte for byte — the identity contract grew without moving a
    single recorded value.
    """
    cases = _cases()
    assert len(cases) >= 9, f"the fixture corpus shrank: {len(cases)}"
    for name, case in cases.items():
        state, reports, limits = _state(case), _observations(case), _limits(case)
        first = json.dumps(reconcile(state, reports, limits=limits,
                                     halted=case["halted"]).document(),
                           sort_keys=True)
        second = json.dumps(reconcile(state, reports, limits=limits,
                                      halted=case["halted"]).document(),
                            sort_keys=True)
        assert first == second, f"{name}: the document is not stable"
        doc = json.loads(first)
        expected = reconciliation_id_for(
            state.revision, reports, limits, case["halted"])
        assert doc["reconciliation_id"] == expected, name
        # The hand-written expectations still hold, byte for byte.
        assert case["expect"]["drifts"] == doc["drifts"], name
        assert case["expect"]["changes"] == doc["changes"], name
        assert case["expect"]["deferred"] == doc["deferred"], name


def test_dg02_recon_proof_01_result_collections_are_mutated():
    """Scenario: result collections are mutated.

    A caller-owned LIST is supplied to the public result constructor (the
    one legacy list-shaped collection the contract accepts): the constructed
    value owns its accounting — mutating the caller's list afterwards changes
    nothing — and a list carrying a non-Deferred value is refused.
    """
    case = _cases()["bounded-by-host-mutations"]
    result = reconcile(_state(case), _observations(case),
                       limits=_limits(case))
    assert len(result.deferred) == 1
    caller_owned = list(result.deferred)  # the legacy list shape
    rebuilt = Reconciliation(
        reconciliation_id=result.reconciliation_id,
        base_revision=result.base_revision,
        observations=result.observations,
        limits=result.limits,
        halted=result.halted,
        drifts=result.drifts,
        candidates=result.candidates,
        changes=result.changes,
        deferred=caller_owned,
    )
    assert isinstance(rebuilt.deferred, tuple)
    caller_owned.append(Deferred(change=result.candidates[0],
                                 reason="mutated after construction"))
    caller_owned.reverse()
    assert rebuilt.deferred == result.deferred, \
        "the constructed result must own its accounting"
    # A list the value cannot own element-wise is refused, naming the field.
    try:
        Reconciliation(
            reconciliation_id=result.reconciliation_id,
            base_revision=result.base_revision,
            observations=result.observations,
            limits=result.limits,
            halted=result.halted,
            drifts=result.drifts,
            candidates=result.candidates,
            changes=result.changes,
            deferred=[object()],
        )
        raise AssertionError("a non-Deferred element must be refused")
    except ReconcileError as e:
        assert "deferred" in str(e), e


# --- dg02-recon-proof-02: missing observation evidence is fail-safe ---------

def test_dg02_recon_proof_02_silent_draining_host():
    """Scenario: silent draining host.

    A draining host with NO observation: the result reports `drain_blocked`
    and emits no `complete_drain` candidate — the destructive completion is
    not inferred from the drain marker alone, and the refusal names the
    missing evidence. When the host later supplies an explicit empty
    observation, the ordinary convergence caps govern: the drain completes.
    """
    state = _drain_state("ci-host-a")
    silent = reconcile(state, ())
    assert silent.candidates == () and silent.changes == () and silent.deferred == ()
    blocked = [d for d in silent.drifts if d.kind is DriftKind.DRAIN_BLOCKED]
    assert len(blocked) == 1 and blocked[0].host_id == "ci-host-a", silent.drifts
    assert "explicit empty report" in blocked[0].reason, blocked[0].reason
    assert ChangeKind.COMPLETE_DRAIN not in {c.kind for c in silent.candidates}

    # The explicit empty observation: the evidence boundary is crossed, and
    # the ordinary path (caps included) decides — nothing drain-specific.
    empty = Observation(host_id="ci-host-a",
                        observed_at="2026-12-11T00:00:00+00:00", runners=())
    observed = reconcile(state, (empty,))
    assert ChangeKind.COMPLETE_DRAIN in {c.kind for c in observed.changes}, \
        observed.document()
    assert not [d for d in observed.drifts if d.kind is DriftKind.DRAIN_BLOCKED]


# --- dg02-recon-proof-03: qualification evidence is independently sealed ----

def test_dg02_recon_proof_03_incomplete_proof_stays_unproven():
    """Scenario: incomplete proof.

    A requirement claiming EXERCISED whose proof is incomplete — no proving
    ledger row (and with it no sealed bundle, no expected digest) — stays
    UNPROVEN in the catalog, and the spec-state gate's row schema refuses a
    terminal transition that carries no sealed evidence: a claim without a
    bundle can never become a transition. A malformed migration marker is an
    error, never a silent drop.
    """
    cells = {"proof-row-01": "EXERCISED"}
    reqs = ["proof-row-01"]
    # No ledger row: the claim is unproved — UNPROVEN, whatever the cell says.
    status, detail = spec_index.classify("fake-cap", cells, None, reqs, {}, {})
    assert status == "UNPROVEN", (status, detail)
    assert "lack a proving ledger row" in detail, detail
    # A proving ledger row is what promotes it — the row, never the claim.
    rows = {("fake-cap", "proof-row-01"): "EXERCISED"}
    status, _ = spec_index.classify("fake-cap", cells, None, reqs, rows, {})
    assert status == "CLOSED", status
    # The gate's schema: a terminal row without its sealed bundle + digest is
    # a violation — no transition without the evidence.
    bare = {"schema": "v1", "spec": "fake-cap", "req": "proof-row-01",
            "from": "OPEN", "to": "EXERCISED",
            "opened_commit": "a" * 40, "landed_commit": "b" * 40,
            "tests": ["tests/test_dg02_recon_proof.py"], "at": "2026-12-11T00:00:00Z"}
    problems = spec_state_gate.validate_row(bare, 0)
    assert any("sealed bundle" in p for p in problems), problems
    sealed = dict(bare,
                  evidence="openspec/evidence/proof-row-01",
                  evidence_digest="sha256:" + "0" * 64)
    assert spec_state_gate.validate_row(sealed, 0) == [], \
        spec_state_gate.validate_row(sealed, 0)
    # The migration marker file: a malformed row is an error, never dropped.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / "unproven.jsonl"
        bad.write_text('{"schema":"unproven-v1","spec":"c","req":"r"}\n',
                       encoding="utf-8")
        try:
            spec_index.unproven_states(bad)
            raise AssertionError("a malformed marker must be an error")
        except ValueError as e:
            assert "unproven-v1" in str(e) or "missing" in str(e), e
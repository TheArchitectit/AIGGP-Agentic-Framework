# spec: fleet-003-01, fleet-003-02, fleet-003-03, fleet-003-04
"""Typed reconciliation values, identity and observation serialization.

The state-diff engine lives in :mod:`reconcile`; keeping these value objects
separate makes the public contract independently reviewable without changing
the package's historical import surface.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from enum import Enum
from typing import Sequence

from .model import _identifier
from .observation import Observation, ObservationError, ObservedRunner
from .plan import Change

RECONCILIATION_SCHEMA = "fleet-manager-reconciliation/1"


class ReconcileError(ValueError):
    """A reconciliation that cannot be computed. Names the input at fault."""


def _owned_deferred(value: object) -> tuple:
    """Copy the one legacy list-shaped result collection we accept."""
    if isinstance(value, tuple):
        return value
    if isinstance(value, list):
        return tuple(value)
    raise ReconcileError("reconciliation.deferred: must be a tuple or list")


class DriftKind(str, Enum):
    WARM_SHORTFALL = "warm_shortfall"
    UNMANAGED_RUNNER = "unmanaged_runner"
    UNKNOWN_HOST = "unknown_host"
    HOST_NOT_REPORTING = "host_not_reporting"
    DRAIN_COMPLETABLE = "drain_completable"
    DRAIN_BLOCKED = "drain_blocked"


@dataclass(frozen=True, slots=True, kw_only=True)
class Drift:
    """One difference between desired and observed, and how much of it there is.

    A drift is a finding, not an instruction: most drifts produce no change at
    all, and the ones that do produce it through `reconcile()`'s candidate list.
    """

    kind: DriftKind
    host_id: str | None = None
    pool_id: str | None = None
    count: int = 0
    reason: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.kind, DriftKind):
            options = ", ".join(kind.value for kind in DriftKind)
            raise ReconcileError(f"drift.kind: must be one of {options}")
        if self.host_id is not None:
            _identifier(self.host_id, "drift.host_id")
        if self.pool_id is not None:
            _identifier(self.pool_id, "drift.pool_id")
        if not isinstance(self.count, int) or isinstance(self.count, bool) or self.count < 0:
            raise ReconcileError("drift.count: must be an integer >= 0")
        if not isinstance(self.reason, str):
            raise ReconcileError("drift.reason: must be a string")

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.kind.value, self.host_id or "", self.pool_id or "")

    def document(self) -> dict:
        return {
            "kind": self.kind.value,
            "host_id": self.host_id,
            "pool_id": self.pool_id,
            "count": self.count,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class ConvergenceLimits:
    """How much convergence one reconciliation may attempt at once (FLEET-003).

    Zero is a meaningful value: it is how "stop unsafe new mutations" is said
    in data. Every cap counts changes *this batch* would submit, not changes
    already in flight.
    """

    max_drains: int = 1
    max_replacements: int = 1
    max_host_mutations: int = 1

    def __post_init__(self) -> None:
        for name in ("max_drains", "max_replacements", "max_host_mutations"):
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ReconcileError(f"convergence_limits.{name}: must be an integer >= 0")

    def document(self) -> dict:
        return {
            "max_drains": self.max_drains,
            "max_replacements": self.max_replacements,
            "max_host_mutations": self.max_host_mutations,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class Deferred:
    """A change the reconciler would submit, and why it did not."""

    change: Change
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.change, Change):
            raise ReconcileError("deferred.change: must be a Change")
        if not isinstance(self.reason, str) or not self.reason:
            raise ReconcileError("deferred.reason: must be a non-empty string")

    def document(self) -> dict:
        return {"change": self.change.document(), "reason": self.reason}


@dataclass(frozen=True, slots=True, kw_only=True)
class Reconciliation:
    """One complete diff. Recomputes its id, so it cannot be edited either."""

    reconciliation_id: str
    base_revision: int
    observations: tuple[Observation, ...]
    limits: ConvergenceLimits
    halted: bool
    drifts: tuple[Drift, ...]
    candidates: tuple[Change, ...]
    changes: tuple[Change, ...]
    deferred: tuple[Deferred, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.base_revision, int) or isinstance(self.base_revision, bool):
            raise ReconcileError("reconciliation.base_revision: must be an integer")
        for name in ("observations", "drifts", "candidates", "changes"):
            if not isinstance(getattr(self, name), tuple):
                raise ReconcileError(f"reconciliation.{name}: must be a tuple")
        object.__setattr__(self, "deferred", _owned_deferred(self.deferred))
        for index, observation in enumerate(self.observations):
            if not isinstance(observation, Observation):
                raise ReconcileError(f"reconciliation.observations[{index}]: must be an Observation")
        hosts = [observation.host_id for observation in self.observations]
        if len(set(hosts)) != len(hosts):
            raise ReconcileError("reconciliation.observations: two reports for one host (which report is newer is not something this layer guesses)")
        if not isinstance(self.limits, ConvergenceLimits):
            raise ReconcileError("reconciliation.limits: must be ConvergenceLimits")
        if not isinstance(self.halted, bool):
            raise ReconcileError("reconciliation.halted: must be a boolean")
        if not all(isinstance(drift, Drift) for drift in self.drifts):
            raise ReconcileError("reconciliation.drifts: must be Drift values")
        ordered = tuple(sorted(self.drifts, key=lambda drift: drift.key))
        if ordered != self.drifts:
            raise ReconcileError("reconciliation.drifts: must be in (kind, host, pool) order (a diff whose order depends on iteration makes a fixture useless)")
        for name in ("candidates", "changes"):
            items = getattr(self, name)
            if not isinstance(items, tuple) or not all(
                isinstance(item, Change) for item in items
            ):
                raise ReconcileError(f"reconciliation.{name}: must be Change values")
        if not all(isinstance(item, Deferred) for item in self.deferred):
            raise ReconcileError("reconciliation.deferred: must be Deferred values")
        deferred_changes = {item.change for item in self.deferred}
        kept = tuple(
            change for change in self.candidates if change not in deferred_changes
        )
        if kept != self.changes:
            raise ReconcileError("reconciliation.changes: must be the candidates that were not deferred, in candidate order")
        accounted = Counter(self.changes)
        accounted.update(item.change for item in self.deferred)
        if Counter(self.candidates) != accounted:
            raise ReconcileError("reconciliation.candidates: every candidate is either submitted or deferred, never both and never neither")
        if len(set(self.candidates)) != len(self.candidates):
            raise ReconcileError("reconciliation.candidates: the same change is proposed twice (each candidate appears exactly once, as submitted or as deferred)")
        listed = tuple(item.change for item in self.deferred)
        if listed != tuple(change for change in self.candidates if change in deferred_changes):
            raise ReconcileError("reconciliation.deferred: must be listed in candidate order (a diff whose order depends on iteration makes a fixture useless)")
        expected = reconciliation_id_for(self.base_revision, self.observations, self.limits, self.halted)
        if self.reconciliation_id != expected:
            raise ReconcileError("reconciliation.reconciliation_id: does not match its revision, observations, limits and halt state")

    @property
    def converged(self) -> bool:
        return not self.changes and not self.deferred

    def document(self) -> dict:
        return {
            "schema": RECONCILIATION_SCHEMA,
            "reconciliation_id": self.reconciliation_id,
            "base_revision": self.base_revision,
            "halted": self.halted,
            "limits": self.limits.document(),
            "observations": [observation_to_document(observation) for observation in self.observations],
            "drifts": [drift.document() for drift in self.drifts],
            "candidates": [change.document() for change in self.candidates],
            "changes": [change.document() for change in self.changes],
            "deferred": [item.document() for item in self.deferred],
            "converged": self.converged,
        }


def reconciliation_id_for(
    base_revision: int,
    observations: Sequence[Observation],
    limits: ConvergenceLimits,
    halted: bool,
) -> str:
    """A stable digest of (revision, reports, limits, halt state)."""

    payload = {"base_revision": base_revision, "observations": [observation_to_document(observation) for observation in observations], "limits": limits.document(), "halted": halted}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return "reconciliation:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def observation_to_document(observation: Observation) -> dict:
    if not isinstance(observation, Observation):
        raise ReconcileError("observation_to_document: must be an Observation")
    return {
        "host_id": observation.host_id,
        "observed_at": observation.observed_at,
        "agent_version": observation.agent_version,
        "runners": [
            {
                "runner_id": runner.runner_id,
                "pool_id": runner.pool_id,
                "started_at": runner.started_at,
                "job_id": runner.job_id,
            }
            for runner in observation.runners
        ],
    }


def observation_from_document(doc: object, where: str = "observation") -> Observation:
    """Parse one host report. Closed shape: a missing field is named, an extra one refused."""

    if not isinstance(doc, dict):
        raise ReconcileError(f"{where}: must be an object")
    required = ("host_id", "observed_at", "runners")
    optional = ("agent_version",)
    for name in required:
        if name not in doc:
            raise ReconcileError(f"{where}.{name}: is required")
    for name in doc:
        if name not in required and name not in optional:
            raise ReconcileError(f"{where}.{name}: is not a field of an observation")
    runners = doc["runners"]
    if not isinstance(runners, list):
        raise ReconcileError(f"{where}.runners: must be a list")
    parsed = []
    for index, runner in enumerate(runners):
        at = f"{where}.runners[{index}]"
        if not isinstance(runner, dict):
            raise ReconcileError(f"{at}: must be an object")
        for name in ("runner_id", "pool_id", "started_at"):
            if name not in runner:
                raise ReconcileError(f"{at}.{name}: is required")
        for name in runner:
            if name not in ("runner_id", "pool_id", "started_at", "job_id"):
                raise ReconcileError(f"{at}.{name}: is not a field of a runner")
        try:
            parsed.append(
                ObservedRunner(
                    runner_id=runner["runner_id"],
                    pool_id=runner["pool_id"],
                    started_at=runner["started_at"],
                    job_id=runner.get("job_id"),
                )
            )
        except ObservationError as exc:
            raise ReconcileError(f"{at}: {exc}") from None
    try:
        return Observation(
            host_id=doc["host_id"],
            observed_at=doc["observed_at"],
            runners=tuple(parsed),
            agent_version=doc.get("agent_version"),
        )
    except ObservationError as exc:
        raise ReconcileError(f"{where}: {exc}") from None

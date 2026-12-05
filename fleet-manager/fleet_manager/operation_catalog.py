# spec: fleet-005-01, fleet-005-02, fleet-005-05
"""The closed operation catalogue and its two declared mappings.

Kept beside ``operations.py`` so the type/validation module stays readable:
the operation and subject kinds, the per-kind parameter and subject sets, the
adapter-to-contract operation mapping, and the runner-enroll migration table
are one declaration each. ``operations.py`` re-exports every name, so the
public import surface is unchanged.
"""
from __future__ import annotations

from enum import Enum


class OperationKind(str, Enum):
    ENSURE_IMAGE = "ensure_image"
    CREATE_RUNNER = "create_runner"
    MARK_DRAIN = "mark_drain"
    DESTROY_RUNNER = "destroy_runner"
    CANCEL_OR_TIMEOUT = "cancel_or_timeout"
    OBSERVE_RUNNER = "observe_runner"
    PROVE_CLEANUP = "prove_cleanup"
    ROLLBACK_ADAPTER = "rollback_adapter"


class SubjectKind(str, Enum):
    HOST = "host"
    POOL = "pool"
    RUNNER = "runner"


# Operations that change nothing. They are permitted (an agent has to observe),
# but they cannot be receipted: there is nothing to attest.
READ_ONLY = frozenset({OperationKind.OBSERVE_RUNNER, OperationKind.PROVE_CLEANUP})

# The closed parameter set per kind: (required, optional). A parameter not
# listed here does not exist for that kind, which is what makes "no arbitrary
# arguments" a property of the type rather than of a validator's mood.
_PARAMETERS: dict[OperationKind, tuple[tuple[str, ...], tuple[str, ...]]] = {
    OperationKind.ENSURE_IMAGE: (("image_digest",), ()),
    OperationKind.CREATE_RUNNER: (("registration_ref", "runner_name", "pool_id"), ()),
    OperationKind.MARK_DRAIN: (("reason",), ()),
    OperationKind.DESTROY_RUNNER: ((), ()),
    OperationKind.CANCEL_OR_TIMEOUT: (("reason",), ()),
    OperationKind.OBSERVE_RUNNER: ((), ()),
    OperationKind.PROVE_CLEANUP: ((), ()),
    OperationKind.ROLLBACK_ADAPTER: (("image_digest",), ()),
}

_SUBJECTS: dict[OperationKind, frozenset[SubjectKind]] = {
    OperationKind.ENSURE_IMAGE: frozenset({SubjectKind.HOST}),
    OperationKind.CREATE_RUNNER: frozenset({SubjectKind.RUNNER}),
    OperationKind.MARK_DRAIN: frozenset({SubjectKind.RUNNER, SubjectKind.HOST}),
    OperationKind.DESTROY_RUNNER: frozenset({SubjectKind.RUNNER}),
    OperationKind.CANCEL_OR_TIMEOUT: frozenset({SubjectKind.RUNNER}),
    OperationKind.OBSERVE_RUNNER: frozenset({SubjectKind.RUNNER}),
    OperationKind.PROVE_CLEANUP: frozenset({SubjectKind.RUNNER}),
    OperationKind.ROLLBACK_ADAPTER: frozenset({SubjectKind.HOST}),
}

# Adapter vocabulary -> contract vocabulary. The v1 receipt has no
# `ensure_image`; it has `apply`. Declared once, here, and tested against the
# contract's enum so the two cannot drift apart silently.
_CONTRACT_OPERATION: dict[OperationKind, str] = {
    OperationKind.ENSURE_IMAGE: "apply",
    OperationKind.CREATE_RUNNER: "assign",
    OperationKind.MARK_DRAIN: "drain",
    OperationKind.DESTROY_RUNNER: "release",
    OperationKind.CANCEL_OR_TIMEOUT: "release",
    OperationKind.ROLLBACK_ADAPTER: "apply",
}


# --- runner-enroll.sh: the declared migration ------------------------------
#
# The existing enrollment script predates Fleet Manager and talks to the monitor
# hub. Its inputs are not silently dropped: each is mapped here to the thing
# that now carries the duty, and a test reads the script and fails if it grows
# an option this table does not account for.
RUNNER_ENROLL_MIGRATION: dict[str, tuple[str, str]] = {
    "--host-alias": (
        "host_id",
        "the enrollment token's host binding is the authority; an alias is a "
        "label, not an identity",
    ),
    "--repo": (
        "pool.allowed_repositories",
        "declared in desired state for the pool, not passed per enrollment",
    ),
    "--labels": (
        "pool.required_labels",
        "declared in desired state for the pool",
    ),
    "--runner-name": (
        "create_runner.runner_name",
        "a parameter of the operation that creates the runner, not a host "
        "identity",
    ),
    "--interval": (
        "agent poll",
        "the outbound agent's poll replaces the heartbeat systemd timer",
    ),
    "--revoke": (
        "AgentChannel.revoke",
        "revocation is a manager-side call; re-enrollment needs a new token",
    ),
    # The script also accepts these, although its documented option block does
    # not list them. The compatibility test reads the case statement, so the
    # table must account for what the script actually accepts, not only what
    # its comments advertise.
    "--address": (
        "no manager-side duty",
        "the agent dials out; the manager never resolves a host address "
        "(fleet-004-01), so an advertised address is not carried",
    ),
    "--forge": (
        "repository/forge declaration",
        "forge identity belongs to the declared repository, not to a typed "
        "operation parameter",
    ),
    "--runner-image": (
        "pool.image_digest / ensure_image.image_digest",
        "the runner image is pinned by immutable digest in desired state and "
        "the typed ensure_image operation",
    ),
    "--help": (
        "script usage",
        "help is a property of the legacy script and migrates no duty; the "
        "-h alias is the same option",
    ),
}
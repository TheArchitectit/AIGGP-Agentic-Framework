# spec: fleet-007-01, fleet-007-02
"""The closed adapter contract and its checker, without being called.

Sec. 5.2's eleven calls, the parameters each call must carry, the typed
adapter failures, and `check_contract()` — a signature check that never
enters a candidate's code. This block moved out of `adapters.py`
unchanged (which keeps re-exporting every name), so nothing that imports
`fleet_manager.adapters` had to move with it.
"""
from __future__ import annotations

import inspect
from dataclasses import dataclass
from enum import Enum

from .audit import _SECRET_SHAPED
from .model import ModelError, Runtime, _identifier

# Sec. 5.2's list, in the order the program gives it. One contract, one order:
# a conformance report that reorders the calls is a report nobody can diff.
ADAPTER_CALLS = (
    "discover_capabilities",
    "validate_host",
    "ensure_image",
    "create_runner",
    "observe_runner",
    "mark_drain",
    "cancel_or_timeout",
    "destroy_runner",
    "prove_cleanup",
    "report_receipts",
    "rollback_configuration",
)

# Calls that change something on the host. Each one must be idempotent or carry
# a durable operation key (Sec. 5.2), so each one takes `operation_key`.
MUTATING_CALLS = frozenset({
    "ensure_image",
    "create_runner",
    "mark_drain",
    "cancel_or_timeout",
    "destroy_runner",
    "rollback_configuration",
})

# The parameter that carries a rule, per call, beyond `operation_key`.
REQUIRED_PARAMETERS = {
    "ensure_image": "digest",
    "create_runner": "registration_ref",
    "cancel_or_timeout": "policy",
    "prove_cleanup": "instance_id",
}

# A required name is satisfied by a real named parameter only. A catch-all
# (`*args`, `**kwargs`) is not one: `**digest` accepts every keyword call while
# promising no `digest`, and `*operation_key` cannot even be passed `operation_key=`
# — the same exclusion fleet-007-01 states for `**kwargs` ("a catch-all SHALL NOT
# satisfy any of those names").
_CATCH_ALL_KINDS = (
    inspect.Parameter.VAR_POSITIONAL,
    inspect.Parameter.VAR_KEYWORD,
)

# A parameter with one of these names would mean the adapter expects the
# registration *material* rather than a reference to it. The refusal is by name
# so it fires before anything is passed.
_MATERIAL_SHAPED = frozenset({
    "credential", "credentials", "password", "registration_token", "secret",
    "token",
})


_MAX_DETAIL = 512


class AdapterContractError(ValueError):
    """An adapter, pool, or instance was refused. Names the rule, never a value."""


class ErrorKind(str, Enum):
    """Sec. 5.2's typed errors, exactly. An adapter may not invent a ninth."""

    INVALID_DESIRED_STATE = "invalid_desired_state"
    UNAVAILABLE_HOST = "unavailable_host"
    REGISTRATION_FAILURE = "registration_failure"
    RUNTIME_FAILURE = "runtime_failure"
    CLEANUP_FAILURE = "cleanup_failure"
    CAPACITY_EXHAUSTION = "capacity_exhaustion"
    POLICY_DENIAL = "policy_denial"
    UNKNOWN_STATE = "unknown_state"


class AdapterError(Exception):
    """A typed adapter failure. The kind is an `ErrorKind`, never its spelling.

    `detail` is dropped rather than recorded when it matches the credential
    shape this package already refuses in audit reasons and receipt details:
    the failure of an authenticated call is exactly where the credential ends up
    in a message, and a diagnostic must not become the leak.
    """

    def __init__(self, kind: ErrorKind, detail: str = "") -> None:
        if not isinstance(kind, ErrorKind):
            raise AdapterContractError(
                "adapter_error.kind: must be an ErrorKind ("
                + ", ".join(k.value for k in ErrorKind)
                + "); a string that spells one is still a string"
            )
        if not isinstance(detail, str):
            raise AdapterContractError("adapter_error.detail: must be a string")
        if len(detail) > _MAX_DETAIL:
            raise AdapterContractError(
                f"adapter_error.detail: at most {_MAX_DETAIL} characters"
            )
        if detail and _SECRET_SHAPED.search(detail):
            raise AdapterContractError(
                "adapter_error.detail: looks like it carries a credential; the "
                "value is withheld, not echoed"
            )
        self.kind = kind
        self.detail = detail
        text = f"{kind.value}" + (f": {detail}" if detail else "")
        super().__init__(text)

    def __repr__(self) -> str:  # pragma: no cover - exercised by one assertion
        return f"AdapterError(kind={self.kind.value!r}, detail={self.detail!r})"


def classify(exc: Exception) -> AdapterError:
    """An unexpected exception as a runtime failure, by type and not by message.

    An arbitrary exception's message is uncontrolled text from a CLI, a
    library, or a shell; recording it is how a token that was passed on a
    command line ends up in a log. The type is the part that is safe to keep.
    """

    if isinstance(exc, AdapterError):
        return exc
    return AdapterError(ErrorKind.RUNTIME_FAILURE, type(exc).__name__)


@dataclass(frozen=True)
class AdapterContract:
    """What a candidate adapter satisfied. The runtime is the pool's, not a guess."""

    runtime: Runtime
    calls: tuple[str, ...] = ADAPTER_CALLS

    def __post_init__(self) -> None:
        if not isinstance(self.runtime, Runtime):
            raise AdapterContractError(
                "adapter_contract.runtime: must be a Runtime, not "
                f"{type(self.runtime).__name__}"
            )
        if tuple(self.calls) != ADAPTER_CALLS:
            raise AdapterContractError(
                "adapter_contract.calls: must be exactly the eleven Sec. 5.2 "
                "calls, in order"
            )


def _parameters_of(member) -> dict[str, inspect.Parameter]:
    try:
        return dict(inspect.signature(member).parameters)
    except (TypeError, ValueError) as exc:  # builtins, C callables, partials
        raise AdapterContractError(
            f"adapter: signature cannot be inspected ({type(exc).__name__})"
        ) from None


def check_contract(candidate, *, runtime: Runtime) -> AdapterContract:
    """Check a candidate against Sec. 5.2 without calling anything it defines.

    Every problem found is reported in one refusal. A fresh adapter is usually
    missing several members, and a checker that stops at the first turns one
    review into six.
    """

    if not isinstance(runtime, Runtime):
        raise AdapterContractError(
            f"adapter.runtime: must be a Runtime, not {type(runtime).__name__}"
        )
    if candidate is None:
        raise AdapterContractError("adapter: must be an object, not None")

    # An adapter serves exactly one runtime, and it says which one as a value
    # rather than as the result of a call — a call would be a guess performed
    # by the checker, and a podman adapter handed a docker pool is a wiring
    # error that should fail before a container exists.
    declared = getattr(candidate, "runtime", None)
    if not isinstance(declared, Runtime):
        raise AdapterContractError(
            "adapter.runtime: must be a Runtime declared on the adapter, not "
            f"{type(declared).__name__}"
        )
    if declared is not runtime:
        raise AdapterContractError(
            f"adapter: serves {declared.value!r} but the pool requires "
            f"{runtime.value!r}"
        )

    missing: list[str] = []
    not_callable: list[str] = []
    wrong_signature: list[str] = []

    for name in ADAPTER_CALLS:
        member = getattr(candidate, name, None)
        if member is None:
            missing.append(name)
            continue
        if not callable(member):
            not_callable.append(f"{name} ({type(member).__name__})")
            continue

        parameters = _parameters_of(member)
        required = []
        if name in MUTATING_CALLS:
            required.append("operation_key")
        if name in REQUIRED_PARAMETERS:
            required.append(REQUIRED_PARAMETERS[name])
        for wanted in required:
            parameter = parameters.get(wanted)
            if parameter is None:
                wrong_signature.append(f"{name}: no parameter named {wanted!r}")
            elif parameter.kind in _CATCH_ALL_KINDS:
                wrong_signature.append(
                    f"{name}: parameter {wanted!r} is a catch-all and does not "
                    "satisfy the contract"
                )

        if name == "create_runner":
            for suspicious in sorted(set(parameters) & _MATERIAL_SHAPED):
                wrong_signature.append(
                    f"create_runner: parameter {suspicious!r} asks for "
                    "registration material; the contract carries "
                    "registration_ref"
                )

    if missing or not_callable or wrong_signature:
        problems = []
        if missing:
            problems.append("missing: " + ", ".join(missing))
        if not_callable:
            problems.append("not callable: " + ", ".join(not_callable))
        if wrong_signature:
            problems.append("; ".join(wrong_signature))
        raise AdapterContractError(
            f"adapter: does not satisfy the {runtime.value} contract — "
            + " | ".join(problems)
        )

    return AdapterContract(runtime=runtime)


def _identifier_checked(value: str, field: str) -> None:
    """The model's identifier rule, reported as this module's refusal type."""

    try:
        _identifier(value, field)
    except ModelError as exc:
        raise AdapterContractError(str(exc)) from None


def _digest(value: str, field: str) -> None:
    """One definition of a digest inside this module, used by every value.

    The three refusals are distinct because the mistakes are: a tag is a mutable
    name, a reference already carries a repository, and anything else is not a
    digest at all.
    """

    if not isinstance(value, str) or not value:
        raise AdapterContractError(f"{field}: must be sha256:<64 lowercase hex>")
    if "@" in value:
        raise AdapterContractError(
            f"{field}: must be the bare digest, not a reference — the repository "
            "is added by image_reference()"
        )
    if not value.startswith("sha256:"):
        # Anything that is not a digest and not a reference is a name: a tag
        # (`:2.337.0`, `latest`) or a word that means nothing at all. Both are
        # refused as names, because a name is the thing an attacker re-points.
        raise AdapterContractError(
            f"{field}: {value!r} is a tag, and a tag is mutable — it cannot pin "
            "an image; use sha256:<64 lowercase hex>"
        )
    if len(value) != len("sha256:") + 64:
        raise AdapterContractError(f"{field}: must be sha256:<64 lowercase hex>")
    if any(character not in "0123456789abcdef" for character in value[len("sha256:"):]):
        raise AdapterContractError(f"{field}: must be sha256:<64 lowercase hex>")

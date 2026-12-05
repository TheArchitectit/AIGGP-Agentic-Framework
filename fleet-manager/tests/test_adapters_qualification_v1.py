# spec: fleet-007-01, fleet-007-02
"""Qualification controls for how the adapter checker reads parameters.

The sealed DG-02 review (batch 010, row DG02-U-116) measured the defect these
controls exist to keep closed: a synthetic adapter whose required `digest` or
`registration_ref` name is a catch-all keyword parameter (`**digest`) was
ACCEPTED as satisfying that required name, while an unnamed `**kwargs` adapter
was refused. fleet-007-01's "a catch-all signature" scenario excludes
catch-alls outright — "a catch-all `**kwargs` SHALL NOT satisfy any of those
names" — and the same exclusion applies to `*args` standing in for a name a
caller must be able to pass by keyword.

Every contract control here reads signatures only. The generated methods raise
if they are ever entered, so a control that passes proves the checker read
shape and called nothing. The required names are derived from the real
contract (MUTATING_CALLS, REQUIRED_PARAMETERS) and pinned against a literal
list, so a drift in either direction is a named failure rather than a silent
re-scope. One fleet-007-02 control closes the diagnostic the existing suite
does not assert: an unknown-kind refusal must name the eight valid kinds.
"""
import sys
import unittest
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG_ROOT))

from fleet_manager.adapters import (  # noqa: E402
    ADAPTER_CALLS,
    MUTATING_CALLS,
    REQUIRED_PARAMETERS,
    AdapterContractError,
    AdapterError,
    ErrorKind,
    check_contract,
)
from fleet_manager.model import Runtime  # noqa: E402

EXPECTED_TEST_COUNT = 9

# Every (call, required name) pair the contract checks, pinned literally. The
# first control proves the derivation equals this list, so editing the contract
# without editing this file is a failure and not a smaller test.
PINNED_PAIRS = (
    ("cancel_or_timeout", "operation_key"),
    ("cancel_or_timeout", "policy"),
    ("create_runner", "operation_key"),
    ("create_runner", "registration_ref"),
    ("destroy_runner", "operation_key"),
    ("ensure_image", "digest"),
    ("ensure_image", "operation_key"),
    ("mark_drain", "operation_key"),
    ("prove_cleanup", "instance_id"),
    ("rollback_configuration", "operation_key"),
)


def _required_names(call: str) -> list:
    names = []
    if call in MUTATING_CALLS:
        names.append("operation_key")
    if call in REQUIRED_PARAMETERS:
        names.append(REQUIRED_PARAMETERS[call])
    return names


def _build(signature: str):
    namespace = {}
    exec(
        f"def method({signature}):\n"
        "    raise AssertionError('the checker called a method')\n",
        namespace,
    )
    return namespace["method"]


def _method(call: str, target: str, kind: str):
    """A real method for `call` whose `target` parameter has the given shape.

    Built as source and exec'd, so the parameter kinds are the interpreter's
    own and cannot drift from what a hand-written adapter would present. Every
    body raises: nothing here may be called by the checker.
    """

    others = [name for name in _required_names(call) if name != target]
    others_named = "".join(f", {name}=None" for name in others)
    others_keyword_only = "".join(f"{name}=None, " for name in others)
    if kind == "catch_all_keyword":
        if others_keyword_only:
            return _build(f"self, *, {others_keyword_only}**{target}")
        return _build(f"self, **{target}")
    if kind == "catch_all_positional":
        return _build(f"self, *{target}{others_named}")
    if kind == "positional_or_keyword":
        return _build(f"self, {target}{others_named}")
    if kind == "keyword_only":
        return _build(f"self, *, {target}=None, {others_keyword_only}".rstrip(", "))
    raise ValueError(kind)


def _method_all_catch_all(call: str):
    """One method for `call` whose every required name is a catch-all.

    A Python function cannot carry two `**` catch-alls, so the first required
    name rides as `*args` and the rest as `**kwargs` — the two kinds a named
    parameter is never allowed to be.
    """

    names = _required_names(call)
    if not names:
        return getattr(_Baseline, call)
    if len(names) == 1:
        return _build(f"self, **{names[0]}")
    return _build(f"self, *{names[0]}, **{names[1]}")


class _Baseline:
    """A conforming adapter whose eleven calls raise if entered."""

    runtime = Runtime.PODMAN

    def discover_capabilities(self):
        raise AssertionError("the checker called a method")

    def validate_host(self, host):
        raise AssertionError("the checker called a method")

    def ensure_image(self, digest, *, operation_key):
        raise AssertionError("the checker called a method")

    def create_runner(self, registration_ref, *, operation_key):
        raise AssertionError("the checker called a method")

    def observe_runner(self, instance_id):
        raise AssertionError("the checker called a method")

    def mark_drain(self, instance_id, *, operation_key):
        raise AssertionError("the checker called a method")

    def cancel_or_timeout(self, instance_id, policy, *, operation_key):
        raise AssertionError("the checker called a method")

    def destroy_runner(self, instance_id, *, operation_key):
        raise AssertionError("the checker called a method")

    def prove_cleanup(self, instance_id):
        raise AssertionError("the checker called a method")

    def report_receipts(self):
        raise AssertionError("the checker called a method")

    def rollback_configuration(self, revision, *, operation_key):
        raise AssertionError("the checker called a method")


def _variant(overrides: dict):
    """One adapter carrying `overrides` of (call -> method) on the baseline."""

    namespace = dict(vars(_Baseline))
    namespace.update(overrides)
    return type("Variant", (), namespace)()


class TestCatchAllKindsNeverSatisfyARequiredName(unittest.TestCase):
    def test_the_derived_pairs_are_exactly_the_pinned_contract(self) -> None:
        derived = tuple(sorted(
            {(call, "operation_key") for call in MUTATING_CALLS}
            | {(call, name) for call, name in REQUIRED_PARAMETERS.items()}
        ))
        self.assertEqual(PINNED_PAIRS, derived)

    def test_a_catch_all_keyword_parameter_never_satisfies_a_required_name(self) -> None:
        for call, target in PINNED_PAIRS:
            with self.subTest(call=call, parameter=target):
                adapter = _variant({call: _method(call, target, "catch_all_keyword")})
                with self.assertRaises(AdapterContractError) as caught:
                    check_contract(adapter, runtime=Runtime.PODMAN)
                message = str(caught.exception)
                self.assertIn(call, message)
                self.assertIn(repr(target), message)
                self.assertNotIn("no parameter named", message)

    def test_a_var_positional_parameter_never_satisfies_a_required_name(self) -> None:
        for call, target in PINNED_PAIRS:
            with self.subTest(call=call, parameter=target):
                adapter = _variant({call: _method(call, target, "catch_all_positional")})
                with self.assertRaises(AdapterContractError) as caught:
                    check_contract(adapter, runtime=Runtime.PODMAN)
                message = str(caught.exception)
                self.assertIn(call, message)
                self.assertIn(repr(target), message)
                self.assertNotIn("no parameter named", message)

    def test_every_required_name_satisfied_only_by_catch_alls_is_one_naming_refusal(self) -> None:
        adapter = _variant({
            call: _method_all_catch_all(call) for call in ADAPTER_CALLS
        })
        with self.assertRaises(AdapterContractError) as caught:
            check_contract(adapter, runtime=Runtime.PODMAN)
        message = str(caught.exception)
        for call, target in PINNED_PAIRS:
            with self.subTest(call=call, parameter=target):
                self.assertIn(call, message)
                self.assertIn(repr(target), message)

    def test_an_unnamed_catch_all_satisfies_none_of_the_required_names(self) -> None:
        adapter = _variant({
            call: _build("self, **kwargs") for call in ADAPTER_CALLS
        })
        with self.assertRaises(AdapterContractError) as caught:
            check_contract(adapter, runtime=Runtime.PODMAN)
        message = str(caught.exception)
        for call, target in PINNED_PAIRS:
            with self.subTest(call=call, parameter=target):
                self.assertIn(call, message)
                self.assertIn(repr(target), message)

    def test_the_refusal_of_a_catch_all_shape_reads_shape_and_calls_nothing(self) -> None:
        adapter = _variant({
            call: _method_all_catch_all(call) for call in ADAPTER_CALLS
        })
        with self.assertRaises(AdapterContractError) as caught:
            check_contract(adapter, runtime=Runtime.PODMAN)
        self.assertNotIsInstance(caught.exception, AssertionError)


class TestConcreteSignaturesStillSatisfy(unittest.TestCase):
    def test_a_named_parameter_satisfies_in_both_named_kinds(self) -> None:
        for call, target in PINNED_PAIRS:
            for kind in ("positional_or_keyword", "keyword_only"):
                with self.subTest(call=call, parameter=target, kind=kind):
                    adapter = _variant({call: _method(call, target, kind)})
                    contract = check_contract(adapter, runtime=Runtime.PODMAN)
                    self.assertEqual(ADAPTER_CALLS, contract.calls)


class TestTypedFailureDiagnostics(unittest.TestCase):
    """fleet-007-02's scenarios at the two diagnostics the review left open."""

    def test_an_unknown_kind_refusal_names_every_valid_kind(self) -> None:
        for bad in ("runtime_failure", "reticulated", None, 3):
            with self.subTest(kind=bad):
                with self.assertRaises(AdapterContractError) as caught:
                    AdapterError(bad)
                message = str(caught.exception)
                for kind in ErrorKind:
                    self.assertIn(kind.value, message)


class TestSuiteFloor(unittest.TestCase):
    def test_this_suite_runs_all_of_its_tests(self) -> None:
        discovered = unittest.defaultTestLoader.loadTestsFromModule(
            sys.modules[__name__])
        self.assertEqual(EXPECTED_TEST_COUNT, discovered.countTestCases())


if __name__ == "__main__":
    unittest.main()

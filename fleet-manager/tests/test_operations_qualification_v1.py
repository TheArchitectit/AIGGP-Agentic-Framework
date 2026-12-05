# spec: fleet-005-01, fleet-005-02, fleet-005-03, fleet-005-04, fleet-005-05
"""DG-02 qualification controls for the typed operation boundary.

These are behavioral controls against the real ``operations`` module. The
headline control is ordering: every parameter *name* is inspected before any
parameter *value*, so a forbidden name is named even when its own value, or an
earlier value, is malformed. The enrollment-migration control reads the
options the script's ``case`` statement actually accepts, not only the options
its comment block advertises.
"""
import re
import sys
import unittest
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG_ROOT))

from fleet_manager.model import Runtime  # noqa: E402
from fleet_manager.operations import (  # noqa: E402
    RUNNER_ENROLL_MIGRATION,
    AgentCapabilities,
    AgentReceipt,
    Evidence,
    Operation,
    OperationKind,
    OperationLedger,
    OperationRefused,
    ReceiptOutcome,
    Subject,
    SubjectKind,
    permit,
)

ENROLL_SCRIPT = PKG_ROOT.parent / "scripts" / "runner-enroll.sh"
STAMP = "2026-10-24T06:00:00Z"
LATER = "2026-10-24T06:05:00Z"
DIGEST = "sha256:" + "ab" * 32
OTHER_DIGEST = "sha256:" + "cd" * 32
CREATE_PARAMETERS = (
    ("registration_ref", "ref:registration-1"),
    ("runner_name", "runner-a"),
    ("pool_id", "pool-a"),
)
CAPS = AgentCapabilities(
    adapters=frozenset({Runtime.PODMAN}),
    operations=frozenset({OperationKind.CREATE_RUNNER}),
)


def _subject(kind: SubjectKind = SubjectKind.RUNNER, name: str = "runner-a") -> Subject:
    return Subject(kind=kind, subject_id=name)


def _operation(
    kind: OperationKind = OperationKind.CREATE_RUNNER,
    *,
    key: str = "op-1",
    host: str = "host-a",
    subject: Subject | None = None,
    parameters: tuple[tuple[str, str], ...] = (),
) -> Operation:
    return Operation(
        operation_key=key,
        host_id=host,
        kind=kind,
        subject=subject if subject is not None else _subject(),
        issued_at=STAMP,
        parameters=parameters,
    )


def _receipt(*, digest: str = DIGEST) -> AgentReceipt:
    return AgentReceipt(
        operation_key="op-1",
        host_id="host-a",
        outcome=ReceiptOutcome.COMPLETED,
        finished_at=LATER,
        evidence=Evidence(digest=digest, location="sha256/ab/log"),
    )


def _accepted_long_options(source: str) -> set[str]:
    """Long options in the script's argument-parsing ``case`` statement."""
    return set(re.findall(
        r"^\s*(?:-[A-Za-z]\|)?(--[a-z][a-z0-9-]*)\)", source, re.MULTILINE
    ))


class TestForbiddenNamesBeforeValues(unittest.TestCase):
    """fleet-005-01: names are inspected before any value is read."""

    def test_a_forbidden_name_is_refused_before_an_earlier_value_is_validated(self) -> None:
        with self.assertRaises(OperationRefused) as caught:
            _operation(
                OperationKind.MARK_DRAIN,
                parameters=(("reason", "x" * 513), ("command", None)),
            )
        message = str(caught.exception)
        self.assertIn("command", message)
        self.assertIn("remote shell", message)
        # Neither the malformed earlier value nor its length diagnostic leaks.
        self.assertNotIn("x" * 32, message)
        self.assertNotIn("512", message)

    def test_every_forbidden_name_is_named_with_a_non_string_value(self) -> None:
        for name in (
            "command", "cmd", "argv", "args", "shell", "script", "exec",
            "entrypoint", "env", "environment", "stdin", "sh", "bash",
            "commands", "stdout",
        ):
            with self.subTest(name=name):
                with self.assertRaises(OperationRefused) as caught:
                    _operation(
                        OperationKind.DESTROY_RUNNER,
                        parameters=((name, None),),
                    )
                message = str(caught.exception)
                self.assertIn(name, message)
                self.assertIn("remote shell", message)

    def test_a_forbidden_name_is_named_even_when_the_pair_is_malformed(self) -> None:
        for pair in (("command",), ("command", None, "extra")):
            with self.subTest(pair=pair):
                with self.assertRaises(OperationRefused) as caught:
                    _operation(
                        OperationKind.DESTROY_RUNNER,
                        parameters=(pair,),
                    )
                message = str(caught.exception)
                self.assertIn("command", message)
                self.assertIn("remote shell", message)

    def test_a_permitted_name_with_a_non_string_value_is_still_refused(self) -> None:
        with self.assertRaises(OperationRefused) as caught:
            _operation(
                OperationKind.MARK_DRAIN,
                parameters=(("reason", None),),
            )
        self.assertIn("must be a string", str(caught.exception))


class TestCapabilityQualification(unittest.TestCase):
    """fleet-005-02: deny by default, runtime presence, separate policy."""

    def test_an_allowlisted_operation_still_needs_an_installed_runtime(self) -> None:
        operation = _operation(
            OperationKind.CREATE_RUNNER, parameters=CREATE_PARAMETERS
        )
        capabilities = AgentCapabilities(
            operations=frozenset({OperationKind.CREATE_RUNNER})
        )
        with self.assertRaises(OperationRefused) as caught:
            permit(operation, capabilities)
        self.assertIn("no runtime adapter", str(caught.exception))

    def test_observation_is_not_a_free_action(self) -> None:
        operation = _operation(OperationKind.OBSERVE_RUNNER)
        with self.assertRaises(OperationRefused) as caught:
            permit(operation, CAPS)
        self.assertIn("not in this agent's allowlist", str(caught.exception))


class TestReferenceAndBoundQualification(unittest.TestCase):
    """fleet-005-03: references only, and bounded values/details."""

    def test_an_evidence_location_beyond_the_cap_is_refused(self) -> None:
        with self.assertRaises(OperationRefused) as caught:
            Evidence(digest=DIGEST, location="x" * 513)
        self.assertIn("exceeds", str(caught.exception))

    def test_a_registration_reference_must_be_opaque(self) -> None:
        with self.assertRaises(OperationRefused) as caught:
            _operation(parameters=(
                ("registration_ref", "registration-1"),
                ("runner_name", "runner-a"),
                ("pool_id", "pool-a"),
            ))
        self.assertIn("ref:<name>", str(caught.exception))


class TestReceiptQualification(unittest.TestCase):
    """fleet-005-04: one receipt per issued key, first answer stands."""

    def test_a_conflicting_receipt_leaves_the_first_receipt_standing(self) -> None:
        ledger = OperationLedger()
        ledger.issue(_operation(parameters=CREATE_PARAMETERS), CAPS)
        first = ledger.record(_receipt())
        with self.assertRaises(OperationRefused) as caught:
            ledger.record(_receipt(digest=OTHER_DIGEST))
        self.assertIn("the first answer is the answer", str(caught.exception))
        self.assertIs(first, ledger.receipt("op-1"))
        self.assertEqual(DIGEST, ledger.receipt("op-1").evidence.digest)


class TestAuthoritativeReceiptQualification(unittest.TestCase):
    """fleet-005-05: built by the manager; read-only work has none."""

    def test_a_read_only_operation_produces_no_authoritative_receipt(self) -> None:
        ledger = OperationLedger()
        capabilities = AgentCapabilities(
            adapters=frozenset({Runtime.PODMAN}),
            operations=frozenset({OperationKind.OBSERVE_RUNNER}),
        )
        ledger.issue(_operation(OperationKind.OBSERVE_RUNNER, key="op-obs"),
                     capabilities)
        with self.assertRaises(OperationRefused) as caught:
            ledger.record(AgentReceipt(
                operation_key="op-obs",
                host_id="host-a",
                outcome=ReceiptOutcome.REJECTED,
                finished_at=LATER,
            ))
        self.assertIn("nothing to attest", str(caught.exception))
        with self.assertRaises(OperationRefused) as caught:
            ledger.authoritative_receipt(
                "op-obs", receipt_id="rcpt-obs", issued_at=LATER
            )
        self.assertIn("no receipt was recorded", str(caught.exception))

    def test_every_option_the_enrollment_script_accepts_is_migrated(self) -> None:
        if not ENROLL_SCRIPT.exists():
            self.skipTest("scripts/runner-enroll.sh is not in this tree")
        accepted = _accepted_long_options(ENROLL_SCRIPT.read_text(encoding="utf-8"))
        self.assertTrue(accepted, "the argument-parsing case was not found")
        self.assertEqual(accepted, set(RUNNER_ENROLL_MIGRATION))

    def test_a_newly_accepted_option_is_named_as_uncovered(self) -> None:
        if not ENROLL_SCRIPT.exists():
            self.skipTest("scripts/runner-enroll.sh is not in this tree")
        grown = ENROLL_SCRIPT.read_text(encoding="utf-8") + (
            '\n        --future-option) FUTURE="$2"; shift 2 ;;\n'
        )
        uncovered = _accepted_long_options(grown) - set(RUNNER_ENROLL_MIGRATION)
        self.assertEqual({"--future-option"}, uncovered)


if __name__ == "__main__":
    unittest.main()
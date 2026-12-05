# spec: fleet-004-02, fleet-004-03, fleet-004-04, fleet-004-05
"""DG-02 qualification controls for the outbound agent channel.

The channel's provider boundary is the injected ``verifier`` callable and its
persistence boundary is one in-memory ``AgentChannel``. These controls use the
real value objects and state machine; the deterministic verifier is the same
protocol double the channel suite uses, not a mock of the code under test.
"""
import hashlib
import json
import sys
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG_ROOT))

from fleet_manager.channel import (  # noqa: E402
    AgentChannel,
    ChannelEnvelope,
    ChannelError,
    CredentialStatus,
    key_id_for,
    signed_bytes,
)

T0 = datetime(2026, 10, 24, 6, 0, tzinfo=timezone.utc)


def _key(seed: int) -> bytes:
    return bytes([seed]) * 32


def _sign(public_key: bytes, message: bytes) -> bytes:
    return hashlib.sha512(public_key + message).digest()


def _verifier(public_key: bytes, message: bytes, signature: bytes) -> bool:
    return signature == _sign(public_key, message)


def _body(value: dict) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


def _stamp(instant: datetime) -> str:
    return instant.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class ChannelQualification(unittest.TestCase):
    def enrolled(
        self,
        *,
        host: str = "ci-host-a",
        seed: int = 1,
        channel: AgentChannel | None = None,
        token_id: str = "token-ci-host-a",
    ):
        channel = channel if channel is not None else AgentChannel()
        token = channel.issue_token(
            host, ("phase1-linux",), at=T0, token_id=token_id
        )
        credential = channel.enroll(token.token_id, _key(seed), at=T0)
        return channel, credential

    def envelope(
        self,
        credential,
        *,
        sequence: int = 1,
        nonce: str = "nonce-0001",
        at: datetime = T0,
        body: dict | None = None,
    ) -> ChannelEnvelope:
        unsigned = ChannelEnvelope(
            host_id=credential.host_id,
            key_id=credential.key_id,
            sequence=sequence,
            nonce=nonce,
            issued_at=_stamp(at),
            expires_at=_stamp(at + timedelta(seconds=300)),
            body_json=_body(
                body if body is not None else {"observed_at": _stamp(at)}
            ),
            signature=bytes(64),
        )
        return replace(
            unsigned,
            signature=_sign(credential.public_key, signed_bytes(unsigned)),
        )


class TestEnrollmentQualification(ChannelQualification):
    """fleet-004-02: token binding, one-time use, secret-safe refusal."""

    def test_a_token_binds_its_host_and_pools_and_has_no_document_form(self) -> None:
        channel = AgentChannel()
        token = channel.issue_token(
            "ci-host-a", ("pool-b", "pool-a"), at=T0, token_id="token-secret"
        )
        self.assertEqual("ci-host-a", token.host_id)
        self.assertEqual(("pool-a", "pool-b"), token.pools)
        # A bearer secret has no wire/document form and never prints itself.
        self.assertFalse(hasattr(token, "to_document"))
        with self.assertRaises(TypeError):
            json.dumps(token)
        self.assertNotIn("token-secret", repr(token))
        credential = channel.enroll(token.token_id, _key(1), at=T0)
        self.assertEqual("ci-host-a", credential.host_id)

    def test_a_consumed_token_stays_consumed_after_its_credential_is_revoked(
        self,
    ) -> None:
        channel, credential = self.enrolled()
        channel.revoke("ci-host-a", credential.key_id, at=T0)
        with self.assertRaises(ChannelError) as caught:
            channel.enroll("token-ci-host-a", _key(2), at=T0)
        self.assertIn("already been used", str(caught.exception))
        self.assertNotIn("token-ci-host-a", str(caught.exception))


class TestSignatureQualification(ChannelQualification):
    """fleet-004-03: one frozen canonical profile, verified exactly."""

    def test_every_signed_field_changes_the_canonical_bytes(self) -> None:
        _, credential = self.enrolled()
        report = self.envelope(credential, body={"b": 2, "a": 1})
        mutations = {
            "host_id": "ucs04",
            "key_id": key_id_for(_key(2)),
            "sequence": 2,
            "nonce": "nonce-0002",
            "issued_at": _stamp(T0 + timedelta(seconds=1)),
            "expires_at": _stamp(T0 + timedelta(seconds=299)),
            "body_json": _body({"b": 2, "a": 3}),
        }
        for field_name, value in mutations.items():
            with self.subTest(field=field_name):
                changed = replace(report, **{field_name: value})
                self.assertNotEqual(signed_bytes(report), signed_bytes(changed))

    def test_a_report_with_any_signed_field_changed_fails_verification(self) -> None:
        channel, credential = self.enrolled()
        report = self.envelope(credential, body={"observed_at": _stamp(T0)})
        mutations = {
            "sequence": 2,
            "nonce": "nonce-0002",
            "issued_at": _stamp(T0 + timedelta(seconds=1)),
            "expires_at": _stamp(T0 + timedelta(seconds=299)),
            "body_json": _body({"observed_at": _stamp(T0), "tampered": True}),
            "signature": bytes([7]) * 64,
        }
        for field_name, value in mutations.items():
            with self.subTest(field=field_name):
                changed = replace(report, **{field_name: value})
                with self.assertRaises(ChannelError) as caught:
                    channel.accept(changed, at=T0, verifier=_verifier)
                self.assertIn("does not verify", str(caught.exception))
                self.assertIsNone(
                    channel.last_sequence("ci-host-a", credential.key_id)
                )

    def test_the_canonical_profile_is_utf8_not_ascii_escaped(self) -> None:
        _, credential = self.enrolled()
        note = "caf\u00e9"
        report = self.envelope(credential, body={"note": note})
        canonical = signed_bytes(report)
        self.assertIn(note.encode("utf-8"), canonical)
        self.assertNotIn(b"\\u00e9", canonical)


class TestReplayBoundaryQualification(ChannelQualification):
    """fleet-004-04: state advances only after verification, per channel."""

    def test_replay_state_is_scoped_to_one_in_memory_channel(self) -> None:
        # The intended persistence boundary is one AgentChannel instance. A
        # second independent channel has independent replay state; durable
        # storage is a store's duty and is not claimed here.
        first, credential = self.enrolled()
        report = self.envelope(credential)
        self.assertEqual(
            1, first.accept(report, at=T0, verifier=_verifier).sequence
        )
        second, _ = self.enrolled(channel=AgentChannel())
        self.assertEqual(
            1, second.accept(report, at=T0, verifier=_verifier).sequence
        )
        self.assertEqual(1, first.last_sequence("ci-host-a", credential.key_id))
        self.assertEqual(1, second.last_sequence("ci-host-a", credential.key_id))


class TestRotationRevocationQualification(ChannelQualification):
    """fleet-004-05: overlap is bounded; revocation is immediate."""

    def test_revoking_a_retiring_key_does_not_revoke_the_new_active_key(
        self,
    ) -> None:
        channel, current = self.enrolled()
        active, retiring = channel.rotate(
            "ci-host-a", current.key_id, _key(2), at=T0
        )
        self.assertIs(CredentialStatus.RETIRING, retiring.status)
        channel.revoke("ci-host-a", retiring.key_id, at=T0 + timedelta(seconds=1))
        at = T0 + timedelta(seconds=2)
        with self.assertRaises(ChannelError):
            channel.accept(
                self.envelope(retiring, at=at), at=at, verifier=_verifier
            )
        accepted = channel.accept(
            self.envelope(active, at=at), at=at, verifier=_verifier
        )
        self.assertEqual(active.key_id, accepted.key_id)


if __name__ == "__main__":
    unittest.main()
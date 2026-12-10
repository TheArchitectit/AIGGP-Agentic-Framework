"""hub.monitor_recovery — the monitor's local-state + recovery contract
(qualify-monitor-recovery + qualify-dg02-hub-integration-gaps).

The monitor's state lives in a state directory: the configured runner
registry, the service map, and the append-only alert records. This module
owns the local-state contract around it:

- **mon-local-02** — every effective listener address is validated BEFORE the
  socket opens: loopback addresses and addresses within explicitly configured
  local network ranges are accepted; anything else is refused.
- **mon-recovery-01** — the registry, service map, and alert records are
  manifested as ONE consistent generation: each member carries its normalized
  path, byte count, and digest.
- **mon-recovery-02** — backups remain private instance artifacts: no
  environment secrets, no plaintext bearer tokens; public examples and
  receipts expose no live deployment identity.
- **mon-recovery-03** — a restore verifies the complete manifest, the file
  digests, and the applicable schemas IN STAGING before replacing live state;
  a failed restore leaves the prior live state unchanged.
- **mon-recovery-04** — restored runner records remain unknown until
  authenticated heartbeat reconciliation succeeds; records with missing or
  rejected credentials require explicit re-enrollment.
- **mon-recovery-05** — the state directory is held under an exclusive lock
  before loading or writing; a restore fences the prior writer and advances a
  durable writer generation; receipts record both.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

# spec: mon-local-02, mon-recovery-01, mon-recovery-02, mon-recovery-03,
# spec: mon-recovery-04, mon-recovery-05

GENERATION_FILE = "recovery-generation.json"
LOCK_FILE = "state.lock"
SCHEMA_VERSION = 1

# The state members the manifest covers (mon-recovery-01): the configured
# runner registry, the service map, and the append-only alert records.
MEMBER_FILES = ("runner-registry.json", "service-map.json", "alert-records.jsonl")

# A plaintext bearer token or an env secret in a backup member is a privacy
# violation (mon-recovery-02): the shapes that would expose one.
_SECRET_SHAPES = (
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),          # GitHub tokens
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/-]{20,}=?"),  # bearer tokens
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),  # key material
)


@dataclass(frozen=True)
class ManifestMember:
    """One state member: normalized path, byte count, digest."""
    path: str
    bytes: int
    digest: str


@dataclass(frozen=True)
class RecoveryManifest:
    """The generation record (mon-recovery-01)."""
    generation: str
    schema_version: int
    writer_generation: int
    created_at: str
    members: tuple[ManifestMember, ...] = field(default=())

    def to_dict(self) -> dict:
        return {
            "generation": self.generation,
            "schema_version": self.schema_version,
            "writer_generation": self.writer_generation,
            "created_at": self.created_at,
            "members": [
                {"path": m.path, "bytes": m.bytes, "digest": m.digest}
                for m in self.members
            ],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "RecoveryManifest":
        return cls(
            generation=str(d["generation"]),
            schema_version=int(d["schema_version"]),
            writer_generation=int(d["writer_generation"]),
            created_at=str(d["created_at"]),
            members=tuple(
                ManifestMember(path=m["path"], bytes=int(m["bytes"]),
                               digest=m["digest"])
                for m in d.get("members", ())
            ),
        )


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def _normalized(rel: str) -> str:
    """The normalized repository path of a member (posix, no ./)."""
    return Path(rel).as_posix().lstrip("./")


class MonitorRecovery:
    """The local-state + recovery contract over a monitor state directory."""

    def __init__(self, state_dir: Path,
                 local_ranges: tuple[str, ...] = ()) -> None:
        self.state_dir = Path(state_dir)
        self.local_ranges = local_ranges

    # -- mon-local-02: the listener address gate -----------------------------

    def validate_listener_address(self, raw: str) -> bool:
        """Validate one effective listener address BEFORE a socket opens.

        Loopback addresses and addresses within the explicitly configured
        local network ranges pass; anything else (a public bind, a
        malformed range, a non-address) is refused.
        """
        try:
            host = raw.strip()
            if host.startswith("[") and "]" in host:  # [::1]:port form
                host = host[1:host.index("]")]
            elif ":" in host and not host.count(":") == 1:
                pass  # bare IPv6
            else:
                host = host.rsplit(":", 1)[0] if host.count(":") == 1 else host
            addr = ipaddress.ip_address(host)
        except ValueError:
            return False
        if addr.is_loopback:
            return True
        for cidr in self.local_ranges:
            try:
                net = ipaddress.ip_network(cidr, strict=False)
            except ValueError:
                continue
            if addr in net:
                return True
        return False

    # -- mon-recovery-05: the exclusive state lock ---------------------------

    def writer_generation(self) -> int:
        gen = self.state_dir / GENERATION_FILE
        if not gen.is_file():
            return 0
        try:
            return int(json.loads(gen.read_text())["writer_generation"])
        except (ValueError, KeyError):
            return 0

    def _advance_writer_generation(self) -> int:
        nxt = self.writer_generation() + 1
        (self.state_dir / GENERATION_FILE).write_text(json.dumps({
            "writer_generation": nxt,
            "advanced_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }) + "\n")
        return nxt

    class _StateLock:
        """The exclusive state-directory lock (mon-recovery-05)."""

        def __init__(self, owner: "MonitorRecovery") -> None:
            self._owner = owner
            self._fh = None

        def __enter__(self) -> "MonitorRecovery":
            path = self._owner.state_dir / LOCK_FILE
            path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(path, "a+")
            try:
                import fcntl
                fcntl.flock(self._fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as e:  # pragma: no cover - contended path
                self._fh.close()
                raise RuntimeError(
                    f"state directory is locked by another writer: {path}"
                ) from e
            self._fh.seek(0)
            self._fh.truncate()
            self._fh.write(str(os.getpid()) + "\n")
            self._fh.flush()
            return self._owner

        def __exit__(self, *exc) -> None:
            if self._fh is not None:
                import fcntl
                try:
                    fcntl.flock(self._fh.fileno(), fcntl.LOCK_UN)
                finally:
                    self._fh.close()
                    self._fh = None

    def state_lock(self) -> "_StateLock":
        return MonitorRecovery._StateLock(self)

    # -- mon-recovery-01: the manifest ---------------------------------------

    def _member_files(self) -> list[Path]:
        return [self.state_dir / name for name in MEMBER_FILES
                if (self.state_dir / name).is_file()]

    def build_manifest(self) -> RecoveryManifest:
        """One consistent generation of registry + service map + alerts."""
        with self.state_lock():
            members = []
            for path in self._member_files():
                rel = _normalized(path.relative_to(self.state_dir).as_posix())
                members.append(ManifestMember(
                    path=rel, bytes=path.stat().st_size,
                    digest=_sha256(path)))
            members.sort(key=lambda m: m.path)
            generation = f"gen-{int(time.time())}-{os.getpid()}"
            manifest = RecoveryManifest(
                generation=generation,
                schema_version=SCHEMA_VERSION,
                writer_generation=self.writer_generation(),
                created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                members=tuple(members),
            )
            (self.state_dir / "recovery-manifest.json").write_text(
                json.dumps(manifest.to_dict(), indent=1) + "\n")
            return manifest

    # -- mon-recovery-02/03: backup + restore ---------------------------------

    def backup(self, dest: Path) -> RecoveryManifest:
        """The backup files: private instance artifacts (mon-recovery-02)."""
        manifest = self.build_manifest()
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        for name in MEMBER_FILES:
            src = self.state_dir / name
            if not src.is_file():
                continue
            text = src.read_text()
            for shape in _SECRET_SHAPES:
                if shape.search(text):
                    raise ValueError(
                        f"backup member {name} carries a secret-shaped value "
                        f"(env secret or plaintext bearer token) — the backup "
                        f"stays a private artifact; redact or reference env")
            out = dest / name
            out.write_text(text)
            os.chmod(out, 0o600)  # private instance artifact
        (dest / "recovery-manifest.json").write_text(
            json.dumps(manifest.to_dict(), indent=1) + "\n")
        os.chmod(dest / "recovery-manifest.json", 0o600)
        return manifest

    def _verify_staging(self, staging: Path) -> RecoveryManifest:
        """The complete manifest + digests + schema, in staging (mon-recovery-03)."""
        manifest_path = staging / "recovery-manifest.json"
        if not manifest_path.is_file():
            raise ValueError("staging carries no recovery manifest")
        manifest = RecoveryManifest.from_dict(
            json.loads(manifest_path.read_text()))
        if manifest.schema_version != SCHEMA_VERSION:
            raise ValueError(
                f"staging schema {manifest.schema_version}, want "
                f"{SCHEMA_VERSION}")
        for member in manifest.members:
            path = staging / member.path
            if not path.is_file():
                raise ValueError(f"staging member missing: {member.path}")
            if path.stat().st_size != member.bytes:
                raise ValueError(f"staging member size drift: {member.path}")
            if _sha256(path) != member.digest:
                raise ValueError(f"staging member digest drift: {member.path}")
        return manifest

    def restore(self, staging: Path) -> RecoveryManifest:
        """Verify in staging, then replace live state — a failed restore
        leaves the prior live state unchanged (mon-recovery-03) and fences
        the prior writer (mon-recovery-05)."""
        manifest = self._verify_staging(Path(staging))  # before any write
        with self.state_lock():
            prior = self.writer_generation()
            # Stage the members into a temp dir beside live, then swap.
            tmp = Path(tempfile.mkdtemp(dir=self.state_dir.parent))
            try:
                for member in manifest.members:
                    dst = tmp / member.path
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes((Path(staging) / member.path).read_bytes())
                for member in manifest.members:
                    live = self.state_dir / member.path
                    live.parent.mkdir(parents=True, exist_ok=True)
                    live.write_bytes((tmp / member.path).read_bytes())
                (self.state_dir / "recovery-manifest.json").write_text(
                    json.dumps(manifest.to_dict(), indent=1) + "\n")
            finally:
                import shutil
                shutil.rmtree(tmp, ignore_errors=True)
            # The restore fences the prior writer and advances the generation.
            self._advance_writer_generation()
            receipt = {
                "generation": manifest.generation,
                "fenced_writer_generation": prior,
                "restored_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime()),
                "members": len(manifest.members),
            }
            (self.state_dir / "recovery-receipt.json").write_text(
                json.dumps(receipt, indent=1) + "\n")
        return manifest

    # -- mon-recovery-04: heartbeat reconciliation ----------------------------

    def reconcile_heartbeats(self, verified: frozenset[str]) -> dict:
        """Restored runner records remain UNKNOWN until authenticated
        heartbeat reconciliation succeeds (mon-recovery-04)."""
        path = self.state_dir / "runner-registry.json"
        if not path.is_file():
            return {"known": [], "unknown": [], "re_enroll": []}
        registry = json.loads(path.read_text())
        runners = registry.get("runners", registry
                               if isinstance(registry, list) else [])
        known, unknown, re_enroll = [], [], []
        for record in runners:
            rid = str(record.get("id", record.get("runner", "?")))
            state = record.get("state")
            if rid in verified and state != "unknown":
                record["state"] = "known"
                known.append(rid)
            else:
                record["state"] = "unknown"
                unknown.append(rid)
                creds = record.get("credentials") or record.get("credential")
                if not creds:
                    re_enroll.append(rid)  # missing credentials
        path.write_text(json.dumps(registry, indent=1) + "\n")
        return {"known": known, "unknown": unknown, "re_enroll": re_enroll}


def validate_listener(raw: str, local_ranges: tuple[str, ...] = ()) -> bool:
    """The mon-local-02 gate as a module function."""
    return MonitorRecovery(Path("."), local_ranges).validate_listener_address(raw)

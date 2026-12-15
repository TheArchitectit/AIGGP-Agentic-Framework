"""Offline review-controller rehearsal. No event intake, authority store or CLI.

The run and decision are simulated, not authenticated. Only the reserved test
subject is supported. A plan is never a trust decision or permission to deploy.
"""
from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path

import check_corruption as gate
import corruption_reviews as reviews
from corruption_git import committed_range_view, git_text

FIXTURE_SUBJECT = 'github:review.invalid:1234'
# Exact synthetic contents in tests/test_corruption_reviews.py, including final LF.
FIXTURE_HASHES = (
    '404173fa4ef4249d44a289beb83c1aaf60cfe8916ce758aa5e8207f8252f364c',
    'de601d61d1069b4a246b51a35aae5ffe1b5647200e5ecdc883fec969978a6f9c',
)


@dataclass(frozen=True)
class Run:
    subject_ref: str
    checkout: Path
    base: str
    head: str


@dataclass(frozen=True)
class Decision:
    subject_ref: str
    base: str
    head: str
    catalog_sha256: str
    exception_id: str
    approved_by: str
    expires_at: datetime


@dataclass(frozen=True)
class Plan:
    binding_name: str
    binding: bytes


class _Observations:
    """Collect findings without granting a match or altering the gate verdict."""
    def __init__(self):
        self.locations = []

    def match(self, path, line):
        self.locations.append((path, line))
        return None

    def check_current(self):
        # No authority is read, cached or issued in this observer.
        return None


def _check_range(event, key):
    _, path, before, after, line = key
    root = event.checkout
    if not isinstance(root, Path) or not root.is_absolute() or root.resolve() != root:
        raise ValueError('canonical checkout required')
    if not root.is_dir() or git_text(root, 'rev-parse', 'HEAD') != event.head:
        raise ValueError('checkout head differs from event')
    with committed_range_view(root, event.base, event.head) as view:
        if (reviews._blob(view, event.base, path), reviews._blob(view, event.head, path)) != (before, after):
            raise ValueError('ordered blobs differ from decision')
        # A caller-provided fixture label cannot turn arbitrary repository data
        # into rehearsal input. Only the single-file synthetic trees qualify.
        for commit, blob, expected in zip((event.base, event.head), (before, after), FIXTURE_HASHES):
            listing = view.run('ls-tree', '-z', '--full-tree', commit)
            row = f'100644 blob {blob}\texample.txt\0'.encode()
            if listing.returncode or listing.stdout != row:
                raise ValueError('fixture range must contain only the reviewed path')
            size = view.run('cat-file', '-s', blob)
            if size.returncode or int(size.stdout) > 128:
                raise ValueError('not a synthetic fixture blob')
            content = view.run('cat-file', 'blob', blob)
            if content.returncode or sha256(content.stdout).hexdigest() != expected:
                raise ValueError('not a synthetic fixture blob')
        observed = _Observations()
        with redirect_stdout(io.StringIO()):
            result = gate.scan_diff(view.diff(), {}, 1, strict_mass_rewrite=True, reviews=observed)
        if result != gate.EXIT_VIOLATIONS or observed.locations != [(path, line)]:
            raise ValueError('expected exactly one observed substitution')
    if git_text(root, 'rev-parse', 'HEAD') != event.head:
        raise ValueError('checkout changed during planning')


def _utc(value):
    if not isinstance(value, datetime) or value.utcoffset() != timedelta(0):
        raise ValueError('UTC timestamp required')
    return value.astimezone(timezone.utc)


# spec: scan-review-plan-01, scan-review-plan-02
def plan(*, event: Run, decision: Decision, catalog: bytes, now: datetime,
         lifetime: timedelta) -> Plan:
    """Return an in-memory fixture, never a file or live controller binding."""
    if event.subject_ref != FIXTURE_SUBJECT or decision.subject_ref != FIXTURE_SUBJECT:
        raise ValueError('only the reserved rehearsal subject is permitted')
    if (event.base, event.head) != (decision.base, decision.head) or event.base == event.head:
        raise ValueError('wrong event range')
    if not reviews._oid(event.base) or not reviews._oid(event.head):
        raise ValueError('full object IDs required')
    if not isinstance(catalog, bytes) or not 0 < len(catalog) <= reviews.LIMIT:
        raise ValueError('invalid catalog size')
    digest = sha256(catalog).hexdigest()
    if decision.catalog_sha256 != digest:
        raise ValueError('catalog was changed')
    grants = reviews._catalog(catalog)
    if len(grants) != 1:
        raise ValueError('exactly one synthetic grant required')
    key, grant = next(iter(grants.items()))
    record = json.loads(catalog)['exceptions'][0]
    if (key[0] != event.subject_ref or grant.identity != decision.exception_id
            or record['approving_authority'] != decision.approved_by
            or record['owner'] == decision.approved_by):
        raise ValueError('decision identity or independent authority mismatch')
    now = _utc(now)
    if not isinstance(lifetime, timedelta) or not timedelta(seconds=1) <= lifetime <= timedelta(minutes=15):
        raise ValueError('invalid requested lifetime')
    expires = min(now + lifetime, _utc(decision.expires_at), grant.end)
    if not grant.start <= now < expires:
        raise ValueError('decision or grant outside validity interval')
    _check_range(event, key)
    checkout = str(event.checkout)
    payload = {
        'api_version': reviews.BINDING_TYPE, 'checkout': checkout,
        'subject_ref': event.subject_ref, 'base': event.base, 'head': event.head,
        'issued_at': now.isoformat().replace('+00:00', 'Z'),
        'expires_at': expires.isoformat().replace('+00:00', 'Z'),
        'catalog_sha256': digest,
    }
    return Plan(sha256(os.fsencode(checkout)).hexdigest() + '.json',
                json.dumps(payload, sort_keys=True, separators=(',', ':')).encode())

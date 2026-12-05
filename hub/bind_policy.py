# // spec: mon-local-01
"""hub.bind_policy — the local-only listener contract (mon-local-01).

The hub SHALL bind to loopback or LAN addresses only and SHALL expose no
internet-facing listener. This module ENFORCES that at the server boundary
(`hub.server.create_server` calls `make_http_server` here), fail-closed:

  * loopback is always allowed (127.0.0.0/8, ::1);
  * a LAN address is allowed only inside an EXPLICITLY configured allowed
    range (HUB_ALLOWED_LAN_RANGES / Config.allowed_lan_ranges), and a range
    that would cover non-local space is refused as misconfiguration;
  * wildcard ("", "*", "0.0.0.0", "::"), public/global, invalid and
    UNRESOLVED binds are refused with a named reason before any socket is
    created — a listener that cannot be proven local never opens.

DNS: a bind NAME is resolved (A + AAAA) through `resolver` (socket.getaddrinfo
by default — real host resolution). Every answer must be allowed; a name that
answers with even one non-local address is refused, so a DNS record cannot
smuggle a public bind alongside a local one. The listener is bound to the
RESOLVED LITERAL (pinned at startup): a later DNS change can make the hub
unreachable (fail-closed) but can never re-point or widen a running listener;
every restart re-resolves and re-checks.

IPv4 and IPv6 are both classified (a v4-mapped v6 literal is judged as its
v4 address). A resolved IPv6 literal binds an AF_INET6 listener.
"""
from __future__ import annotations

import ipaddress
import socket
from http.server import ThreadingHTTPServer

# Addresses that are local by definition: loopback plus the private / ULA /
# link-local space a "LAN range" may cover. A configured range must lie
# entirely inside these; a range reaching public space is refused.
_LOCAL_SUPERNETS = tuple(ipaddress.ip_network(c) for c in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "::1/128", "fc00::/7", "fe80::/10",
))

_WILDCARDS = frozenset({"", "*", "0.0.0.0", "::", "0:0:0:0:0:0:0:0"})


class BindPolicyError(ValueError):
    """A refused bind, with the refusal in the message (named, value-free)."""


def _norm(addr: ipaddress._BaseAddress) -> ipaddress._BaseAddress:
    """Judge a v4-mapped v6 literal as its v4 address (one policy, both spellings)."""
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        return addr.ipv4_mapped
    return addr


def _is_loopback(addr) -> bool:
    return _norm(addr).is_loopback


def _in_lans(addr, lan_ranges: list) -> bool:
    normed = _norm(addr)
    return any(normed.version == net.version and normed in net
               for net in lan_ranges)


def parse_lan_ranges(spec) -> list:
    """Parse the explicitly configured allowed LAN ranges (CIDR or single
    address). Every range must lie entirely inside local space; a range that
    covers anything public is refused as misconfiguration — otherwise the
    'allowed LAN ranges' knob would be a public-listener switch."""
    if spec is None:
        return []
    if isinstance(spec, str):
        items = [s for s in (p.strip() for p in spec.split(",")) if s]
    else:
        items = list(spec)
    out = []
    for raw in items:
        text = str(raw).strip()
        try:
            net = (ipaddress.ip_network(text, strict=False)
                   if "/" in text else
                   ipaddress.ip_network(_norm(ipaddress.ip_address(text))))
        except ValueError as exc:
            raise BindPolicyError(
                f"allowed LAN range {text!r} is not an address or CIDR "
                f"block") from exc
        if not any(net.version == sup.version and net.subnet_of(sup)
                   for sup in _LOCAL_SUPERNETS):
            raise BindPolicyError(
                f"allowed LAN range {text!r} covers non-local addresses — "
                f"only loopback, private, ULA or link-local space may be "
                f"allowed")
        out.append(net)
    return out


def _allowed(addr, lan_ranges: list) -> bool:
    return _is_loopback(addr) or _in_lans(addr, lan_ranges)


def resolve_bind_host(host: str, lan_ranges=None,
                      resolver=socket.getaddrinfo) -> str:
    """Return the literal address to bind, or raise BindPolicyError (fail-closed).

    `resolver(host, None)` must return getaddrinfo-shaped tuples; it is a seam
    so DNS-answer and DNS-change behavior is testable deterministically while
    literal inputs and real names (localhost) exercise the real resolver.
    """
    ranges = parse_lan_ranges(lan_ranges)
    if isinstance(host, str) and host.strip().lower() in _WILDCARDS:
        raise BindPolicyError(
            "refusing a wildcard bind (mon-local-01): the hub binds loopback "
            "or an explicitly configured LAN address only, never every "
            "interface")
    text = str(host).strip()
    if not text:
        raise BindPolicyError(
            "refusing an empty bind host (mon-local-01): wildcard by another "
            "name")
    try:
        literal = _norm(ipaddress.ip_address(text.strip("[]")))
    except ValueError:
        literal = None
    if literal is not None:
        if not _allowed(literal, ranges):
            raise BindPolicyError(
                f"bind address {literal} is not loopback and not inside any "
                f"explicitly configured LAN range (mon-local-01) — refusing a "
                f"non-local listener")
        return str(literal)
    try:
        answers = resolver(text, None)
    except (socket.gaierror, OSError, UnicodeError) as exc:
        raise BindPolicyError(
            f"bind host {text!r} could not be resolved (mon-local-01): an "
            f"unresolved name is a fail-closed refusal, never a wildcard") \
            from exc
    literals = []
    for family, _type, _proto, _canon, sockaddr in answers:
        if family not in (socket.AF_INET, socket.AF_INET6):
            continue
        try:
            addr = _norm(ipaddress.ip_address(sockaddr[0].split("%")[0]))
        except ValueError as exc:
            raise BindPolicyError(
                f"bind host {text!r} resolved to an unparseable address") \
                from exc
        if addr not in literals:
            literals.append(addr)
    if not literals:
        raise BindPolicyError(
            f"bind host {text!r} resolved to no usable IPv4/IPv6 address")
    for addr in literals:
        if not _allowed(addr, ranges):
            raise BindPolicyError(
                f"bind host {text!r} resolves to {addr}, which is not "
                f"loopback and not inside any explicitly configured LAN "
                f"range (mon-local-01) — refusing a non-local listener")
    # Pin the first allowed literal: the socket binds an address, not a name,
    # so a later DNS change cannot re-point the running listener.
    return str(literals[0])


class _ThreadingHTTPServerV6(ThreadingHTTPServer):
    address_family = socket.AF_INET6


def make_http_server(host: str, port: int, handler, lan_ranges=None,
                     resolver=socket.getaddrinfo) -> ThreadingHTTPServer:
    """Resolve-and-check `host`, then bind the literal. The one server
    constructor the hub uses — enforcement cannot be routed around."""
    literal = resolve_bind_host(host, lan_ranges, resolver=resolver)
    cls = (ThreadingHTTPServer
           if ":" not in literal else _ThreadingHTTPServerV6)
    return cls((literal, port), handler)

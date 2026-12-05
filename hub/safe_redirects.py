"""Credential-safe HTTP redirects for the GitHub/GitLab transports.

Python's default ``HTTPRedirectHandler`` copies every request header to the
redirect target, including ``Authorization`` and ``PRIVATE-TOKEN``. GitHub's
log and artifact endpoints answer ``302`` to blob storage on another host,
so the default forwards the bearer off ``api.github.com`` (the ci-05 defect
measured at the consumed pin v1.4.5). This module installs a handler that
keeps credentials only while the redirect stays on the original origin
(scheme, host, effective port); a cross-origin redirect is still followed —
the body is returned — but without the credential headers.
"""
from __future__ import annotations

import urllib.parse
import urllib.request

_CREDENTIAL_HEADERS = frozenset({"authorization", "proxy-authorization", "private-token"})
_DEFAULT_PORTS = {"http": 80, "https": 443}


def _origin(url: str) -> tuple[str, str, int | None]:
    parts = urllib.parse.urlsplit(url)
    scheme = parts.scheme.lower()
    return scheme, (parts.hostname or "").lower(), parts.port or _DEFAULT_PORTS.get(scheme)


def _drop_credentials(request: urllib.request.Request) -> None:
    for bag in (request.headers, request.unredirected_hdrs):
        for key in [name for name in bag if name.lower() in _CREDENTIAL_HEADERS]:
            del bag[key]


class SameOriginRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow redirects, but never carry credentials to another origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and _origin(req.full_url) != _origin(newurl):
            _drop_credentials(new)
        return new


_opener = urllib.request.build_opener(SameOriginRedirectHandler())


def urlopen(request: urllib.request.Request, timeout: float):
    """Drop-in for ``urllib.request.urlopen`` with credential-safe redirects."""
    return _opener.open(request, timeout=timeout)
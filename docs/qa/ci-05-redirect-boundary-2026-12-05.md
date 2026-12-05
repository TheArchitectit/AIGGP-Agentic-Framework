# ci-05 — credential-safe redirects (2026-12-05)

**Requirement (rad-gateway `ci-identity`):** *A credential is not forwarded
off `api.github.com`* — when `GET /actions/jobs/{id}/logs` answers `302` to
blob storage, the request to that host carries **no `Authorization` header**
and the log body is returned; a same-host redirect still authenticates.

**Defect (confirmed at the consumed pin v1.4.5):** every in-tree
authenticated transport delegated redirects to `urllib.request.urlopen`,
whose default `HTTPRedirectHandler` copies request headers — including
`Authorization` and `PRIVATE-TOKEN` — to the redirect target regardless of
host. Found by rad-gateway's ci-05 probes
(`tests/tooling/test_ci_identity_token_contract.py`, two
`expectedFailure` probes) and fixed here upstream.

## Red-first receipts

`tests/test_redirect_credentials.py` exercises each transport against real
loopback servers (a 302 origin and a recording target):

- Pre-fix run (`docs/qa/logs/ci-05-redirect-red-2026-12-05.txt`): **5 failed,
  1 passed** — the bearer/`PRIVATE-TOKEN` arrived at the cross-origin target
  for `hub/github_client.py`, `scripts/fleet-app-enroll.py`,
  `scripts/artifact_hygiene.py`, `hub/forge/api.py`, and `hub/alerts.py`;
  the same-origin keep-half passed.
- The enroll transport's first red run hit a test-harness import error
  (module not registered in `sys.modules`), so its leak was re-proven
  separately against the pre-fix script from git
  (`docs/qa/logs/ci-05-enroll-redirect-red-2026-12-05.txt`): the target
  observed `Authorization: 'Bearer secret-token'`.
- Post-fix run (`docs/qa/logs/ci-05-redirect-green-2026-12-05.txt`):
  **6 passed**.

## Fix

`hub/safe_redirects.py` installs a `SameOriginRedirectHandler`. It follows
redirects normally but strips `authorization`, `proxy-authorization`, and
`private-token` from the redirected request whenever the target origin
(scheme, host, effective port) differs from the request's origin. The body
is still returned; only the credential is withheld. Same-origin redirects
keep the credential (the keep-half is asserted).

Wired into every authenticated transport in the tree:

| Transport | Credential header |
|---|---|
| `hub/github_client.py` | `Authorization` |
| `hub/alerts.py` (3 call sites) | `Authorization` |
| `hub/forge/api.py` | `PRIVATE-TOKEN` |
| `scripts/fleet-app-enroll.py` | `Authorization` |
| `scripts/artifact_hygiene.py` | `Authorization` |

`scripts/fleet_drill.py` and `scripts/spec-fleet-classify.py` also call
`urlopen` but send no credentials (audited, not changed).

## Verification

- `tests/test_redirect_credentials.py`: 6/6 green (cross-origin drop for
  all five transports + same-origin keep).
- Full suite: see the release evidence for the v1.4.6 candidate.
- Downstream: rad-gateway's two `expectedFailure` ci-05 probes flip to
  unexpected-success on the fixed pin; they become the regression tests
  when the pin is bumped.

## Release

Ships in AIGGP v1.4.6 (patch). Consumers: bump the pin and re-run the
ci-05 probes; `ci-05` traceability in rad-gateway then closes.
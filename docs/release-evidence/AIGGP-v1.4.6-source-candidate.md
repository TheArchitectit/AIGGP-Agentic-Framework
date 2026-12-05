# AIGGP v1.4.6 source candidate evidence

**Qualified source:** fix commit
`3921744b58868d2cafbef4a4579e5459fa92de64` (ci-05 redirect boundary),
released as tag `v1.4.6` →
`96af77a0f8d0358df9a4c073076c00404567cc57` (the tag commit; VERSION 1.4.6,
CHANGELOG folded by `scripts/deploy.sh`).

**Purpose:** close the ci-05 credential boundary at the consumed pin —
*a credential is not forwarded off `api.github.com`* (rad-gateway
`ci-identity`). v1.4.5's authenticated transports followed redirects with
Python `urllib`, whose default handler copies `Authorization` (and
`PRIVATE-TOKEN`) to the redirect target regardless of host. GitHub's
log/artifact endpoints answer `302` to blob storage on another host, so the
bearer crossed the boundary. rad-gateway confirmed the defect at the pin
with two `expectedFailure` probes (2026-12-04).

## Behavioral scope

`hub/safe_redirects.py` installs a `SameOriginRedirectHandler`: redirects are
followed and the body returned, but `authorization`, `proxy-authorization`
and `private-token` are stripped whenever the target origin (scheme, host,
effective port) differs from the request's origin. Same-origin redirects
keep the credential.

| Transport | Credential header |
|---|---|
| `hub/github_client.py` | `Authorization` |
| `hub/alerts.py` (3 call sites) | `Authorization` |
| `hub/forge/api.py` | `PRIVATE-TOKEN` |
| `scripts/fleet-app-enroll.py` | `Authorization` |
| `scripts/artifact_hygiene.py` | `Authorization` |

`scripts/fleet_drill.py` and `scripts/spec-fleet-classify.py` also call
`urlopen` but send no credentials (audited, unchanged).

## Red-first receipts

`tests/test_redirect_credentials.py` (6 tests) exercises each transport
against real loopback servers:

- Pre-fix (`docs/qa/logs/ci-05-redirect-red-2026-12-05.txt`): **5 failed,
  1 passed** — the credential arrived at the cross-origin target for all
  five transports; the same-origin keep-half passed.
- The enroll transport's first red run hit a test-harness import error, so
  its leak was re-proven against the pre-fix script from git
  (`docs/qa/logs/ci-05-enroll-redirect-red-2026-12-05.txt`): the target
  observed `Authorization: 'Bearer secret-token'`.
- Post-fix (`docs/qa/logs/ci-05-redirect-green-2026-12-05.txt`): **6 passed**.
- `tests/test_hub_token_lifetime.py` patch targets moved from
  `urllib.request.urlopen` to the safe-opener seam (14/14 with the redirect
  suite).

## Gate evidence (at the release commit)

- Full suite: **2299 passed, 221 subtests passed** (194.58s, Python 3.14.10).
- `guardrails-scan`: pattern scan clean (59 non-blocking warnings);
  `semantic-scan`: clean.
- `regression_check --staged --pre-commit`: no potential regressions; 0 over
  hard limit (10 pre-existing oversize warnings).
- `gen-checksums`: **168 checksums** verified (includes the new
  `hub/safe_redirects.py`).
- `schema-health-check`: SKIPPED (no database configured) — recorded as a
  skip, not a pass.
- Failure registry: `FAIL-ff7a00e6` (regression pattern
  `urllib\.request\.urlopen` scoped to the five transport files).

## Release pipeline

`bash scripts/deploy.sh 1.4.6`: clean tree → gate suite → schema skip →
VERSION 1.4.5 → 1.4.6 + CHANGELOG fold → commit `96af77a` → annotated tag
`v1.4.6` → tag confirmed on remote → no artifact contract (skip) →
tag-only publish → GitHub release created:
<https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases/tag/v1.4.6>.

## Downstream adoption (rad-gateway)

- Pin bumped `2900c59e` (v1.4.5) → `96af77a0` (v1.4.6) in
  `.github/workflows/{ci,devgate-gates,drift-scan}.yml`.
- The two ci-05 drop probes flipped to **unexpected success** at the fixed
  pin; their `expectedFailure` markers were removed and they are now
  regression tests. The same-host keep-half probe was corrected to a true
  same-origin redirect (one loopback server), matching the reference
  helper's scheme/host/port comparison.
- Contract suites: **10/10 OK**, no expected failures
  (`scripts/ci_identity_contract_tests.sh`).
- R-ci05-1 (upstream defect) RESOLVED. R-ci05-2 (marker convention) remains:
  `ci-05: UNCOVERED (mode=advisory)` by design — the implementing code lives
  in the pin/infra-info (key-02 precedent).
- Receipt: `openspec/changes/2026-12-02-gap-ci-05/evidence-2026-12-05.md`
  in rad-gateway.
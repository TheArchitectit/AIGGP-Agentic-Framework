# Qualify exact historical secret dispositions

## Why

The full-history gitleaks sweep found 42 historical matches that are known
synthetic hub-auth stimuli or archived OAP conformance material. The existing
rule-plus-path disposition shape is intentionally broad for legacy findings,
but using it for these historical-only records would silently cover a future
finding at the same path. A separate, exact historical form is needed.

## What changes

- Add an explicit `scope: history` disposition form requiring the exact rule,
  repository-relative path, full source commit SHA and one or more source
  lines.
- Keep legacy rule-plus-path entries unchanged, while making malformed,
  partial, duplicate and unsupported history records fail before scanning.
- Record only reviewed synthetic hub-auth and archived OAP fixture/vector
  occurrences; never record matched values or treat the records as current or
  future path exclusions.

## Impact

The secret-scan matcher, its public redacted report contract, the repository
secret disposition data, focused negative controls, and this evidence package.
No scanner rule, path class, test-file suppression, workflow, or secret value
is changed.

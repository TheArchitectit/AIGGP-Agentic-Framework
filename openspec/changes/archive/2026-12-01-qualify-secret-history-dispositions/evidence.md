# Evidence: exact historical secret dispositions

## Source classification

On 2026-12-01, the immutable full-history gitleaks report was reproduced at
the reviewed source and independently classified from the redacted location
report. The corresponding hosted check is the [official AIGGP secret-scan
job](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46734617153/job/142954998794).
The 42 previously uncovered matches are all synthetic or public conformance data:
13 hub-auth test stimuli, 16 OAP `idempotency_key` fixture occurrences, and 13
OAP `canonical_bytes_hex` public conformance vectors. The archived OAP vector
blobs were verified byte-identical; the two earlier fixture revisions differ
only in four unrelated body digest fields and one signature field. No matched value is
stored in this repository or emitted in the receipts.

Each new allowlist row is bound to the full immutable source SHA and exact
source line(s). The legacy rows remain unchanged. The full scanner source and
the disposition rows therefore distinguish a reviewed historical occurrence
from any current or future finding at the same path.

## Commands and results

| Check | Result |
| --- | --- |
| `gitleaks version` | `8.30.1` from the checksum-verified temporary scanner directory |
| `python3 --version` | `Python 3.12.10` from the process-scoped shim |
| `scripts/secret-scan.sh --all` | PASS; 84 findings total, 84 dispositioned, 0 uncovered; 41 entries matched |
| `scripts/secret-scan.sh --range HEAD^..HEAD` | PASS; 34 findings total, 34 dispositioned, 0 uncovered; non-applicable rows remained visible as scope-local stale notices |
| `python -m pytest -q tests/test_secret_scan_history.py` | PASS; 16 tests |

The all-history and range scans used Git Bash with the pinned gitleaks 8.30.1
binary and the repository's checksum-verifiable Python 3.12.10 shim. The
public scan report retains only rule, path, line and the existing twelve-
character commit prefix. The matcher internally uses the full SHA solely for
history disposition comparison.

## Independent replay

On December 1, 2026, an independent run verified the Windows Gitleaks 8.30.1 binary against the executable in the publisher’s checksum-verified archive. The archive SHA-256 was `d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e`. Scanning each of the six immutable source commits with redaction reproduced all 42 rule, path, commit and line locations from the hosted report.

The all-ref sweep reported 84 findings, 84 covered and zero uncovered. All 41 disposition entries matched. The candidate range beginning at `e29bbe238cb2505a48bbb8fb3e02a61645182ee8` reported 34 findings, all covered. Both scans exited zero.

A disposable repository then reintroduced the historical synthetic `tests/test_hub_operator_auth.py` at its original path with the reviewed rules, line numbers and file bytes. The working-tree scan exited 1 with nine uncovered findings. After committing that same file under a new revision, the range scan exited 1 with eighteen uncovered findings across the new commit and working tree. Reports contained only the rule, path, line and abbreviated commit.

## Negative controls

The focused suite proves that another line, commit, rule or path; a path
prefix; a working-tree finding; an uppercase or short SHA; empty, non-positive
or duplicate lines; partial history fields; legacy fields mixed into a history
row; unsupported scope; duplicate history identity; and mixed stale rows all
fail closed or remain visibly stale as applicable. The suite also proves that
legacy rule-plus-path rows retain their existing behavior and that the report
does not carry scanner `Secret`, `Match`, or full SHA fields.

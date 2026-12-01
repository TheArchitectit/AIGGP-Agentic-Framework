# Evidence: archive artifact integrity candidate

## Immutable source and byte identity

The reviewed `DG02-U-154` row is line 10 in the batch-013 disposition. At
source commit `c1311159e5c13f44c1bc514713c6578d57cb5065`,
`fleet-manager/fleet_manager/auth.py` resolves independently to public Git
blob `39ae0d31478e935128e379a19dfe670d4cb2d3b7`. The unarchived disposition
and the archive-rehearsal disposition are byte-identical and both hash to
`bd3b5e58b645dc0d1af786a21bd3d6865c520c9ebac7d593ce5066932b9966c8`.
No matched value is stored here.

## Commands and results

| Check | Result |
| --- | --- |
| Pinned Gitleaks version | `8.30.1`; Python `3.12.10`; Windows Git Bash |
| Focused suite | **26 passed, 1 skipped** (`tests/test_secret_scan_history.py`) |
| Full-history secret scan | **PASS**; 84 findings, 84 allowlisted, 0 uncovered; 41 entries matched |
| `HEAD^..HEAD` secret scan | **PASS**; 34 findings, 34 allowlisted, 0 uncovered; 21 entries matched in this narrow scope |
| OpenSpec `1.14.3 validate --all --strict` | **PASS**; 95 passed, 0 failed |
| OpenSpec index | **PASS**; `scripts/spec_index.py --check` |
| Script checksums | **PASS**; 164 checksums match |
| Pattern scan | **PASS**; 0 blocking findings, 54 pre-existing warnings |
| Marker traceability | **ADVISORY**; 274/322 requirements covered, 48 repository-wide uncovered |

## Reversible archive rehearsal

Two disposable checkout fixtures were run with the real pinned Gitleaks
binary. The archived-path fixture plus the candidate allowlist exited **0**
with one working-tree finding allowlisted. The reverse/unarchived-path fixture
with the same candidate exited **3** before scanning because the required
archived file was absent. The real DG-02 checkout and signed artifacts were
not moved or changed.

The activation JSON is outside this repository in the separately supplied
sibling activation-patch handoff; its machine-specific path is intentionally
omitted from repository evidence.
Digest validation is performed at allowlist preflight and again at finding
match time; this candidate does not claim snapshot isolation or serialization
against a concurrent writer after the final read.

On **2026-12-01**, `openspec validate --archived --strict` was also run on the
repository and reported **53 passed / 10 failed**. Those ten failures are pre-existing
historical packages with incomplete legacy task boxes; this candidate adds no
archived package and does not claim that repository-wide historical gate is
green.

## Rehearsal boundaries

The symlink negative control was skipped on this Windows host because pytest
could not create a symlink. The implementation still rejects symlinks and
resolved paths outside the checkout, and the missing/changed/noncanonical
controls exercised the fail-closed path. The rehearsal exercised synthetic fixtures in an isolated checkout. The rehearsal kept its allowlist changes outside the original checkout. The physical archive qualification below records the subsequent activation.

## Independent Linux acceptance

On December 1 the lead reviewer replayed the two scanner fixture suites on
Linux from a Git archive that retained the tracked Unix file modes. All 51
tests passed, including the symlink refusal that Windows skipped. The
process ran without network access, with a read-only container root and
a disposable temporary filesystem.

```sh
python -m pytest -q tests/test_secret_scan_history.py tests/test_secret_scan.py
```

## Physical archive qualification on December 1

The DG-02 package was archived with the repository-pinned OpenSpec CLI. The lead verified all 289 preexisting immutable Git blob identities and 163 preexisting relative links after relocation. The original batch and aggregate dispositions retain their signed bytes. Their prior occurrences are bound to the exact historical commit and line. Their archived working-tree entries require the observed file hash, rule, path and line.

The local public-history checkout used pinned Gitleaks 8.30.1 and the same working tree for these three runs. The pushed-range comparison started at `cb9b3fb90b860e25f9be58ed3602f15fd0c6b475`. All 44 distinct allowlist entries matched in the all-refs scan.

| Scan scope | Observations | Reviewed observations | Uncovered |
| --- | ---: | ---: | ---: |
| Working tree | 36 | 36 | 0 |
| Committed range and working tree | 38 | 38 | 0 |
| All local public refs and working tree | 88 | 88 | 0 |

A fresh full checkout can run `bash scripts/secret-scan.sh --tree`, `bash scripts/secret-scan.sh --range cb9b3fb90b860e25f9be58ed3602f15fd0c6b475..HEAD` and `bash scripts/secret-scan.sh --all`. The inventory depends on the public refs present at scan time. The acceptance condition is zero uncovered findings.

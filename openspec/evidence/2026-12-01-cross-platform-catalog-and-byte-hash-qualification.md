# Cross-platform catalog and byte-hash qualification

**Date:** 2026-12-01
**Scope:** Markdown catalog path ordering, DG-02 raw disposition evidence,
and checked-out source line endings.

## Changes

- Catalog path collections use case-sensitive POSIX path strings as sort keys,
  so generated links keep the same order on Windows and Linux.
- `.gitattributes` applies `text=auto eol=lf` to numbered DG-02 batch paths,
  preserving binary artifacts, and LF checkout rules to the checksum-verified
  Python, shell, and MJS sources under `scripts/` and `hub/`.
- `tests/test_spec_catalog.py` covers opposite-case sibling names through the
  public catalog renderer. `tests/test_dg02_batch_attributes.py` compares raw
  SHA-256 bytes for every batch disposition against its batch manifest and
  checks the applicable checkout attributes.

## Local evidence

At `53108d0`, the generated index reordered four rows in a Windows checkout.
The raw disposition hashes for batches 001, 012 and 013 differed from their
manifests there. All 13 dispositions matched when hashed as Git blobs.
An LF checkout also reproduced the [upstream checksum failure](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46208318762)
for `scripts/game_regression.py`.

After the fix, `python scripts/spec_index.py --check` matched the committed
index. The raw SHA-256 of each of the 13 disposition files matched its
manifest. Regenerating the checksum manifest covered the post-release script
edit and the catalog ordering fix. `python scripts/gen-checksums.py verify`
accepted all 164 entries in the qualification checkout.

Python 3.12 on Windows ran
`python -m pytest -q tests/test_spec_catalog.py tests/test_dg02_batch_attributes.py tests/test_gen_checksums.py`.
Thirteen tests passed. One POSIX-only filename test skipped on Windows.
`scripts/regression_check.py --all` reported no potential regressions and no
blocking file-size or scope errors; its existing oversize warnings remain.
`scripts/spec_index.py --repo . --check` passed.

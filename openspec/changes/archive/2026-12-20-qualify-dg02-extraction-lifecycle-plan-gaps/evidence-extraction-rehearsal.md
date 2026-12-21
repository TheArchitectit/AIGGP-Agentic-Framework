# Required extraction scan | 1 December 2026

Task 1.2 qualifies the current Phase B rehearsal for `repo-005-02`. A missing Node executable now produces an explicit failure and exit 1 after collection. A scanner exit other than zero also fails the rehearsal. Previously a missing executable could leave the final result green. The failure registry records `FAIL-611db273`.

## Reproduction and results

The [tested source commit](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/commit/57f95b7c7e7ee8739e91bbd470e393c80ff40f90) has tree `37bfa08a73920112caab477f334ddbdbf9beb343` and parent `53108d07184bbc81c199b985d01c0c419d9a2643`. The rehearsal script blob is `0a2164975ca03b6cd6209a182f427c13449a2969`, the contract test blob is `7c265b1428669502bca8bfb44fc2e3bb9403edf2`, and the repository scanner blob is `562ee1afd209016fcc2988f92c5c20a9ffbe4b65`. The runs used disposable Windows workspaces, Python 3.12.10, pytest 8.4.2 and Node 24.22.3.

```sh
python -m pytest -q fleet-manager/tests/test_contracts_v1.py
python fleet-manager/scripts/extraction_rehearsal.py --source . --keep
```

| Control | Phase A | Phase B | Final result |
| --- | --- | --- | --- |
| Full source, native Node on PATH | Extracted package tests exited 0 | Boundary absent, 2,173 core tests collected, repository scanner exited 0 | Exit 0, OK |
| Full source, only the PATH entry supplying Node removed | Extracted package tests exited 0 | Boundary absent, 2,173 core tests collected, explicit missing-Node diagnostic, no scan | Exit 1, FAIL |
| Disposable CLI source, scanner returns 7 | Extracted fixture passed | One core test collected, scan exited 7 | Exit 1, FAIL |

The missing-runtime control used an absolute Python executable, confirmed that Git was available and that `shutil.which("node")` returned `None`. The separate positive and missing-runtime public CLI fixtures used the same entry point. All 27 tests in the contract module passed on the normal host. An independent package replay from the 44 extracted files passed with both a Node-only PATH (423 passed, two skipped) and an empty PATH (421 passed, four skipped). The two additional skips require a real Node executable; the missing-Node case ran.

## Workspace identities

The canonical positive run verified every source blob using its Git object ID before extraction. The digest below is SHA-256 of sorted manifest lines encoded as UTF-8: `<lowercase file SHA-256><two spaces><relative POSIX path><LF>`. The manifest covers regular files and excludes Git and Python test caches. Phase B was compared to the entire source manifest with the `fleet-manager/` subtree removed.

| Canonical workspace | Files | Manifest SHA-256 |
| --- | ---: | --- |
| Source | 1,764 | `3942088ef91adbb31fd72fc20d417d98eae972d3b27721b002eba68c05d920e1` |
| Phase A | 44 | `18931e287598750a5bd313d8d1a60192a31854f681314d97f55a03c8929de7a0` |
| Phase B | 1,723 | `d29d65d988047e6ca1caa0beaa43a1a95e198a850f2289f193ec98d8309d57e5` |

The independent missing-Node run used the Windows newline-converted source with the same rehearsal, test and scanner blobs after line-ending normalization. Its Phase B contained 1,723 files. Its manifest digest was `ca685748d694408bd02f15aebf3495106cafaf290cf2b2cd566d0b1605add608`, computed over sorted UTF-8 relative paths, a NUL, the 32 raw file digest bytes and LF per file, excluding the project’s ignored cache directories.

## Checksum correction and remaining scope

Commit `19f2fba8015b887e44d252652487f846740570e9` changed the shipped `scripts/game_regression.py` after its recorded checksum was generated. The manifest now records the actual Git blob's SHA-256, `bcfdc7ade7b1a79361da24cee1e9db0afb02044d7276eb9a360d3d022cdd837a`. All 164 shipped checksums matched the canonical source. Windows newline conversion changes checkout hashes.

This closes the current Phase B behavioral task. The undeclared-import and invocation-path controls remain in tasks 1.1 and 1.3. Historical implementation provenance, row-specific accepted evidence bundles, and canonical ledger transitions remain separate. All 182 ledger rows retain their existing status.

## Gates checked during integration

The generated evidence index must match the committed catalog (spec-state-07). Windows originally reordered four existing catalog rows because it compared path objects without case sensitivity. Catalog listings now sort by repository-relative POSIX path strings. A mixed-case fixture verifies the rendered links. Regeneration adds the new extraction receipt to the owning change's row.

The failure registry references the published fixing commit. The open-item detector also found two expired reviews. The [prior accepted OpenSpec](../archive/2026-11-20-add-open-item-gates/tasks.md) and commit `5c85ca0` already implement both choices. On 1 December the evidence-claim gate accepted the abstract method and rejected an ordinary unimplemented method. The rotation gate accepted the five reviewed non-secret groups and rejected a fixture without a determination and an overdue unrevoked control. The [triage history](../../../docs/open-items-triage.jsonl) records both fixes and preserves the earlier deferrals.

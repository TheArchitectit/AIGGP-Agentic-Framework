# Sprint plan — archive artifact integrity disposition

**Status:** completed. The acceptance record documents the physical archive and the three scan scopes. The implementer owns only the
scanner candidate and synthetic controls. The lead owns the independent audit
and any future archive relocation.

## Scope and dependency

The input is the DG-02 archive rehearsal: `DG02-U-154` line 10 contains the
public Git blob identifier for `fleet-manager/fleet_manager/auth.py`. The
source commit is `c1311159e5c13f44c1bc514713c6578d57cb5065`; its blob is
`39ae0d31478e935128e379a19dfe670d4cb2d3b7`. The reviewed disposition's raw
bytes are byte-identical before and after rehearsal and hash to
`bd3b5e58b645dc0d1af786a21bd3d6865c520c9ebac7d593ce5066932b9966c8`.

## Sequence

| Sprint | Owner | Exit |
| --- | --- | --- |
| S1 — baseline | Lead | Confirm the unarchived checkout, immutable row, source blob and candidate hash. |
| S2 — implement | Writer/Luna | Deliver the optional matcher/schema and synthetic positive/negative controls. |
| S3 — audit | Independent session | Recompute raw bytes, inspect path containment and replay history-vs-tree boundaries. |
| S4 — handoff | Lead/DG-02 owner | Accept the candidate or keep it inert; only the owner may perform physical archive relocation and activate the allowlist patch. |

No local result promotes DG-02 requirements, changes signed artifacts, or
proves a public merge/archive operation.

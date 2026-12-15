## Why

Archiving a change moved disposition paths away from the trees that introduced reviewed findings. Full-history scans still report those original paths.

## What Changes

- Preserve verified historical locations independently of archive paths.
- Exercise the production matcher with an isolated historical fixture entry.
- Leave scanning scope, matcher behavior and existing legacy entries unchanged.

## Impact

Only the secret-history-dispositions contract and its reviewed data and regression tests are in scope. Independent approval is pending.

## Typed source coordinates
A new history-only disposition may use `source_path` rather than `path`. Current paths and historical source coordinates are distinct. The two spellings cannot coexist. Legacy working-tree records still require `path`. Both review tools report either spelling.

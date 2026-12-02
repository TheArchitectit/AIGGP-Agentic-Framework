# Design

`MARKER` already parses C-style `// spec:` comments, and `collect_markers` already discovers markers by file extension through `SCAN_EXTS`. Add `.go` to that allowlist and to the independent coherence evaluator allowlist. Do not add a new comment grammar or change directory and symlink exclusions. Exercise the shared discovery through `spec_traceability.py` and `spec_gap_scan.py` and the coherence evaluator; include separate implementation and `_test.go` fixtures, excluded-path negatives, and require all three consumers to agree.

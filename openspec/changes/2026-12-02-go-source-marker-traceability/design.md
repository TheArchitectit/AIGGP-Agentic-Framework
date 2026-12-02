# Design

`MARKER` already parses C-style `// spec:` comments, and `collect_markers` already discovers markers by file extension through `SCAN_EXTS`. Add only `.go` to that allowlist. Do not add a new comment grammar or change directory and symlink exclusions. Exercise the real shared discovery through `spec_traceability.py` and `spec_gap_scan.py`; include separate implementation and `_test.go` fixtures and require the two consumers to agree.

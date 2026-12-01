# Historical secret-scan dispositions

The framework gate maintainer owns changes to the matcher and the redacted report. The [December 1 qualification](../../changes/archive/2026-12-01-qualify-secret-history-dispositions/evidence.md) records the six historical revisions and the results of independent scans.

| Published requirement | Evidence for a change |
| --- | --- |
| [`scan-history-01`](../../specs/secret-history-dispositions/spec.md#requirement-history-only-dispositions-are-exact) | Run the pinned scanner against the named historical commit. Repeat against a different commit and a working tree containing the same fixture at the same line. Record the rule, location, scope and exit status. |
| [`scan-history-02`](../../specs/secret-history-dispositions/spec.md#requirement-disposition-validation-fails-closed) | Exercise incomplete, duplicate and overlapping entries against the gate. Confirm malformed configuration fails before scanning and an unmatched disposition remains visible in the full-history report. |
| [`scan-history-03`](../../specs/secret-history-dispositions/spec.md#requirement-working-tree-artifact-dispositions-are-byte-bound) | Replay exact file bytes, path, rule, line and scope on the archived fixture. |
| [`scan-history-04`](../../specs/secret-history-dispositions/spec.md#requirement-artifact-validation-fails-closed-without-widening-old-forms) | Repeat the malformed, duplicate, changed and symlink controls. Check the independent [qualification](../../changes/archive/2026-12-01-qualify-archive-artifact-integrity/evidence.md). |

The Luna implementer runs the focused tests and the named Git ranges. An independent reviewer replays synthetic controls in a disposable checkout and checks the redacted report. The lead records the accepted scope and routes any unresolved locations to the maintainer. [Sprint assignments](../../SPRINTS.md)

# Every gate is a script (gate-script-01)

## Why

The 2026-12-10 census answered the user's question ("do all gates even have
scripts?") with a hard no: 41 workflow steps carry no script at all, and
~30 of them are real gates — benchmark corpora, mutation batteries, scanner
fixture suites, count parity, test-count floors, the credential pair gate,
the schemas-in-image gate, the release-verify gate — living only as YAML
shell. A gate that exists only inline cannot report through the uniform
report, cannot be run locally, and cannot be audited outside CI. The
gate-report contract (gate-report-01..03) reached the 24 script gates; this
change reaches the inline ones.

## What Changes

- Adds `gate-script-01`: every gate SHALL live as a scripts/ entry that
  reports through the uniform report; the workflow SHALL call the script.
  The gate's logic is byte-for-byte the CI step it came from — only its
  location and its reporting change.
- The 28 inline gate instances are promoted to `scripts/lane/*.sh` (the
  divergent shared steps keep per-workflow variants; the workflow-level
  `${{ }}` interpolations move to `env:`). The report wrapper degrades
  gracefully: the enforcement never depends on the reporter (a fixture that
  copies the gate without the reporter still gets the verdict — the report
  is a note, never a different exit code).
- The setup steps (installs, checkouts, pinned-scanner provisioning) stay
  inline — they are provisioning, not gates.

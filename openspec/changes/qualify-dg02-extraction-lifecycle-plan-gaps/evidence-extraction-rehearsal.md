# Extraction rehearsal evidence update

## Scope

This update addresses only the missing-Node control for `repo-005-02`. It does
not close the extraction qualification task, change the baseline DG-02 ledger,
or claim accepted historical provenance for rows `DG02-U-145` through
`DG02-U-147`.

## Change under review

`fleet-manager/scripts/extraction_rehearsal.py` now treats the Phase B
guardrails scan as required. If `node` is unavailable, the rehearsal emits an
explicit diagnostic and returns a Phase B failure instead of printing a
visible skip and ending `OK`. When Node is available, the existing scan command
and success path are unchanged. The focused contract tests cover both branches
and assert that the missing-runtime branch does not invoke the scanner.

## Proof recorded in this branch

- Missing-Node control: `fleet-manager/tests/test_contracts_v1.py` patches the
  public CLI's `PATH` to a disposable directory and verifies the real process
  exits 1, reports the nonempty Phase B collection, and emits the runtime
  diagnostic.
- Normal-success control: the same test module runs the public CLI with the
  installed Node executable and a disposable scan script; it verifies exit 0,
  the nonempty Phase B collection, the scan exit 0 line, and the final `OK`.
- Nonzero-scan control: the same public CLI run uses a disposable scan script
  that exits 7 and verifies rehearsal exit 1, the scan exit 7 line, and the
  final `FAIL`.
- Focused native result: `python -m pytest fleet-manager/tests/test_contracts_v1.py -q` produced `27 passed` in the review environment. The two Node-present controls are explicitly skipped, with a clear reason, when Node is unavailable; the missing-Node control remains unconditional.
- Full extracted-workspace Phase A/Phase B receipts, the nonempty core
  collection from the repository source, the exact workspace manifests, and
  independent replay remain to be collected by the auditor. The focused
  fixture uses only synthetic paths and one-line test/scan controls; it does
  not establish the full-catalog result.

## Failure-registry binding

The observed vacuous-green defect is append-recorded as `FAIL-611db273` in
`.guardrails/failure-registry.jsonl`, scoped to
`fleet-manager/scripts/extraction_rehearsal.py`. Its regression pattern covers
the former visible-skip branch, and the CLI controls above are the prevention
tests.

## Canonical checksum repair

Independent verification of the base after source commit `19f2fba` found one
checksum drift: `scripts/game_regression.py` was listed as
`08b96182eaadb54bcb320ea60123d311760f960c1ac8ce171b6e1bf41340b708`, while the
SHA-256 of its canonical Git blob bytes is
`bcfdc7ade7b1a79361da24cee1e9db0afb02044d7276eb9a360d3d022cdd837a`. The
manifest entry was corrected to the canonical value. Checkout line endings
were not used. The checksum verifier should be rerun by the lead against the
staged tree; this repair is unrelated to the extraction behavior change.

## Remaining controls

Task 1.2 remains open until the rehearsal is run in isolated extracted
workspaces with the exact manifests and receipts retained. Rows 145–147 remain
`UNPROVEN`; this focused fix alone does not establish historical provenance,
requirement-specific bundles, expected digests, or a ledger transition.

# Sprint plan — GPU hybrid workflow

## Boundary

This is a framework procedure proposal, not a GPU project or a qualification.
The writer may change only this package, the dedicated procedure doc, the
contract test and its floor row, plus the generated OpenSpec surfaces required
by the regeneration ceremony. No consumer GPU run is authorized or claimed by
this change.

## Sequence

1. **Contract** — keep the five requirements in the change-local spec delta
   until the change is ready to archive. State which requirements the
   procedure-contract tests actually bind and which end-to-end behaviors remain
   NOT_RUN.
2. **Test** — run `python3 -m pytest -q tests/test_gpu_hybrid_workflow.py`;
   record the exact SHA and result. A prose contract test is not a GPU run and
   does not close the second-host scenario.
3. **Audit** — a different session reviews the candidate diff, closure cells,
   tests and evidence at the exact candidate SHA. Record findings and verdict
   in this package's evidence file; no self-acceptance.
4. **Regenerate** — after resolving closure states and recording their ledger
   transitions in the same diff, run `python3 scripts/regenerate_openspec.py
   --root .`. Resolve all named manual steps; do not hand-edit generated index,
   proof or checksum outputs.
5. **Lead review** — run the required project gates at the candidate HEAD and
   record red rows as red. The lead decides whether the change is ready to land.
6. **Consumer confirmation** — each adopting GPU project names its own host
   pair and re-runs on the second host at its exact final landed SHA. Until
   that artifact exists, the second-host scenario stays NOT_RUN.

## Acceptance receipts

- Strict OpenSpec validation of this change-local spec.
- Focused procedure-contract test result at the candidate SHA.
- Independent audit report at the candidate SHA.
- Regenerator output and gate reports at the reviewed HEAD.
- Consumer-specific two-host receipt, only if/when a consumer performs that
  work; it is not a prerequisite that this framework change fabricate.

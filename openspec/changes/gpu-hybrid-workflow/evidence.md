# Evidence — GPU hybrid workflow contract

## Focused command

- Command: `python3 -m pytest -q tests/test_gpu_hybrid_workflow.py`
- Base/run citation: candidate commit recorded in `openspec/state-ledger.jsonl`
  when this change lands.
- Observed: three structural contract tests passed. They verify that the
  proposal/procedure ids agree, the provisional closure assessment distinguishes
  WIRED from NOT_RUN, and the spec delta retains the stated contract
  boundaries.

## Evidence boundary

This is evidence for the package's documentation and binding structure only.
It is not evidence that a GPU loop was executed, that CI ran concurrently with
one, or that a second-host run occurred. No GPU command was run for this
framework change. `gpu-hybrid-second-host-05` remains `NOT_RUN` until an
adopting consumer records both host runs at the exact final landed SHA.

## Independent audit

The first independent audit returned REQUEST-CHANGES and identified false
EXERCISED cells, missing state-ledger rows, an invalid delta section, stale
index/proof surfaces, an aggregate-floor regression, and a prose-only
verification risk. The writer has corrected the package format and closure
assessment, restored the documented floor calculation, and kept the contract
tests unmarked so they do not mechanically promote requirements to EXERCISED.
A fresh independent audit at the exact candidate SHA is required before lead
approval.

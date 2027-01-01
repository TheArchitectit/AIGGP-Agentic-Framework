# Evidence — GPU hybrid workflow contract

## Focused command

- Command: `python3 -m pytest -q tests/test_gpu_hybrid_workflow.py`
- Candidate run: `python3 -m pytest -q tests/test_gpu_hybrid_workflow.py` passed
  3 tests at commit `b52047196238d010a0a3a8423f1009e72842423a`. This run is a
  structural contract check only.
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
verification risk. A second audit found five proof bindings absent, no state
rows, a writer-sealed acceptance claim, a stale run SHA and unrelated floor
changes. Those findings are being reconciled. This file does not claim an
independent audit acceptance; a fresh reviewer decision at the exact candidate
SHA is required before any auditor-owned evidence bundle is sealed.

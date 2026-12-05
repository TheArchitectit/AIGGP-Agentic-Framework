# Qualify coh-eval, coh-rt and coh-dec evidence gaps

## Why

The sealed DG-02 aggregate disposition
([dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl))
records eighteen UNPROVEN rows never covered by any previous lane:
`coh-eval-01..06` (DG02-U-026..031), `coh-rt-01..07` (DG02-U-032..038) and
`coh-dec-01..05` (DG02-U-039..043). For the coh-eval rows (and coh-rt-03/04)
the cited diffs change no named behavioral test module from the owning
specification or prior discovery; for eleven rows the aggregate test run
"does not establish a row-bound behavior receipt"; for seven rows
"module-level success is not an isolated row-specific behavioral receipt";
every row also lacks an accepted requirement-specific evidence bundle with
an expected digest.

Reading the named test modules first-hand showed clause-level gaps the
cited suites never assert: the ledger-accounting scenario (exactly one entry
per planned assertion; summary equals tallies), the declared-inputs-only
clauses (undeclared path escapes, undeclared decoy locations, undeclared
captured facts), the evidence-manifest-digest half of deterministic
evaluation, the outcome-preservation clause of enforcement policy, the
non-grantee secret clause, the supported-version naming in the exit-40
envelope, the exit-code/decision single-valuedness, the error-class (not
violation-count) promotion-block reason and the findings sort chain.

## What Changes

- New row-bound behavioral controls in three family-named test modules
  (`tests/test_coh_eval_qualification.py`,
  `tests/test_coh_rt_qualification.py`,
  `tests/test_coh_dec_qualification.py`) closing the clauses above with
  real calls (no mocks).
- Row-specific isolated receipts for all eighteen rows: each requirement's
  own test nodes, verified by reading to genuinely assert its clauses, run
  in isolation with exact node IDs, results and file SHA-256 recorded in
  [evidence.md](evidence.md); the cited set is
  [evidence-nodes.txt](evidence-nodes.txt).
- Historical and acceptance conjuncts are preserved verbatim; no history is
  invented and no lifecycle transition is proposed.

## Impact

Coherence evaluation, container-runtime and decision-contract evidence for
DG-02 rows DG02-U-026..043. Test-only delta: no source, spec, ledger or
shared-test change. The sealing/acceptance/state-gate ceremony remains the
lead's after independent acceptance, exactly as DG02-U-157..160 demonstrated.

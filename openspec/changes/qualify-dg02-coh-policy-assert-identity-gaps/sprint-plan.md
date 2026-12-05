# Sprint plan — DG-02 coh-policy, coh-assert and coh-identity gaps

Use the [sprint dispatch guide](../../SPRINTS.md) with this package’s [tasks](tasks.md), [proposal](proposal.md), and the sealed row disposition ([aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl)).

This is a qualification package (`skip_specs: true`): it changes no spec
requirement and proposes no ledger transition. The lead performs the sealing
ceremony after independent acceptance. [Session adapter assignments](../../SPRINTS.md#session-adapter-matrix).

## Roles

- Lead: prioritize requirements and review acceptance boundaries; stamp `fix_commit` values; run the sealing ceremony and the state gate.
- Luna: run isolated row-bound selections, write the missing behavioral controls, and collect receipts.
- Independent auditor: separate session re-runs every cited node, reads each control against the requirement clause it claims, and checks digests and red-first evidence.
- Accountable owners: coherence evaluator owner (release-claim binding), policy/adoption owner (ratchet, fingerprints, exceptions), identity owner (canon, manifest, package digest), and DG-02 evidence owner.

## S1 — intake and baseline

- Map rows DG02-U-002..022 to `coh-pol-01..07`, `coh-assert-01..06`, `coh-id-01..05` and read each row's sealed `missing_conjuncts` verbatim.
- Read the cited tests against the requirement clauses; classify each conjunct as isolated-run, new-control, or preserved (acceptance / live-host).
- Exit when every row has a named node set or a named reason it cannot.

## S2 — implementation and evidence

- Run each row's node set in isolation (`python3 -m pytest <nodes> -q`) and record exact node IDs, results and the working SHA.
- Write the missing behavioral controls over real calls; where a clause is unenforced (release-claim inner binding), reproduce red first, land the fix, and log the failure-registry entry with `fix_commit: "pending"`.
- Fix the attestation suite's node-isolation defect so cited nodes pass as a selection.
- Exit with a cited-node selection run (`evidence-nodes.txt`) passing at the recorded SHA.

## S3 — independent qualification

- Auditor re-runs the selection run and spot re-runs single nodes per row; confirms each control asserts the requirement clause (no presence checks).
- Auditor verifies the red-first evidence and the registry entries' regression patterns (and notes any inert pattern).
- Auditor confirms no ledger row, no spec `Status:` edit, and no invented historical claim.

## S4 — integration and closeout

- Run the full suites and the DevGate gates; regenerate `CHECKSUMS.sha256`; report the `tests/expected-counts.json` floor rows needed (the lead adds them deliberately).
- Handoff: per-row conjunct table, node receipts, file digests, named NOT_RUN and residuals, routed lead actions.
- No ledger transition, no requirement closure without the separate accepted evidence and the lead's ceremony.

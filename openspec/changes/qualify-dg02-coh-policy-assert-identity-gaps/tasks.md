# Tasks

All behavioral work is complete; see [evidence.md](evidence.md) for exact
commands, node IDs, red-first output, digests, gates and per-row conjuncts,
and [evidence-nodes.txt](evidence-nodes.txt) for the cited-node selection run
(214 node IDs). No ledger rows, no spec `Status:` edits, no commits.

## 1. Close the isolated-run conjuncts (rows whose cited tests exist)

- [x] 1.1 `coh-pol-01..07` (DG02-U-002..008): identify each requirement's own nodes, verify they assert the requirement's clauses, run them per row in isolation. 27 / 11 / 30 / 11 / 16 / 12 / 5 nodes green per row. Two clauses the cited suites leave unasserted got new controls: `coh-pol-01`'s "the attempt is visible in fleet reporting" (`tests/test_adoption_policy_qualification.py::TestRollbackAttemptVisibility`) and `coh-pol-05`'s stable-content fingerprint rule + assertion-version increment behavior (`::TestFingerprintContract`).
- [x] 1.2 `coh-assert-01/02/04/05` (DG02-U-009/010/012/013): isolated runs over the assertion-schema suite, the identity-evaluation nodes, planning-time traceability + marker scan + the new post-seal completeness control, and the vision-observation posture nodes. 15 / 6 / 20 / 5 nodes green per row.
- [x] 1.3 `coh-id-01/02/04` (DG02-U-018/019/021): isolated runs over the golden-vector suite, the canon profile nodes, the mid-run-mutation and subject-manifest-policy suites, the submodule-pin suite, the execution-profiles registry and the container/attestation profile-rejection nodes. 9 / 28 / 10 nodes green per row. Named NOT_RUN for `coh-id-04`'s cross-architecture replay (single-architecture host).

## 2. Write the missing requirement-specific behavioral controls

- [x] 2.1 `coh-assert-03` (DG02-U-011): `tests/test_release_claim_qualification.py` (6 nodes) over the real package resolver, planner and evaluator runtime — self-referential manifest rejected never-SATISFIED (both circular shapes), inner binding checked independently of the outer claim, missing manifest never SATISFIED. **Red-first fix landed** (`FAIL-298d757d`): the "manifest for a different build" clause was unenforced — the evaluator returned SATISFIED for a manifest bound to another build's payload. `hub/coherence/release_claim.py` (new) binds the inner payload digest to the payload bytes the subject carries and records both digests on mismatch; `hub/coherence/evaluators.py` delegates (it is held under its 500-line hard limit).
- [x] 2.2 `coh-assert-04` post-seal phase (DG02-U-012): `tests/test_evidence_completeness_qualification.py` (2 nodes) — every violated finding from a real CLI run carries sealed evidence, the bundle verifies against the run's own manifest digest, and a bundle missing one finding's object fails verification.
- [x] 2.3 `coh-assert-06` (DG02-U-014): `tests/test_finding_key_qualification.py` (4 nodes) — identical keys across runs, exact three-component composition, distinct violations distinct keys, and the key load-bearing for baseline fingerprint matching in the real adoption ladder.
- [x] 2.4 `coh-id-03` (DG02-U-020): `tests/test_package_identity_qualification.py` (3 nodes) — one normative byte moves the package digest, a prior detached approval no longer binds (both digests named), informative content digests separately without moving the identity.
- [x] 2.5 `coh-id-05` (DG02-U-022): `tests/test_domain_separation_qualification.py` (4 nodes) — every declared role distinct over identical crafted bytes (all pairs and the six named kinds), cross-role substitution does not verify at the real read-time seam and at the real built subject manifest, versioned closed role vocabulary. Supporting: `tests/fixtures/coherence/compute_golden.py` regenerates `vectors.json` byte-identically (the fixture generator is no one's row receipt).

## 3. Fix the node-isolation defect the row runs exposed

- [x] 3.1 `tests/test_hub_coherence_attestation.py` sign/verify nodes failed whenever run as a node subset (`signer-key-not-configured`) because they relied on a sibling test's leaked `os.environ` state. Fixed with a module-level setup and a restore-in-finally in the node that deliberately exercises the missing key (`FAIL-7b7e34c7`). Node-subset and order-shuffled selections now pass.

## 4. Record rows, preserve the ceremony conjuncts

- [x] 4.1 Per-row record in evidence.md: each sealed `missing_conjuncts` entry verbatim, what it needed, what was done (isolated run / new control / preserved), node IDs and results.
- [x] 4.2 Every row's acceptance conjunct ("canonical row-specific evidence bundle and accepted expected digest remain absent…") is preserved verbatim — the lead's sealing ceremony closes it, nothing here claims it. `coh-pol-07`'s third conjunct (repository-independent host enforcement: ruleset/required-check/promotion binding, "no live endpoint access in this batch") is preserved: the promotion-binding half is bound to passing controls, the ruleset/required-check host enforcement is UNPROVEN absent live endpoint access. No candidate lifecycle transition is proposed anywhere.

## Verification receipts

See [evidence.md](evidence.md) for exact commands, node IDs, red-first
output, file SHA-256 values, gate results and per-row absent conjuncts.
Summary:

```text
# per-row isolated runs (this package's rows)
DG02-U-002  27 passed          DG02-U-013   5 passed
DG02-U-003  11 passed          DG02-U-014   4 passed
DG02-U-004  30 passed, 11 subtests          DG02-U-018   9 passed
DG02-U-005  11 passed          DG02-U-019  28 passed
DG02-U-006  16 passed, 2 subtests           DG02-U-020   8 passed
DG02-U-007  12 passed          DG02-U-021  10 passed
DG02-U-008   5 passed          DG02-U-022   7 passed
DG02-U-009  15 passed, 4 subtests
DG02-U-010   6 passed          DG02-U-011   6 passed
DG02-U-012  20 passed

# cited-node selection run (evidence-nodes.txt, 214 nodes)
PYTHONPATH=.:tests python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q
                                          214 passed, 17 subtests (3.2s)

# red-first (release-claim inner binding, pre-fix)
python3 -m pytest tests/test_release_claim_qualification.py -q
                                          2 failed, 4 passed
# full suites and gates: see evidence.md "Verification receipts"
```

Two failure-registry entries carry `fix_commit: "pending"` (lead stamps):
`FAIL-298d757d` (release-claim binding) and `FAIL-7b7e34c7` (attestation
node isolation).
`tests/expected-counts.json` needs 6 new floor rows — reported to the lead,
not written here. `CHECKSUMS.sha256` is regenerated; the lead re-runs
`python3 scripts/gen-checksums.py generate` at the landing commit.
Two named suite failures outside this package remain (one routed to the lead,
one a concurrent lane's in-flight delta) — see evidence.md.
No commits, no pushes, no ledger rows, no spec `Status:` edits.

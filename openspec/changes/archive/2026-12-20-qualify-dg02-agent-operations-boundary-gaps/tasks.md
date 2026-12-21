# Tasks

## 1. Agent channel

- [x] 1.1 Qualify token binding, expiry, one-time redemption, key uniqueness, revocation and secret-safe refusals (`fleet-004-02`). Proven at the in-memory channel boundary by `test_channel_qualification_v1.py` (token host/pool binding, no document form, consumed-after-revocation) plus the existing `TestEnrollment`, `TestTokenLifetimes` and `TestRevocation` node IDs; 58 passed, 36 subtests. Durable persistence is NOT_RUN — no store exists.
- [x] 1.2 Qualify canonical signed bytes, malformed or forged reports, exact verifier results and provider failure; document the verifier and persistence boundaries (`fleet-004-03`). New controls prove every signed field changes the canonical bytes, every mutated field fails verification, and UTF-8 is not ASCII-escaped; existing `TestSignature`/`TestDocuments` cover forged reports, exact `True`, raising provider and malformed envelopes. The verifier is caller-injected (deterministic protocol double, not a provider); no Ed25519 provider is selected or claimed.
- [x] 1.3 Exercise replay, nonce reuse, sequence gaps, freshness and verification-before-state-update across the intended persistence boundary (`fleet-004-04`). Existing `TestReplay` plus the forged-report control cover replay/nonce/gap/freshness/ordering; the new boundary control proves state is scoped to one in-memory `AgentChannel`. Durable/cross-restart persistence is NOT_RUN.
- [x] 1.4 Exercise rotation overlap, expiration and immediate revocation including a retiring key (`fleet-004-05`). Existing `TestRotation`/`TestRevocation` cover overlap, absolute `not_after`, generation advance and immediate revocation; the new control proves revoking a retiring key does not revoke the new active key.

## 2. Typed work and evidence

- [x] 2.1 Inspect every parameter name before any parameter value. Refuse a forbidden name by name with the specified no-remote-shell diagnostic even when its value is malformed; test ordering and value non-disclosure (`fleet-005-01`). Red-first defect fixed: `Operation` now validates all names in pass one and values in pass two. New controls cover a forbidden name after an earlier malformed value, all 15 forbidden names with non-string values, malformed pair shapes, and non-string permitted values. Old code failed 21 checks in the red-first replay; fixed suite 70 passed, 70 subtests.
- [x] 2.2 Qualify default-deny capabilities, runtime presence, read-only operations and the separate cancellation policy grant (`fleet-005-02`). New controls prove an allowlisted operation still needs an installed runtime and observation is not free; existing `TestCapabilities` covers empty-set deny, adapter presence and the explicit cancellation grant.
- [x] 2.3 Qualify credential-shaped value refusal, opaque registration references and bounded parameters and receipt details (`fleet-005-03`). New controls cover opaque `ref:<name>` and the evidence-location cap; existing `TestOperations`/`TestReceipts` cover credential-shaped values/details and parameter/detail bounds.
- [x] 2.4 Qualify issued-key/host binding, evidence-bearing completion, idempotent retries and conflicting receipt refusal (`fleet-005-04`). New control proves a conflicting receipt is refused and the first receipt stands; existing `TestLedger`/`TestReceipts` cover unissued keys, wrong hosts, evidence-required completion, idempotent issue/record and read-only exclusion. The ledger is in-memory; durable persistence is NOT_RUN.
- [x] 2.5 Verify authoritative receipt construction and schema mapping, read-only exclusion, and the runner-enrollment migration table (`fleet-005-05`). New controls prove a read-only operation yields no authoritative receipt, every option the script's `case` accepts is in `RUNNER_ENROLL_MIGRATION`, and a synthetic new option is named as uncovered. Red-first migration defect fixed: the table now covers `--address`, `--forge`, `--runner-image` and `--help`; the script documents them; the closed catalogue/mapping moved to `operation_catalog.py` and is re-exported unchanged.

## 3. Boundary and proof

- [x] 3.1 Exercise undeclared files and forbidden changed roots, manifest/license failures, and open-core dependency direction through the CI gate (`repo-002-01`, `repo-002-02`, `repo-002-03`). `tests/test_check_boundary.py` now has 19 passing controls: undeclared file, forbidden changed root, missing/malformed manifest, wrong SPDX, separate grant, empty license file, README license/dependency prose, both dependency directions, invocation-site rules, and the CI workflow invocation. `python3 scripts/check_boundary.py --repo .` exits 0 with 49 declared files. Historical CI enforcement remains unproven.
- [x] 3.2 Establish reviewable source and test provenance for rows 121-132, assess existing QA records, and bind accepted historical claims to independently validated requirement-specific evidence bundles and expected digests before submitting any transition. Assessed batch-011 findings/receipt, both historical QA records, the extraction rehearsal and archived designs. Every row's citation is empty and provenance is rejected; no accepted requirement-specific historical bundle or expected digest exists. Current source/test markers and exact node IDs are recorded in `evidence.md`. **All twelve rows remain UNPROVEN permanently; no transition is submitted and no history was invented.**

## Verification receipts

See [evidence.md](evidence.md) for exact commands, node IDs, red-first output,
file SHA-256 values, gate results and per-row absent conjuncts. Summary:

```text
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests/test_channel_v1.py fleet-manager/tests/test_channel_qualification_v1.py -p no:cacheprovider -q
58 passed, 36 subtests passed

PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests/test_operations_v1.py fleet-manager/tests/test_operations_qualification_v1.py -p no:cacheprovider -q
70 passed, 70 subtests passed

python3 -m pytest tests/test_check_boundary.py -p no:cacheprovider -q
19 passed

PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
477 passed, 454 subtests passed

python3 scripts/check_boundary.py --repo .
[boundary] OK: 49 file(s) under fleet-manager/, all declared; exit 0
```

Failure-registry entries `FAIL-4e1066fe` and `FAIL-462a7f11` carry
`fix_commit: "pending"`; the lead must stamp the landing SHA. No commits, no
pushes, no ledger rows, no spec `Status:` edits.
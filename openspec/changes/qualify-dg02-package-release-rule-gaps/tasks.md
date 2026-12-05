# Tasks

All behavioral work is complete; see [evidence.md](evidence.md) for exact
commands, node IDs, red-first outputs, digests, gates and per-row conjuncts,
and [evidence-nodes.txt](evidence-nodes.txt) for the cited-node selection run
(91 node IDs). No ledger rows, no spec `Status:` edits, no commits.

## 1. Package resolution

- [x] 1.1 Exercise missing packages, moving references and expected-digest matching through the service entry point (`coh-pkg-01`). Both sealed scenarios run through the COMPLETE service (`python3 -m hub.coherence --request`): a missing package exits 30 with decision `ERROR` (never PASS) naming the manifest; a branch/tag-like moving name records the resolved CONTENT digest, and re-pointing the same name at other content fails the expected-digest check naming expected and computed digests. Pure qualification — no fix required. Nodes: `tests/test_package_resolution_qualification.py` (4).
- [x] 1.2 Validate two normative files with conflicting and identical duplicate IDs, reference failures, dependency cycles and declared approval state before evaluation (`coh-pkg-02`). **Red-first fix landed** (`FAIL-d2c32d9d`): package-level duplicate rejection with distinct stable reason codes (`duplicate-assertion-id-identical` — "reported, not merged" — vs `-conflicting`); a repository-declared `approval`/`approved_revision`/`approval_state` manifest field is a structural violation naming the field; `verify_detached_approval` binds (package digest, authority, repository scope, validity window) and reports "approval invalid" when the digest moved. The service stops at package-resolution before evaluation. Nodes: `tests/test_package_resolution_qualification.py` (5) + `tests/test_hub_coherence_normative.py` (4, coh-pkg-03 digest claims kept under the strengthened classifier).
- [x] 1.3 Verify normative digest stability for informative changes and separately record full archive digest behavior (`coh-pkg-03`). **Red-first fix landed** (`FAIL-9d18d063`): `archive_digest` (`archive/v1`) covers the full package tree, `package_digest` (`package/v1`) covers exactly the normalized manifest + normative closure — an informative-only change moves only the archive digest (behavior established and recorded). Nodes: `tests/test_package_resolution_qualification.py::TestCohPkg03ArchiveDigest` (4).
- [x] 1.4 Resolve the entire frozen import closure to content, reject digest mismatches with expected and actual digests, and reject and name cycles. Test missing imports and nested closures (`coh-pkg-04`). **Red-first fix landed** (`FAIL-6d19ec90`): closure content resolves under `closure/<package_id>/`, mismatches record expected AND actual, cycles are named (`a -> b -> a`, self-import too), nested closures recurse and depth-2 mismatches fire before evaluation — AND the complete service stops at `package-resolution` (the batch probe's "does not exercise the full service" gap). Nodes: `tests/test_package_resolution_qualification.py::TestCohPkg04ImportClosure` (8).
- [x] 1.5 Enforce and test the normative/informative classifier and authenticated inventory, including a requirement-bearing file classified informative, omitted files and approval invalidation (`coh-pkg-05`). **Red-first fix landed** (`FAIL-84cdd674`): requirement-bearing files cannot be declared informative or omitted from the inventory (offending file named), through `package.resolve` AND the complete service; reclassification moves the digest and invalidates the detached approval. Nodes: `tests/test_package_resolution_qualification.py::TestCohPkg05Classifier` (5).

## 2. Release and registry safety

- [x] 2.1 Reconcile the failed-upload abort contract and PyPI retry path. Test one successful upload, failed upload, build failure, partial or unknown remote outcomes, and post-publish errors using isolated fake registries. Record limits of what the client can prove (`rel-upload-01`). **Red-first fix landed** (`FAIL-f1016d7a`): the retry is gone — reversible build preparation BEFORE the one immutable upload, a failed upload aborts with an honest unknown-remote-state report, never retried; `scripts/publish_pypi.sh` (deploy.sh delegates; keeps deploy.sh at 499 lines). All five scenarios green through the real deploy entry point with isolated fake registry tools. The client-proof limits are recorded verbatim in evidence.md. Nodes: `tests/test_release_pipeline_qualification.py::TestRelUpload01` (5).
- [x] 2.2 Exercise empty, missing and absent artifact contracts and verify no vacuous success (`rel-artifact-01`). Empty and missing-field `must_contain` fail naming the contract as misconfigured (0 uploads); the absent contract prints the documented skip and continues; a satisfied contract publishes once; a missing artifact entry refuses to publish. Nodes: `tests/test_release_pipeline_qualification.py::TestRelArtifact01` (5).
- [x] 2.3 Verify all 7–40 character non-sentinel fix commits against the entry owner's repository, including project overlays and unavailable history. Test bundled and overlay repositories independently (`rel-fixcommit-01`). **Red-first fix landed** (`FAIL-c110bf2a`): overlay short SHAs resolve against the OWNER (project) repository — a SHA present in another repository's history errors — and unavailable history fails closed (`CANNOT BE VERIFIED`) for both sources; sentinels stay exempt. The two old permissive pins in `tests/test_failure_registry_check.py` were flipped. Nodes: `tests/test_fixcommit_verification_qualification.py` (9) + `tests/test_failure_registry_check.py` (14).
- [x] 2.4 Exercise consumer violations and dirty submodule cases through the real deploy entry point without publishing (`rel-target-01`). **Two red-first fixes landed**: `FAIL-fa7f0306` (the clean-tree gate read the DevGate SUBMODULE's content dirt as project dirt — now `--ignore-submodules=dirty`, moved pointers still block) and `FAIL-f0185b62` (`regression_check --all` evaluated NOTHING of the committed consumer diff in its per-file channels — vacuous green; the since-last-tag range is now plumbed through). Consumer size and pattern violations block naming the project's file; the dirty-submodule case proceeds through every gate and is exercised independently of the violation cases. Named residual (tree gate cannot open `Dockerfile`/`.gitmodules` names and drops `info` rules) recorded in evidence.md. Nodes: `tests/test_release_pipeline_qualification.py` (6).
- [x] 2.5 Prove runtime HIGH and dev-only advisory outcomes through the pre-commit exit path (`rel-audit-01`). The real `regression_check.py --all --pre-commit` exit path with an isolated fake `npm audit`: direct runtime HIGH → blocking, exit 1; dev-only → warning, exit 0; `effects` chains classified per the requirement (runtime-reachable blocks, dev-only chains never do); mixed run reports both. No fix required — the row's gap was the sealed receipt (the ceremony's). Nodes: `tests/test_release_audit_qualification.py` (5).

## 3. Rule coverage and proof

- [x] 3.1 Test that enabled semantic rules without registered checkers fail by ID and verify enforcement coverage for every shipped enabled ruleset (`rule-truth-01`). Hygiene fails naming the id (`SEMANTIC-NOPE`) and fails CLOSED when the checker list is unverifiable; complete coverage across all three shipped prevention-rules files — the fixture table must equal the enabled set exactly (coverage cannot rot silently) and every one of the 38 enabled pattern rules fires in a real pattern gate; the semantic checkers EXECUTE on fixture code (parser-gated, honest SKIP/NOT_RUN recorded) and the gate reports "evaluated NOTHING" without the parser; every shipped enabled silent-success family executes. Named residuals recorded in evidence.md. Nodes: `tests/test_rule_enforcement_qualification.py` (10).
- [x] 3.2 Map each former behavior rule to a documented skill template and test the complete mapping (`rule-behavior-01`). **Red-first fix landed** (`FAIL-2c6d9101`): `templates/skills/commit-validator/SKILL.md` names each former rule id individually and covers `PREVENT-SEC-001`; the complete mapping over the historical rule set (git `726e065^`) is verified per rule with a provenance cross-check (skips named if history is unavailable — nothing fabricated). Nodes: `tests/test_rule_behavior_mapping_qualification.py` (5).
- [x] 3.3 Bind each requirement's historical claim to an accepted evidence bundle and expected digest, independently validate it, and submit only qualified transitions to the state gate. Assessment complete (evidence.md "Historical evidence assessment"): none of rows 085–096 is an accepted requirement-specific historical bundle with an expected digest. The binding/acceptance/state-gate ceremony is the lead's after independent acceptance — **no transition submitted, no history invented**. Every row's second sealed conjunct is preserved verbatim.

## Verification receipts

See [evidence.md](evidence.md) for exact commands, node IDs, red-first output,
file SHA-256 values, gate results and per-row absent conjuncts. Summary:

```text
python3 -m pytest tests/test_package_resolution_qualification.py -q      26 passed
python3 -m pytest tests/test_hub_coherence_normative.py -q                4 passed
python3 -m pytest tests/test_release_pipeline_qualification.py -q        16 passed
python3 -m pytest tests/test_release_audit_qualification.py -q            5 passed
python3 -m pytest tests/test_fixcommit_verification_qualification.py -q  9 passed, 3 subtests
python3 -m pytest tests/test_failure_registry_check.py -q                14 passed, 3 subtests
DEVGATE_TYPESCRIPT_NODE_MODULES=<ts> python3 -m pytest \
  tests/test_rule_enforcement_qualification.py -q                        10 passed
python3 -m pytest tests/test_rule_behavior_mapping_qualification.py -q    5 passed

python3 -m pytest tests -p no:cacheprovider -q                              2439 passed, 1 skipped, 246 subtests
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
                                                                            490 passed, 622 subtests

DEVGATE_TYPESCRIPT_NODE_MODULES=<ts> python3 -m pytest \
  $(tr '\n' ' ' < evidence-nodes.txt) -q                                 91 passed, 3 subtests
```

Nine failure-registry entries carry `fix_commit: "pending"` (lead stamps).
`CHECKSUMS.sha256` is regenerated (169 → 171: 7 digests + 2 new scripts); the
lead re-runs `python3 scripts/gen-checksums.py generate` and commits the
manifest. Eight lead actions (stamp, checksums, dead registry pattern,
stale silent-success header, README skill count, scanner scope residual,
release_preflight path, regenerated `openspec/INDEX.md`) are listed at the end
of evidence.md. No commits, no pushes, no ledger rows, no spec `Status:` edits.

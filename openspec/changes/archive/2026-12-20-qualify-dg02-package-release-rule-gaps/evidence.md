# Evidence — package, release and rule qualification (2026-12-05)

Working head `a7112ff` plus the uncommitted qualification delta. Python
3.14.10, node v26 on PATH, real git and tar. Runs at 2026-12-05. This record
qualifies current behavior for rows 085–096 and **proposes no ledger
transition** — the lead performs the ceremony after independent acceptance.
No spec `Status:` line, `openspec/state-ledger.jsonl`, or other change package
was touched.

## Row map and classification

Sealed rows from
[aggregate/dg02-row-disposition.jsonl](../dg-02-evidence-ledger-reconciliation/aggregate/dg02-row-disposition.jsonl).
Class labels: **PROVABLE-and-proven** = every behavioral conjunct the row
names is now bound to passing, cited controls; what remains is the acceptance
conjunct ("No accepted requirement-specific historical bundle and expected
digest were discovered") — the lead's ceremony, exactly the pipeline
DG02-U-157..160 closed through. **PROVABLE-but-gap-remains** = behavior
proven but a named residual the ceremony does not create. **UNPROVABLE** = a
sealed historical-provenance conjunct; no test creates history.

| Row | Req | First sealed conjunct (verbatim) | Class |
|---|---|---|---|
| DG02-U-085 | coh-pkg-01 | "Missing-package adoption-policy and moving-reference end-to-end scenarios need row-bound proof." | **PROVABLE-and-proven** (both scenarios now run through the complete service entry point) |
| DG02-U-086 | coh-pkg-02 | "Two normative files with identical versus conflicting IDs and declared approval state require package-level proof." | **PROVABLE-and-proven** (package-level duplicate rejection with distinct stable reason codes; declared-approval rejection + the detached-approval hook) |
| DG02-U-087 | coh-pkg-03 | "The full archive digest behavior and historical accepted evidence are not established." | **PROVABLE-and-proven** (archive digest implemented and its separate behavior established; "historical accepted evidence" is the acceptance conjunct, the ceremony's) |
| DG02-U-088 | coh-pkg-04 | "Resolve and verify imported content and detect import cycles before evaluation; the probe does not exercise the full service." | **PROVABLE-and-proven** (frozen closure resolved to content; both digests recorded on mismatch; cycles named; the full service stops before evaluation) |
| DG02-U-089 | coh-pkg-05 | "Classifier rejection and authenticated-approval handling need implementation and independent controls." | **PROVABLE-and-proven** (classifier + inventory-completeness rejection naming the file; digest-bound detached approval invalidation) |
| DG02-U-090 | rel-upload-01 | "The failed-upload abort requirement conflicts with the observed retry; the isolated branch does not establish whole-pipeline behavior." | **PROVABLE-and-proven** (abort contract reconciled — red-first fix landed; whole pipeline driven end to end; client-proof limits recorded below) |
| DG02-U-091 | rel-artifact-01 | "Missing-field and absent-contract skip scenarios need row-bound controls." | **PROVABLE-and-proven** (empty/missing/absent/satisfied contract cases through the real deploy entry point) |
| DG02-U-092 | rel-fixcommit-01 | "Verify 7–40 character overlay fix commits against the owner repository; missing history is currently only a warning for bundled entries." | **PROVABLE-and-proven** (red-first fix landed: owner-repo resolution for both sources, unavailable history fails closed) |
| DG02-U-093 | rel-target-01 | "Prove all release gates target the consumer diff and exercise a dirty submodule independently." | **PROVABLE-and-proven** (two red-first fixes landed; dirty-submodule and consumer-violation cases run independently through the real deploy; named residual on the tree gate's file reachability below) |
| DG02-U-094 | rel-audit-01 | "The cited historical claim lacks a sealed row-bound receipt for the required pre-commit exit behavior." | **PROVABLE-and-proven** (runtime HIGH / dev-only / effects-chain outcomes proven through the real `--pre-commit` exit path; the sealed receipt is the ceremony's) |
| DG02-U-095 | rule-truth-01 | "The cited scoping tests do not establish hygiene failure for an enabled unknown checker or complete all-shipped-rule enforcement." | **PROVABLE-and-proven** (hygiene fails by id and fails closed; every shipped enabled rule across all three prevention-rules files demonstrated on a fixture violation — named residuals below) |
| DG02-U-096 | rule-behavior-01 | "A per-former-rule mapping from documentation to a covering skill template remains unverified." | **PROVABLE-and-proven** (red-first fix landed: per-rule naming in the covering skill templates; complete mapping verified over the historical rule set) |

Every row also carries verbatim: **"No accepted requirement-specific
historical bundle and expected digest were discovered."** That conjunct is
closed only by the lead's ceremony (sealed requirement-specific bundle,
independent acceptance, ledger row + spec state edit) — as DG02-U-157..160
demonstrated. Nothing here claims it. None of rows 085–096 belongs to the
campaign's historical-provenance class ("citation is empty" / "provenance
remains rejected"): no row in this package is UNPROVABLE-by-design, and no
historical claim was manufactured.

## Red-first — defects reproduced before any change

### coh-pkg-02/03/04/05 — package qualification (20 failed, 10 passed)

The new suite ran against the unmodified hub (`git stash push
hub/coherence/package.py hub/coherence/canon.py`; the additive
`hub/coherence/package_rules.py` was present but HEAD's `package.resolve` did
not consult it):

```text
PYTHONPATH=.:tests python3 -m pytest tests/test_package_resolution_qualification.py \
  tests/test_hub_coherence_normative.py -p no:cacheprovider -q
20 failed, 10 passed in 0.59s
```

Red at HEAD: both duplicate-ID controls (resolve accepted two normative files
with one id — the planner caught it later, never at package level), the
repository-declared-approval rejection, the detached-approval binding, all
four archive-digest controls (no archive digest existed), all eight import
closure controls (missing content accepted with a syntactically present
digest — the batch-008 probe's exact finding), all five classifier controls
(requirement-bearing files accepted as informative and as omitted), and the
rewritten `test_requirement_bearing_file_declared_informative_is_rejected`.
Green at HEAD: the ten pure-qualification controls (coh-pkg-01's scenarios,
the missing-import-digest rejection, the commentary negative control).

### rel-upload-01 / rel-artifact-01 / rel-target-01 — release pipeline (8 failed, 6 passed)

Against unmodified `scripts/deploy.sh` (same suite, real sandbox pipelines):

```text
python3 -m pytest tests/test_release_pipeline_qualification.py -p no:cacheprovider -q
8 failed, 6 passed in 15.38s
```

Red at HEAD: `test_a_successful_publish_uploads_exactly_once` (2 upload
attempts — the retry path built and uploaded after the first attempt failed
on the absent dist), `test_a_failed_upload_aborts_the_pipeline_without_a_retry`
(retried), `test_a_build_failure_publishes_nothing` (an upload was attempted
before the build), `test_a_partial_remote_outcome_is_aborted_and_never_claimed_clean`
(retried after a partial remote outcome), `test_a_post_publish_error_exits_non_zero`
(two attempts), `test_an_absent_contract_prints_the_skip_notice_and_continues`
and `test_a_satisfied_contract_publishes_once` (both hit the retry), and both
dirty-submodule controls ("[deploy] ERROR: working tree has unstaged changes"
— the clean-tree gate read the DevGate submodule's content dirt as project
dirt). Green at HEAD: the empty/missing/missing-entry artifact contracts, the
consumer size-violation and pattern-scan controls.

### rel-target-01 — the diff-scope channels (1 failed, 1 passed)

Against unmodified `scripts/regression_diff.py` + `scripts/regression_check.py`:

```text
python3 -m pytest tests/test_release_pipeline_qualification.py::TestRelTarget01DiffScope -p no:cacheprovider -q
1 failed, 1 passed in 0.83s
```

`test_a_pattern_violation_in_the_release_diff_blocks_the_gate` was red: the
release diff is COMMITTED, and `regression_check --all --pre-commit` — the
gate deploy.sh's release path runs — evaluated **nothing** of it in its
per-file channels (`get_changed_files` hard-coded `all_scope=False`;
`get_diff_content` had no all-scope range) while printing "✓ No potential
regressions detected". A `FROM node:latest` in a committed Dockerfile — a
file the tree pattern gate never opens — passed every release gate. This is
the vacuous-green shape the framework exists to refuse.

### rel-fixcommit-01 — registry hygiene (3 failed, 6 passed + 3 subtests)

```text
python3 -m pytest tests/test_fixcommit_verification_qualification.py -p no:cacheprovider -q
3 failed, 6 passed, 3 subtests passed in 0.25s
```

Red at HEAD: `test_an_overlay_short_sha_absent_from_the_owner_repository_errors`
(overlay short SHAs were skipped entirely — "documented leniency"),
`test_missing_history_never_passes_for_bundled_entries` (unavailable history
was a WARNING and the gate exited 0 — an unverified claim reported clean) and
`test_missing_history_never_passes_for_overlay_entries` (same, and the
full-SHA variant's message claimed "not found" when nothing could be asked).

### rule-behavior-01 — the per-rule mapping (1 failed, 4 passed)

```text
python3 -m pytest tests/test_rule_behavior_mapping_qualification.py -p no:cacheprovider -q
1 failed, 4 passed in 0.02s
```

Red: six former behavior rules carried no per-rule documented mapping —
`PREVENT-SEC-001` was named by no skill template and the commit-validator
named the git set only as the range `PREVENT-GIT-001`…`006`, so
`PREVENT-GIT-002..006` were individually unmapped.

## Fixes landed (each logged to the failure registry, `fix_commit: "pending"`)

| Registry id | Row | Fix |
|---|---|---|
| `FAIL-6d19ec90` | coh-pkg-04 | `hub/coherence/package_rules.py::resolve_import_closure` — the entire frozen closure resolves to content under `closure/<package_id>/`, mismatches record expected **and** actual, cycles are named (`a -> b -> a`), nested closures recurse |
| `FAIL-84cdd674` | coh-pkg-05 | `check_normative_boundary` — requirement-bearing files cannot be declared informative or omitted from the authenticated inventory; the offending file is named |
| `FAIL-d2c32d9d` | coh-pkg-02 | `check_duplicate_ids` (stable codes `duplicate-assertion-id-identical` / `-conflicting`, never merged) + repository-declared `approval`/`approved_revision`/`approval_state` manifest fields rejected; `verify_detached_approval` binds (package digest, authority, repository scope, validity window) |
| `FAIL-9d18d063` | coh-pkg-03 | `archive_digest` (`archive/v1`, full tree) computed separately from `package_digest` (`package/v1`, manifest + normative closure); `canon.ROLE_TAGS` gains `archive/v1` |
| `FAIL-f1016d7a` | rel-upload-01 | `scripts/publish_pypi.sh` — reversible build preparation BEFORE the one immutable upload; a failed upload aborts with an honest unknown-remote-state report; no retry. (deploy.sh delegates; the split also keeps deploy.sh under the 500-line hard limit — 499) |
| `FAIL-fa7f0306` | rel-target-01 | clean-tree and release-commit checks use `git diff --quiet --ignore-submodules=dirty` (submodule content dirt is the submodule's business; a moved pointer still blocks) |
| `FAIL-f0185b62` | rel-target-01 | `--all`'s per-file channels evaluate the same since-last-tag range as the added-lines collector (`all_scope` plumbed through `get_changed_files`/`get_diff_content`/`run_regression_check`) |
| `FAIL-c110bf2a` | rel-fixcommit-01 | every non-sentinel 7–40 hex `fix_commit` resolves against the entry's OWNER repository (overlay included); unavailable history is `CANNOT BE VERIFIED` and fails closed; sentinels stay exempt |
| `FAIL-2c6d9101` | rule-behavior-01 | `templates/skills/commit-validator/SKILL.md` names each former rule id individually (`PREVENT-GIT-001` … `PREVENT-GIT-006`) and names `PREVENT-SEC-001` as covered by the secrets section |

## Per-requirement evidence

Node IDs below are exact pytest node ids; the full cited set is
[evidence-nodes.txt](evidence-nodes.txt) (91 nodes) and its selection run is
recorded in the receipts.

### coh-pkg-01 — explicit package resolution (DG02-U-085)

Complete service (`python3 -m hub.coherence --request`) against real fixture
worlds. `tests/test_package_resolution_qualification.py` (4 nodes):
`test_missing_package_is_invalid_input_or_fail_never_pass` (exit 30,
decision `ERROR` — never PASS — reason names "missing package manifest"),
`test_the_resolved_content_digest_is_recorded_not_the_moving_name` (a
branch/tag-like moving name resolves; the envelope records the resolved
CONTENT digest and passes),
`test_repointing_the_moving_reference_changes_the_identity` (the same moving
name re-pointed at other content fails the expected-digest check naming
expected AND computed digests — identity is content, not the moving name),
`test_expected_digest_matching_is_enforced_at_the_entry_point`. No fix
required — pure qualification. 4/4 green.

### coh-pkg-02 — package structural validity (DG02-U-086)

`tests/test_package_resolution_qualification.py` (5 nodes):
conflicting duplicates → `duplicate-assertion-id-conflicting` invalid package
(`test_conflicting_duplicate_ids_are_invalid_package`); byte-identical
duplicates → `duplicate-assertion-id-identical`, "reported, not merged"
(`test_identical_duplicate_ids_are_reported_not_merged`);
the service stops at the package-resolution stage before evaluation
(`test_conflicting_duplicates_stop_the_service_before_evaluation`);
a repository-declared `approval` field is a structural violation naming the
field ("approval is a detached control-plane record")
(`test_repository_declared_approval_state_is_rejected`);
the detached approval binds the exact package digest and fails with
"approval invalid" on any other
(`test_detached_approval_binds_the_exact_package_digest`).
`tests/test_hub_coherence_normative.py::TestNormativeBoundary` (4 nodes)
keeps the coh-pkg-03 digest claims under the strengthened classifier.

### coh-pkg-03 — normative boundary + full archive digest (DG02-U-087)

`tests/test_package_resolution_qualification.py::TestCohPkg03ArchiveDigest`
(4 nodes): an informative-only change moves `archive_digest` and leaves
`package_digest` stable (`test_informative_change_moves_only_the_archive_digest`);
the archive digest is stable for an unchanged tree; it covers the FULL tree
(an informative inventory entry's rewrite moves it);
a reclassification moves the package digest and invalidates the
digest-bound approval (`test_reclassification_moves_the_digest_and_invalidates_approval`).
Established behavior: `package_digest` covers exactly the normalized manifest
and the normative file closure; `archive_digest` (`archive/v1`) covers every
regular non-symlink file in the package tree; symlinked entries are never
read (containment rule).

### coh-pkg-04 — frozen import closure (DG02-U-088)

`tests/test_package_resolution_qualification.py::TestCohPkg04ImportClosure`
(8 nodes): missing closure content is invalid package naming the import and
the closure path; a missing import digest is rejected (existing contract
kept); a digest mismatch records expected AND actual; a two-hop cycle is
named `com.test.root -> com.test.dep -> com.test.root`; a self-import is named
`com.test.qual -> com.test.qual`; nested closures resolve recursively
(`test_nested_closure_is_resolved_and_verified`) and a depth-2 mismatch fires
before the depth-1 comparison
(`test_nested_closure_mismatch_is_caught_before_evaluation`);
and the COMPLETE SERVICE stops at stage `package-resolution` before any
evaluation (`test_the_full_service_stops_on_a_dangling_import` — the batch
probe's "does not exercise the full service" gap).

Frozen-closure convention (implemented, documented in
`package_rules.py`): the import entry carries `package_id` + the resolved
`package_digest`; the imported package is materialized under the importer at
`closure/<package_id>/` — inside the frozen package tree, so it cannot be
re-pointed at a mutable reference at evaluation time.

### coh-pkg-05 — authenticated normative inventory (DG02-U-089)

`tests/test_package_resolution_qualification.py::TestCohPkg05Classifier`
(5 nodes): a requirement-bearing JSON file declared informative is rejected
naming the file; a requirement-bearing markdown file likewise; a
requirement-bearing file omitted from the inventory is rejected naming the
file ("omitted"); pure commentary outside the inventory still resolves
(negative control); and the COMPLETE SERVICE rejects the hidden requirement
(`test_the_full_service_rejects_a_hidden_requirement`). Classifier rules are
explicit and narrow (assertion-shaped JSON/YAML documents; `Requirement:` /
`<!-- id:` / `Scenario:` markers in text) — prose words like "must" do not
qualify, so honest commentary never trips it.

### rel-upload-01 — upload exactly once (DG02-U-090)

`tests/test_release_pipeline_qualification.py::TestRelUpload01` (5 nodes),
each driving the REAL `scripts/deploy.sh` in an isolated consumer sandbox
(real git repo, real bare origin, fake registry tools on PATH owning
`-m twine`/`-m build`/`gh`): one successful upload exactly once and the
pipeline continues to the release step; a failed upload aborts with no retry
and no `PUBLISHED` claim; a build failure publishes nothing (0 upload
attempts) and exits non-zero; a PARTIAL remote outcome aborts after exactly
one attempt, the remote-state marker proves bytes may have landed, and the
output says the outcome is unknown/partial — it never claims nothing was
published; a post-publish (GitHub release) error exits non-zero with no
`PUBLISHED` banner.

**Limits of what the client can prove (recorded per the row):** after a
failed upload the registry may hold some, all, or none of the attempted
artifacts — the client observes only its own process, never the remote
state. The pipeline therefore (a) never retries a failed upload, (b) claims
nothing about the remote on failure, and (c) exits 0 only when the upload and
every post-publish step verifiably succeeded. A successful upload's
"exactly once" is proven at the client boundary (one invocation); remote
deduplication is the registry's guarantee, not the client's.

### rel-artifact-01 — no vacuous artifact verify (DG02-U-091)

`tests/test_release_pipeline_qualification.py::TestRelArtifact01` (5 nodes):
empty `must_contain` → exit 1 naming the contract as misconfigured, 0
uploads; a MISSING `must_contain` field → same; an absent contract prints the
documented skip notice and continues to a single upload; a satisfied
contract verifies the packed artifact and publishes once; a contract entry
the artifact does not contain refuses to publish ("MISSING", 0 uploads — the
verify actually verifies).

### rel-fixcommit-01 — fix_commit verification (DG02-U-092)

`tests/test_fixcommit_verification_qualification.py` (9 nodes, 3 subtests):
bundled short SHAs resolve and are accepted / absent ones error; overlay
short SHAs resolve against the OVERLAY owner — the PROJECT repository — and
a SHA that exists in the DevGate repo but not the owner's history errors
(`test_an_overlay_short_sha_absent_from_the_owner_repository_errors`), which
is what makes the owner-repo targeting observable; overlay full SHAs
likewise; unavailable history is `CANNOT BE VERIFIED — no git history` and
FAILS for both sources; documented sentinels (`pending`, `a1b2c3d`,
`0000000`) stay exempt without history (3 subtests); a 40-character SHA
resolves for overlay entries. The two old permissive pins in
`tests/test_failure_registry_check.py` were flipped to the new contract
(`test_bundled_short_sha_without_git_is_unverifiable_not_a_pass`,
`test_overlay_short_sha_is_resolved_against_the_owner_repository`).

### rel-target-01 — gates evaluate the project being deployed (DG02-U-093)

`tests/test_release_pipeline_qualification.py::TestRelTarget01` (4 nodes) +
`TestRelTarget01DiffScope` (2 nodes), all through the real deploy entry point
or the real gate invocation, nothing published to a real registry: a
consumer size violation blocks the deploy naming `src/big.py` before the
version bump (0 uploads); a consumer pattern violation blocks the scan gate;
a DIRTIED DevGate **submodule** with a clean project passes the clean-tree
check ("git tree clean.") and the run proceeds through every gate to the
publish leg; a dirty submodule does NOT mask a consumer violation; and the
diff-scope pair proves the regression gate's per-file channels evaluate the
committed consumer diff (red-first fix above) with a clean-diff negative
control.

**Named residual (tree gate file reachability):** `guardrails-scan.mjs`'s
walker only opens source-extension files, so its own Dockerfile and
`.gitmodules` rules (`PREVENT-014`, `PREVENT-027`, `PREVENT-SUB-001`) can
never fire there, and its rule loader filters `info` severity (three more
rules). Their executing enforcement path is the DIFF pattern gate — asserted
per rule (`test_the_diff_gate_is_the_enforcement_path_for_tree_skipped_rules`)
— but violations in files that are not in any committed diff would go
unseen by both gates. Routed to the lead as a scanner-scope observation, out
of this row's scope.

### rel-audit-01 — runtime vulnerability classification (DG02-U-094)

`tests/test_release_audit_qualification.py` (5 nodes): the REAL
`regression_check.py --all --pre-commit` exit path with an isolated fake
`npm audit --json` registry. A HIGH advisory on a direct `dependencies` entry
is blocking and exits 1; a dev-only HIGH warns and exits 0; an `effects`
chain into a runtime dependency is blocking; a chain reaching only
devDependencies never blocks; both classes report together with the blocking
class dominating the exit code. No fix required — the row's missing piece was
the sealed receipt (the ceremony's).

### rule-truth-01 — enabled means enforced (DG02-U-095)

`tests/test_rule_enforcement_qualification.py` (10 nodes):

- **hygiene failure by id**: a synthetic `semantic-rules.json` enabling
  `SEMANTIC-NOPE` (no registered checker) makes the REAL `rules_check.py`
  exit 1 naming the id; with node unavailable the check fails CLOSED
  ("CANNOT VERIFY … failing closed, not passing silently"); the shipped
  enabled semantic rules all have checkers (exit 0 on the real tree).
- **complete all-shipped-rule enforcement**: one fixture repo carries a
  violating file per rule and the table's key set MUST equal the shipped
  enabled set (`test_the_fixture_table_covers_the_shipped_enabled_set_exactly`)
  — a newly enabled rule without a fixture fails the suite, so coverage
  cannot rot silently. Every one of the 38 enabled pattern rules fires in a
  REAL pattern gate (tree and/or diff) on its fixture;
  `pattern-rules.json`, `semantic-rules.json` and `silent-success-rules.json`
  — all three shipped prevention-rules files — are covered.
- **semantic checkers execute**: `SEMANTIC-001` and `SEMANTIC-005` fire on
  fixture code when the typescript parser is present (see residual);
  without the parser the gate reports "evaluated NOTHING — this is a tooling
  error, not a clean scan" (asserted).
- **silent-success**: every family the shipped file enables (four do) is
  executed by `silent-success-scan.sh` on planted violations — the gate names
  each family and exits 1.

**Named residuals (rule-truth-01):**
1. The three tree-skipped rule classes above (non-source names, `info`
   severity) are diff-gate-enforced only — asserted, but the split itself is
   a scanner-scope fact the lead may want to reconcile.
2. The semantic checker EXECUTION control needs the typescript@5 compiler
   API, which this host does not provide: the node runs green with
   `DEVGATE_TYPESCRIPT_NODE_MODULES` pointing at an installed tree and
   **skips with a named reason** otherwise (semantic execution receipt:
   NOT_RUN without the parser — never claimed green; the shipped gate itself
   fails closed in that state).
3. `silent-success-rules.json`'s header note claims "EVERY family below ships
   enabled:false" while four families ship enabled
   (`go_return_nil_after_ignored_error`, `python_pass_todo_body`,
   `python_inline_swallowed_exception`, `python_todo_in_shipped_service`).
   The enabled families execute (asserted), so the row's enforcement claim
   stands; the stale header note is a doc-truth matter routed to the lead.

### rule-behavior-01 — behavior rules live in skills (DG02-U-096)

`tests/test_rule_behavior_mapping_qualification.py` (5 nodes):
`extracted-rules.json` is absent from both rule locations; each of the ten
former rules is named **per rule** by the docs of its covering shipped skill
template (the red-first fix above); every named template ships; the README
still names `templates/skills/` as their home; and a provenance cross-check
runs `git show 726e065^:.guardrails/prevention-rules/extracted-rules.json`
and matches the frozen mapping's rule set, names and categories exactly —
skipping with a named reason if history is unavailable (no history
fabricated). Complete mapping:

| Former rule | Category | Covering skill template |
|---|---|---|
| PREVENT-GIT-001..006 (six ids, each named) | git | `templates/skills/commit-validator` |
| PREVENT-SEC-001 (No Secrets in Code) | security | `templates/skills/commit-validator` (secrets section) |
| PREVENT-SEC-002 (No Production DB in Tests) | security | `templates/skills/four-laws` |
| PREVENT-SYS-001 (No Dangerous RM-RF) | system | `templates/skills/four-laws` |
| PREVENT-SCOPE-001 (Check Failure Registry) | process | `templates/skills/scope-validator` |

## Historical evidence assessment (task 3.3)

None of rows 085–096 is an accepted requirement-specific historical bundle
with an expected digest. Their review chains cite batch-008 finding documents
(`evidence/evidence/findings/dg02-u-085..096`) and a bundle-manifest digest —
review evidence, not accepted requirement-specific bundles. The second sealed
conjunct on every row ("No accepted requirement-specific historical bundle
and expected digest were discovered") is therefore preserved and is the
acceptance ceremony's to close: sealed requirement-specific bundle →
independent acceptance → ledger row + spec state edit in one commit → state
gate. No transition is submitted here and no history was invented.

## Verification receipts

```text
# qualification suites (this package)
python3 -m pytest tests/test_package_resolution_qualification.py -q        26 passed
python3 -m pytest tests/test_hub_coherence_normative.py -q                   4 passed
python3 -m pytest tests/test_release_pipeline_qualification.py -q           16 passed
python3 -m pytest tests/test_release_audit_qualification.py -q               5 passed
python3 -m pytest tests/test_fixcommit_verification_qualification.py -q   9 passed, 3 subtests
python3 -m pytest tests/test_failure_registry_check.py -q                 14 passed, 3 subtests
DEVGATE_TYPESCRIPT_NODE_MODULES=<typescript@5 node_modules> \
  python3 -m pytest tests/test_rule_enforcement_qualification.py -q         10 passed
python3 -m pytest tests/test_rule_behavior_mapping_qualification.py -q       5 passed

# cited-node selection run (evidence-nodes.txt, 91 nodes)
DEVGATE_TYPESCRIPT_NODE_MODULES=<typescript@5 node_modules> \
  python3 -m pytest $(tr '\n' ' ' < evidence-nodes.txt) -q                   91 passed, 3 subtests

# full suites
python3 -m pytest tests -p no:cacheprovider -q                              2439 passed, 1 skipped,
                                                                            246 subtests passed (267s)
                                                                            (the skip is the semantic
                                                                            execution control's named
                                                                            parser NOT_RUN; it passes
                                                                            in the selection run with
                                                                            DEVGATE_TYPESCRIPT_NODE_MODULES)
PYTHONPATH=.:fleet-manager python3 -m pytest fleet-manager/tests -p no:cacheprovider -q
                                                                            490 passed, 622 subtests passed

# gates over the delta
python3 scripts/regression_check.py --all --pre-commit                      rc 0
node scripts/guardrails-scan.mjs                                            rc 0 (67 warnings, non-blocking)
bash scripts/silent-success-scan.sh                                         rc 0
node scripts/schema-health-check.mjs                                        rc 2 (SKIPPED — no database configured)
node scripts/semantic-scan.mjs                                              rc 1 FAIL-CLOSED (typescript parser absent:
                                                                            "evaluated NOTHING — tooling error")
DEVGATE_SEMANTIC_REQUIRED=0 node scripts/semantic-scan.mjs                  rc 0 (explicit SKIP — evaluated NONE)
python3 scripts/failure_registry_check.py                                   rc 0 (108 merged entries, 0 errors)
python3 tests/gen_floors.py                                                 OK — 179 suites, floors hold
python3 scripts/gen-checksums.py generate && ... verify                     171 checksums, VERIFY OK
```

`CHECKSUMS.sha256` regenerated: 169 → 171 (the 7 changed tracked files' new
digests + the two new scripts `hub/coherence/package_rules.py` and
`scripts/publish_pypi.sh`, staged with `git add -N`). The lead re-runs
`python3 scripts/gen-checksums.py generate` at the landing commit.

## Routed to the lead (outside this package's write scope)

1. **Stamp 9 `fix_commit: "pending"` entries** (table above) with the landing
   commit SHA.
2. **`CHECKSUMS.sha256`** commits with the script changes.
3. **Dead regression guard**: `FAIL-8d81fdb4`'s `regression_pattern` is
   truncated (`is_test = rel_path\.endswith\(("\.test\.ts`) — the registry
   logs "invalid regression_pattern … unterminated subpattern" and the
   pattern never matches, so its regression protection is silently dead. The
   registry is append-only: append a corrected entry (the intended pattern is
   the old extension-tuple shape in `scripts/regression_sizes.py`).
4. **silent-success-rules.json header** says every family ships disabled;
   four ship enabled (see residual 3 above) — the note is stale (rule-config
   / doc-truth family).
5. **README "Five skills ship in `templates/skills/`"** — six ship
   (`three-strikes` is undocumented) (doc-truth family).
6. **Scanner scope**: the tree pattern gate cannot open `Dockerfile` /
   `.gitmodules` names and drops `info`-severity rules (rel-target-01
   residual) — decide whether the walker/loader should honor rule file_globs.
7. **`scripts/release_preflight.sh` path**: deploy.sh stage 5 runs `bash
   scripts/release_preflight.sh` from PROJECT_ROOT, i.e. the CONSUMER's
   `scripts/`, not `$ROOT/scripts/` — a submodule-layout consumer without its
   own preflight script aborts at the release commit. Observed while
   sandboxing; not in this package's rows.
8. **`openspec/INDEX.md`** regenerated (`python3 scripts/spec_index.py
   --write`, check OK) — the drift was the missing evidence links for
   `qualify-dg02-monitor-scanner-security-gaps` and this package.

No ledger rows, no spec `Status:` edits, no commits, no pushes.

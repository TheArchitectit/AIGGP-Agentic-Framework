# Archive-task reconciliation records

**Requirements:** dg-04-archive-task-reconciliation (spec-state-13, spec-state-14) —
every archived task left unchecked (and every archived delta without an
identifiable canonical successor) receives a stable reconciliation ID and a
separate disposition record.

**Disposition form (spec-state-14):** a still-open disposition identifies an
owner and a successor active task with a new stable ID; the successor
preserves the historical task text and does not mark the archived task done.

**Reviewer / review time:** the lead (direct) / 2026-12-10.

## The dispositions

Every row below is **still-open** — owner: **Roger**; successor: **HUBG-12**
(the archive-task reconciliation task of the realization wave — the
successor preserves the historical task text, carried in this record, and
does not mark the archived task done). No archived delta in the set lacks an
identifiable canonical successor: every package below is named, and the
realization wave (the HUBG tasks) is the successor set for the whole.

| Reconciliation ID | Package | Line | Task (historical text) | Disposition | Owner | Successor |
|---|---|---|---|---|---|---|
| RECON-13_baseline_hygiene-001 | 2026-09-13-baseline-hygiene | 10 | 1.1 log_failure.py: project-overlay default in submodule layout + | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-002 | 2026-09-13-baseline-hygiene | 12 | 1.2 Fixture: submodule layout appends to project overlay; --upstream | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-003 | 2026-09-13-baseline-hygiene | 16 | 2.1 Export current entries to docs/registry-exports/ (D2 pattern) | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-004 | 2026-09-13-baseline-hygiene | 17 | 2.2 Reset bundled allowlist to empty scaffold (D1) | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-005 | 2026-09-13-baseline-hygiene | 18 | 2.3 CHANGELOG migration note for the owning project (D1, Q1) | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-006 | 2026-09-13-baseline-hygiene | 21 | 3.1 Partition entries by affected_files ownership; move foreign | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-007 | 2026-09-13-baseline-hygiene | 23 | 3.2 failure_registry_check.py runs warning-free on clean checkout (D2) | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-008 | 2026-09-13-baseline-hygiene | 26 | 4.1 Game specs + game-framework-README.md: remediate in place — | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-009 | 2026-09-13-baseline-hygiene | 29 | 4.2 .gitignore: un-ignore Cargo.lock; move PREVENT-DIST-001 note (D6) | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-010 | 2026-09-13-baseline-hygiene | 32 | 5.1 baseline_check.py: foreign-path entries fail (D5) | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-011 | 2026-09-13-baseline-hygiene | 33 | 5.2 Wire into pre-commit docs + the repo's future CI (M9 handoff) | still-open | Roger | HUBG-12 |
| RECON-13_baseline_hygiene-012 | 2026-09-13-baseline-hygiene | 36 | 6.1 Suite green; CHANGELOG; version bump per release gate | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-001 | 2026-09-13-ci-templates-docs | 10 | 1.1 Resolve the PREVENT-024 self-hit (scoped allow or retune) (D6) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-002 | 2026-09-13-ci-templates-docs | 11 | 1.2 Align file-size and .env-suffix semantics (D6) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-003 | 2026-09-13-ci-templates-docs | 14 | 2.1 .github/workflows/ci.yml per D3 with fetch-depth: 0 | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-004 | 2026-09-13-ci-templates-docs | 15 | 2.2 Mark required on main; verify a test PR runs it | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-005 | 2026-09-13-ci-templates-docs | 18 | 3.1 fetch-depth: 0 on both checkouts (D1) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-006 | 2026-09-13-ci-templates-docs | 19 | 3.2 Conditional typescript@5 install + SKIPPED state in the table (D1) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-007 | 2026-09-13-ci-templates-docs | 20 | 3.3 Fixture consumer run: four gates report green (D1) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-008 | 2026-09-13-ci-templates-docs | 23 | 4.1 Exact-basename forbidden matching with explicit .env.* allows (D2) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-009 | 2026-09-13-ci-templates-docs | 24 | 4.2 Per-commit body iteration without tr-shredding (D2) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-010 | 2026-09-13-ci-templates-docs | 27 | 5.1 VERSION → 1.2.0; reconstructed CHANGELOG sections (D4) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-011 | 2026-09-13-ci-templates-docs | 28 | 5.2 AGENTS.md overlay rewrite + rule-count fix (D5) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-012 | 2026-09-13-ci-templates-docs | 29 | 5.3 README rule counts and tree listing sync (D5) | still-open | Roger | HUBG-12 |
| RECON-13_ci_templates_docs-013 | 2026-09-13-ci-templates-docs | 32 | 6.1 Suite + new CI green; CHANGELOG; version bump per release gate | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-001 | 2026-09-13-deploy-pipeline | 10 | 1.1 Add DEVGATE_PROJECT_ROOT support to regression_check.py (D1) | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-002 | 2026-09-13-deploy-pipeline | 11 | 1.2 deploy.sh: export it and run gates from "$PROJECT_ROOT" (D1) | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-003 | 2026-09-13-deploy-pipeline | 12 | 1.3 Fixture: consumer with a planted critical violation → deploy gate | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-004 | 2026-09-13-deploy-pipeline | 16 | 2.1 Rewrite is_runtime per D2 (isDirect + dependencies + effects) | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-005 | 2026-09-13-deploy-pipeline | 17 | 2.2 Fixture: direct-dep HIGH blocks; dev-only HIGH warns (D2) | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-006 | 2026-09-13-deploy-pipeline | 18 | 2.3 Re-run the audit's live lodash case; record output in CHANGELOG | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-007 | 2026-09-13-deploy-pipeline | 21 | 3.1 Replace PyPI line with build-once/upload-once per D3 | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-008 | 2026-09-13-deploy-pipeline | 22 | 3.2 Shell dry-run harness: success path uploads once; failure aborts | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-009 | 2026-09-13-deploy-pipeline | 24 | 3.3 Audit npm/cargo legs for the same precedence class; fix if present | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-010 | 2026-09-13-deploy-pipeline | 27 | 4.1 Schema health: strict-when-configured + documented escape (D4, Q2) | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-011 | 2026-09-13-deploy-pipeline | 28 | 4.2 Lint/clippy relabeled or blocking per D4; RELEASE_GATE.md updated | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-012 | 2026-09-13-deploy-pipeline | 29 | 4.3 Artifact verify: empty must_contain = config error (D5) | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-013 | 2026-09-13-deploy-pipeline | 32 | 5.1 failure_registry_check.py: verify abbreviated SHAs (D6) | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-014 | 2026-09-13-deploy-pipeline | 33 | 5.2 Test: short-SHA entry resolves; bogus short SHA errors | still-open | Roger | HUBG-12 |
| RECON-13_deploy_pipeline-015 | 2026-09-13-deploy-pipeline | 36 | 6.1 Full suite green; CHANGELOG; version bump per release gate | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-001 | 2026-09-13-gate-correctness | 10 | 1.1 Extract project-root resolution to match guardrails-scan.mjs semantics; port semantic-scan.mjs (D1) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-002 | 2026-09-13-gate-correctness | 11 | 1.2 Port run-tests.mjs to the same contract (D1) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-003 | 2026-09-13-gate-correctness | 12 | 1.3 Fixture test: standalone checkout → semantic scan and run-tests do their work and exit 0 (D7) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-004 | 2026-09-13-gate-correctness | 15 | 2.1 Whole-tree test discovery honoring SKIP_DIRS + .guardrailsignore (D3) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-005 | 2026-09-13-gate-correctness | 16 | 2.2 `cargo test --test <stem>` + 0-test detection = file failure (D3) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-006 | 2026-09-13-gate-correctness | 17 | 2.3 Fixtures: tests-in-pkg/ discovered; Rust fixture with 0-match filter fails (D7) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-007 | 2026-09-13-gate-correctness | 20 | 3.1 Pattern arm scans tag-window added lines under --all (D4) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-008 | 2026-09-13-gate-correctness | 21 | 3.2 Add `--base <ref>` for per-PR scoping (D4) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-009 | 2026-09-13-gate-correctness | 22 | 3.3 Update README CI section + tool warning text + drift-scan header to the true contract (D4) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-010 | 2026-09-13-gate-correctness | 23 | 3.4 Fixture: committed critical violation visible to --all in clean tree (D7) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-011 | 2026-09-13-gate-correctness | 26 | 4.1 scene_inventory.py: drop ET.parse, normalize node paths, keep orphan failures (D2) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-012 | 2026-09-13-gate-correctness | 27 | 4.2 Fixtures: minimal valid scene passes; nested button with handler passes; true orphan fails (D2, D7) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-013 | 2026-09-13-gate-correctness | 28 | 4.3 blankTestModulesRust: count braces from attribute line (D5) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-014 | 2026-09-13-gate-correctness | 29 | 4.4 Fixtures: single-line and multiline cfg(test) forms both exempt (D5, D7) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-015 | 2026-09-13-gate-correctness | 32 | 5.1 Add tests/test to SOURCE_DIRS (D6) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-016 | 2026-09-13-gate-correctness | 33 | 5.2 Fix test-file classification (real basename match) (D6) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-017 | 2026-09-13-gate-correctness | 34 | 5.3 Fixtures: 550-line tests/test_big.py → TEST_HARD warning class, not SRC_HARD error (D6, D7) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-018 | 2026-09-13-gate-correctness | 37 | 6.1 Remove dead isCommentLine branch and no-op test-scope-inversion block in guardrails-scan.mjs (L1) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-019 | 2026-09-13-gate-correctness | 38 | 6.2 Remove unused mkdtemp isolation dir in run-tests.mjs (L7) | still-open | Roger | HUBG-12 |
| RECON-13_gate_correctness-020 | 2026-09-13-gate-correctness | 39 | 6.3 Full suite green; CHANGELOG entry; version bump per release gate | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-001 | 2026-09-13-rule-enforcement-gaps | 10 | 1.1 Implement SEMANTIC-005 useEffect dependency check (D1, Q1) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-002 | 2026-09-13-rule-enforcement-gaps | 11 | 1.2 Flip unimplemented rules to enabled:false + not-implemented | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-003 | 2026-09-13-rule-enforcement-gaps | 13 | 1.3 Rules-hygiene check: enabled-without-checker fails (D7) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-004 | 2026-09-13-rule-enforcement-gaps | 16 | 2.1 Delete extracted-rules.json; add docs mapping each rule to its | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-005 | 2026-09-13-rule-enforcement-gaps | 18 | 2.2 Update README tree listing and any rule-count references (D2) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-006 | 2026-09-13-rule-enforcement-gaps | 21 | 3.1 spec_traceability.py: per-extension comment syntax (D3) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-007 | 2026-09-13-rule-enforcement-gaps | 22 | 3.2 findings_to_spec.py: emit marker hint in the file's own syntax (D3) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-008 | 2026-09-13-rule-enforcement-gaps | 23 | 3.3 Fixture: `# spec:` in .py satisfies blocking mode | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-009 | 2026-09-13-rule-enforcement-gaps | 26 | 4.1 Overlay merge for rules + allowlist via gate_overlay semantics (D4) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-010 | 2026-09-13-rule-enforcement-gaps | 27 | 4.2 Honor .guardrailsignore in the scan (D4) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-011 | 2026-09-13-rule-enforcement-gaps | 28 | 4.3 Flip shipped families to enabled:false (D6) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-012 | 2026-09-13-rule-enforcement-gaps | 29 | 4.4 Fixture: project overlay allowlist entry covers project hit | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-013 | 2026-09-13-rule-enforcement-gaps | 32 | 5.1 schema-contract.json reader + example file (D5) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-014 | 2026-09-13-rule-enforcement-gaps | 33 | 5.2 Locally-modified-script detection with migration message (D5 risk) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-015 | 2026-09-13-rule-enforcement-gaps | 34 | 5.3 AGENTS.md database section rewrite (handoff to ci-templates-docs) | still-open | Roger | HUBG-12 |
| RECON-13_rule_enforcement_gaps-016 | 2026-09-13-rule-enforcement-gaps | 37 | 6.1 Suite green; CHANGELOG; version bump per release gate | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-001 | 2026-09-13-runner-monitor | 10 | 1.1 hub/ Python service: /enroll, /heartbeat, /health endpoints + | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-002 | 2026-09-13-runner-monitor | 13 | 1.2 runners.json JSON schema + redacted example committed (D3) | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-003 | 2026-09-13-runner-monitor | 14 | 1.3 Hub Containerfile + Podman quadlet template under | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-004 | 2026-09-13-runner-monitor | 18 | 2.1 scripts/runner-enroll.sh: enroll against the hub's local-network | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-005 | 2026-09-13-runner-monitor | 20 | 2.2 Hub: enrollment-token verification, per-runner heartbeat token | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-006 | 2026-09-13-runner-monitor | 22 | 2.3 Tests: enroll → heartbeat → stale cycle against a fixture hub on | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-007 | 2026-09-13-runner-monitor | 26 | 3.1 Poll runner status + queued-run age per registered repo (D5: | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-008 | 2026-09-13-runner-monitor | 28 | 3.2 Poll check-run conclusions on watched branches (D5: gate results) | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-009 | 2026-09-13-runner-monitor | 29 | 3.3 Poll scheduled drift-scan presence/recency (D5: drift) | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-010 | 2026-09-13-runner-monitor | 32 | 4.1 Alert engine: dedupe by (repo, check-class, runner), JSONL alert | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-011 | 2026-09-13-runner-monitor | 34 | 4.2 GitHub-issue notifier with `devgate-monitor` label (outbound API | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-012 | 2026-09-13-runner-monitor | 36 | 4.3 Dead-man switch: hub publishes its last-poll/last-alert timestamp | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-013 | 2026-09-13-runner-monitor | 42 | 5.1 docs/runner-monitor-monitor-hub.md: volume, token drop-in, enrollment | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-014 | 2026-09-13-runner-monitor | 45 | 5.2 secrets-hygiene check: no tokens/IPs/hosts in committed files | still-open | Roger | HUBG-12 |
| RECON-13_runner_monitor-015 | 2026-09-13-runner-monitor | 48 | 6.1 Suite green; README pointer from templates/runner/README.md; | still-open | Roger | HUBG-12 |
| RECON-01_devgate_spec_coherenc-001 | 2026-10-01-devgate-spec-coherence-service | 378 | arm64 execution profile + manifest entry in the registry (coh-id-04). **GATED ON HARDWARE, 2026-09-28 (owner: "we don... | still-open | Roger | HUBG-12 |
| RECON-01_devgate_spec_coherenc-002 | 2026-10-01-devgate-spec-coherence-service | 1346 | Stage 3 readiness review before any enforced fleet rollout. | still-open | Roger | HUBG-12 |
| RECON-03_fix_specs_gate_audit_-001 | 2026-10-03-fix-specs-gate-audit-2026-09 | 557 | **Spoke coverage measured: ci-host-a serves 17 GH runners, heartbeats 4.** | still-open | Roger | HUBG-12 |
| RECON-03_fix_specs_gate_audit_-002 | 2026-10-03-fix-specs-gate-audit-2026-09 | 584 | **Private-repo hosted risk, measured: every spoke token on ci-host-a is | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-001 | 2026-10-13-add-oap-evidence-consumer | 19 | 0.1 Confirm OAP native authority/effect package has passed its own | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-002 | 2026-10-13-add-oap-evidence-consumer | 28 | 0.3 Select one exact OAP consumer operation and one DevGate subject; record | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-003 | 2026-10-13-add-oap-evidence-consumer | 34 | 1.1 Adopt and validate `mapping.md` against the existing result, | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-004 | 2026-10-13-add-oap-evidence-consumer | 38 | 1.2 Define optional OAP→DevGate evidence assertion with producer identity, | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-005 | 2026-10-13-add-oap-evidence-consumer | 48 | 1.4 Define tenant/audience/direction authorization fields without making | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-006 | 2026-10-13-add-oap-evidence-consumer | 76 | 2.3 Prove local/CI/artifact adapter parity against the actual DevGate | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-007 | 2026-10-13-add-oap-evidence-consumer | 80 | 2.4 Preserve external producer identity; never relabel OAP or Guardrails | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-008 | 2026-10-13-add-oap-evidence-consumer | 94 | 3.1 Run one real producer→artifact→verifier→consumer path with no | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-009 | 2026-10-13-add-oap-evidence-consumer | 98 | 3.2 Record unavailable/unexercised producer paths as explicit non-PASS; | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-010 | 2026-10-13-add-oap-evidence-consumer | 102 | 3.3 Compare pinned local/CI results and publish limitations/retention. — | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-011 | 2026-10-13-add-oap-evidence-consumer | 104 | 3.4 Obtain independent review before any mandatory use. — | still-open | Roger | HUBG-12 |
| RECON-13_add_oap_evidence_cons-012 | 2026-10-13-add-oap-evidence-consumer | 109 | No network API, sidecar, webhook, admin UI, required check, or central | still-open | Roger | HUBG-12 |
| RECON-13_harden_oap_evidence_v-001 | 2026-10-13-harden-oap-evidence-verification | 55 | 1.3 Implement the proposed `contract-v2.md` body/signature shape, full 64-hex key ID, domain-separated signed bytes, ... | still-open | Roger | HUBG-12 |
| RECON-13_harden_oap_evidence_v-002 | 2026-10-13-harden-oap-evidence-verification | 80 | 3.1 Exercise actual DevGate producer→v2 bounded raw artifact→strict parser→vetted verifier→independently provisioned ... | still-open | Roger | HUBG-12 |
| RECON-13_harden_oap_evidence_v-003 | 2026-10-13-harden-oap-evidence-verification | 83 | 3.4 Independent security reviewer and OAP owner assess full producer→receiver evidence and one named operation; appro... | still-open | Roger | HUBG-12 |

## The census

- Packages with unchecked archived tasks: 10
- Unchecked archived tasks: 110
- Dispositions: 110 still-open (owner Roger; successor HUBG-12)

# DevGate — AI-assisted development quality gates

[![Sponsor](https://img.shields.io/badge/Sponsor-TheArchitectit-FF69B4?style=flat&logo=github-sponsors)](https://github.com/sponsors/TheArchitectit)

DevGate is a language-agnostic quality gate for AI-assisted development. It
ships test isolation, regression scanning, deploy gates, scheduled drift scans,
CI workflow templates, a self-hosted runner standard, agent-behavior skills,
and runner-fleet monitoring.

**AIGGP (Agent Intelligence Gate Loop Guardrails Platform) names a unification
direction; the cross-product guardrails unification itself is still a
proposal.** The distinction is intentional: the gates and evidence described
below are DevGate capabilities. The one OAP-adjacent capability that ships
today is the observe-only OAP evidence v2 pipeline described under
[OAP evidence v2 pipeline](#oap-evidence-v2-pipeline-observe-only) — it is
non-authorizing by construction and is not an OAP integration.

DevGate does not rearrange your code. It imposes no directory layout, language,
package manager, or test framework. It looks at what you have and gates it.

## MSP and ISP ecosystem — proposed connectivity

**This repository:** Local CI quality evidence and runner monitoring. [Design](openspec/changes/design-provider-tenancy/design.md) · [Sprints](openspec/changes/design-provider-tenancy/sprint-plan.md) · [Tasks](openspec/changes/design-provider-tenancy/tasks.md)

**Design, not deployed topology.** Solid arrows identify existing interface families, not verified live connections. Dashed arrows are proposed integrations or controls. The customer boundary repeats for every tenant. No product needs access to a shared customer database.

```mermaid
flowchart TB
  Ops[Provider NOC and delegated operators] --> Portal[Mission Control dashboards]
  User[Customer administrators and viewers] --> Portal
  Portal -. scoped session .-> IAM[Identity, membership and policy]
  Portal -. authorized summaries .-> Rollup[(Provider summary store)]
  subgraph Customer[One isolated customer data plane]
    MC[Mission Control tenant API]
    Agent[OpenAgent Platform: workflows and RMM]
    Router[R.A.D.1.C.A.1: native A2A and retrieval]
    MCP[OpenMCP: tools and plugins]
    GW[RAD Gateway: model policy and usage]
    Broker[Tenant connector broker and vault]
    Fleet[AIGGP DevGate hub and local CI workers]
    Export[Redacted snapshot and audit exporter]
    MC -->|Native A2A and MCP| Router
    MC -->|Model API| GW
    MC -. Delegated work .-> Agent
    Agent -. Scoped task .-> Router
    Router -. Approved tool .-> MCP
    Router -. Optional inference .-> GW
    Agent -. Approved inference .-> GW
    MC -. CI policy .-> Broker
    Fleet -. Local evidence .-> MC
    Fleet -. Optional feed lease .-> Broker
    Agent -. Service connectors .-> Broker
    MCP -. Tool capability .-> Broker
    MC -.-> MDb[(Portal DB)]
    Agent -.-> ADb[(Agent DB)]
    Router -.-> RDb[(Task and retrieval DB)]
    MCP -.-> TDb[(Tool state DB)]
    GW -.-> GDb[(Usage and routing DB)]
    MC -. Scoped receipts .-> Export
    Agent -.-> Export
    Router -.-> Export
    MCP -.-> Export
    GW -.-> Export
    Fleet -.-> Export
  end
  Portal -. Authorized drill down .-> MC
  IAM -. Short lived grants .-> MC
  Export -. Signed minimal snapshots .-> Rollup
  Broker -. One dedicated App per connected tenant .-> GH[GitHub.com]
  Broker -. Restricted adapters .-> Systems[MSP ticketing and backups / ISP NMS, IPAM and OSS-BSS]
  GW -->|Approved destinations| Models[Local or permitted external models]
  Infra[infra-info: deployment and recovery records] -. Documents only .-> Portal
```

| Initiator → destination | Contract and authority |
| --- | --- |
| Portal → customer API | Individual identity, explicit delegation, customer-wide or narrower dashboard scope. Provider rollups never query tenant databases. |
| MC → OpenAgent → router | One workflow owner; recheck delegated authority at every hop. Direct MC → router remains available. No mandatory relay. |
| MC → router / Gateway | Native task send uses `/v1/a2a/tasks/send`; status paths differ: router `/a2a/tasks/{id}`, Gateway `/v1/a2a/tasks/{id}`. A model `/v1` base is not an A2A origin. |
| Router → OpenMCP | Versioned discovery and approved, idempotent tool calls. Bind session, exact intent and workspace. Do not reuse model or browser credentials. |
| MC, agents or router → RAD Gateway | Per-customer model grants, destination policy, cost limits and redacted usage. No cross-customer fallback. |
| Local CI → MC; broker → GitHub | Local reporting by default. One reader per feed; scoped App installations, budgets and deduplication. Enterprise support is future work. |
| Services → exporter → provider | Signed, time-bounded summaries only. Missing telemetry is unknown, not zero. Operator evidence stays within its authorized scope. |

Responses return to the initiating service with a correlation ID. Each service enforces its own authorization and owns its database, keys and recovery plan. **No compliance or interoperability certification is implied.**

## What ships today

DevGate catches fast problems—SQL injection, unhandled promises, committed
credentials, unvalidated input, and other known patterns—and slow problems such
as dependency rot, base-image drift, and unnoticed CI changes.

The important behavior is evidence honesty:

- A scan that evaluated nothing reports `NOTHING SCANNED`; it does not print
  `clean`.
- A test run that discovers zero files does not exit 0.
- A gate that cannot run reports that it could not run.
- A green test command is not a claim that the tests are meaningful. Behavioral
  and contract evidence are stronger than presence checks.

DevGate ships bounded gate results, sealed/secret-redacted evidence, scoped
exceptions, and coherence-run records. These are DevGate artifacts and are not
an organization-wide security kernel, an OAP authorization, or a full
cross-product platform.

## Quick start

```bash
# Local tooling checkout (recommended). The path is part of the layout
# contract: gates resolve the project root as the parent of `.devgate/`.
git clone https://github.com/TheArchitectit/AIGGP-Agentic-Framework.git .devgate
```

`PREVENT-SUB-001` makes this a **local** checkout on purpose. Do **not** run
`git submodule add` and commit the registration: a `.gitmodules` change naming
`DevGate-Agentic-Framework` (or `agent-guardrails-template`) is a `critical`
violation. Keep `.devgate/` out of the consumer repo (gitignore it) and push
only your own code fixes — the gates stay in sync by re-pulling the checkout,
not by committing it.

For the operational contract — initializing a registered-but-uninitialized
submodule, naming every vendored tree in `skip_dirs` before the first gate run,
and the parent-repo commands that must run from the project root — see
[docs/SUBMODULE_WIRING.md](docs/SUBMODULE_WIRING.md).

### What you get

```
.devgate/
├── .guardrails/
│   ├── failure-registry.jsonl          # Append-only bug history
│   ├── pre-work-check.md               # Mandatory pre-work checklist
│   ├── silent-success-allowlist.json   # Simulated-success markers
│   └── prevention-rules/               # Pattern, AST, and silent-success rules
├── scripts/                            # The gates (see Components below)
├── hub/                                # Runner monitor + spec coherence service
├── container/                          # Pinned evaluator image and profiles
├── templates/                          # CI, runner, monitor, and agent skills
├── openspec/                           # Capability specs and change packages
├── tests/                              # Behavioral test suite
├── docs/                               # Onboarding, release, audit, and runbooks
├── .github/workflows/                  # DevGate's own CI
├── AGENTS.md                           # Directions for AI agents
├── LICENSE                             # BSD 3-Clause
└── README.md                           # This file
```

`openspec/specs/` is the normative contract each gate implements. `scripts/`
holds the gates listed under [Components](#components), and `hub/` holds the
runner-monitor and coherence services.

The [OpenSpec index](openspec/INDEX.md) links published requirements, active
changes and archived packages. The [DG-02 batch index](openspec/changes/archive/2026-12-10-dg-02-evidence-ledger-reconciliation/README.md)
links the evidence for 160 detailed reviews. The next row is `DG02-U-161`. All 182 baseline rows remain
`UNPROVEN`.

The active [bounded sweep-hardening qualification](openspec/changes/qualify-sweep-hardening/proposal.md)
defines rate-limit classification, durable resume, declared/reached/scanned
coverage, and complete-versus-findings exit semantics. Its initial tests use
synthetic transport responses and clocks; operational fleet dispatch remains a
separate owner decision.

The [v1.4.5 release source evidence](docs/release-evidence/AIGGP-v1.4.5-source-candidate.md)
records the qualified hub credential-lifetime source
(`d31d48d430208a117293fe610cf54de5882a09f5`, landed patch-identically on the
v1.4.4 line), the 7-of-7 CI-HOST-A native/App pairs, the preserved
first-candidate fixture failures and correction, and the scope limits —
Gateway adoption of the `daemon-03`/`daemon-04` evidence remains a separate
downstream act.

The [v1.4.4 release source evidence](docs/release-evidence/AIGGP-v1.4.4-source-candidate.md)
records the qualified sweep-hardening and CI token-readback source
(`89fcd0112e2193b15ebfc9fadb34727bd484e372`, containing the qualified sweep
commit `137ee77066deea972425707e2e6a93054463c959`), each topic's seven
CI-HOST-A native/App pairs, the preserved earlier-candidate failures, and the
scope limits (no publication, no live fleet sweep, no Gateway adoption —
the separate daemon-token candidate stays with Gateway and the operator).

The active [v1.4.3 Go-marker release qualification](openspec/changes/qualify-v1.4.3-go-marker-release/proposal.md)
tracks exact-source checks, publication, digest promotion and downstream
handoff as separate evidence. The [v1.4.3 source candidate evidence](docs/release-evidence/AIGGP-v1.4.3-source-candidate.md)
records source qualification, seven successful CI-HOST-A native/App pairs, and the AIGGP-only full-history result; release-tag evidence and image promotion are tracked separately.
Public receipts for [v1.4.1](docs/release-evidence/AIGGP-release-v1.4.1-18-paired-receipts.md)
and [v1.4.2](docs/release-evidence/AIGGP-v1.4.2-verification.md) are restored
under `docs/release-evidence/` and linked from DG-22.

The active [CI token-selection readback qualification](openspec/changes/qualify-ci-token-readbacks/proposal.md)
keeps T1 App and T2 repository-token choices explicit in the owner workflows,
with synthetic resolver and always-run routing evidence only; live fallback,
fleet, and release runs remain `NOT_RUN`.

Use the [sprint dispatch guide](openspec/SPRINTS.md) to select a workstream, assign a writer and a separate auditor, and find the applicable session adapter. Each published capability and active change has a plan in the index.

Run `python3 scripts/spec_index.py --write` to regenerate the catalog and its
status table. The generator reads the package files, requirement headings,
closure cells, status lines and ledger records. CI runs the same generator
with `--check` to detect drift. For state transitions,
`scripts/spec_state_gate.py` reconciles the
edited requirements against rows added to `openspec/state-ledger.jsonl` and
requires two resolved commits, a marked source change in that window, and a
sealed evidence bundle for any terminal closure. It is enforced in two places,
and neither one prevents a transition from reaching `main`:

- **Locally, it blocks.** `scripts/hooks/pre-commit` runs the gate against the
  staged change before the commit exists. Install it per clone with
  `git config core.hooksPath scripts/hooks`; `git commit --no-verify` bypasses
  it, and a clone that never ran the install has no block at all.
- **In CI, it only reports.** `.github/workflows/spec-state.yml` audits the
  pushed range on `main` after the ref has moved. A failure there is detection
  after the fact: the repair is a follow-up commit, never a rewrite of `main`.

### Run the gates

Scripts auto-detect the project root (the parent of `.devgate/`) and scan source
files regardless of language or directory structure. Prerequisites:
`.guardrails/scope.json` (scan scope), the fail-closed overlay configs
(`charset-allowlist.json`, `manifest-joins.json`, `silent-success-allowlist.json`),
pinned gitleaks on PATH, `typescript@5` for the semantic scan, and a
pytest-capable `python3` for `run-tests.mjs` — see
[docs/NEW_REPO_ONBOARDING.md](docs/NEW_REPO_ONBOARDING.md) for shapes and pins.

```bash
node .devgate/scripts/guardrails-scan.mjs         # pattern scan, all source types
node .devgate/scripts/semantic-scan.mjs           # AST scan (TS/JS; skips if none)
node .devgate/scripts/run-tests.mjs               # isolated per-file test runner
python3 .devgate/scripts/regression_check.py --staged --pre-commit   # regression + file size
bash .devgate/scripts/deploy.sh 1.0.0             # gated publish (npm/cargo/pip/go)
```

`--staged` sees only uncommitted work. On a clean checkout it prints
`NOTHING SCANNED` rather than a fake pass; add `--fail-if-empty` in CI to make
that exit 2. `--all` is a scheduled drift sweep; use `--base origin/main` for a
pull-request-style range.

### Open-item gates (wired 2026-11-15)

Six gates, two layers with distinct jobs. The local layer (git hooks) blocks
in the moment and is bypassable with `--no-verify` **by design**. The
authoritative record is the push-time CI job: on a repository that accepts
direct pushes to `main`, it **detects** a violation that has already landed —
it is never described as blocking, because it cannot block anything.

| Gate | Local hook (blocks in the moment) | Push-time CI (detects after landing) | Release preflight (blocks a release) |
|---|---|---|---|
| `scripts/tree_clean_check.py` | pre-commit | — (needs the working tree) | — |
| `scripts/branch_drift_check.py` | pre-push | — (needs local ref tips) | — |
| `scripts/open_item_aging_check.py` | pre-commit | yes | — |
| `scripts/secret_rotation_check.py` | — | yes | yes |
| `scripts/surface_reach_check.py` | — | yes | — |
| `scripts/evidence_claim_check.py` | — | yes | yes |

Install the hooks per clone (this is local configuration, not a repo file, and
it is deliberately not auto-installed on clone):

```bash
git config core.hooksPath scripts/hooks
```

Inputs the ledger gates read: `docs/open-items-ledger.md` (dated open rows) plus
`docs/open-items-triage.jsonl` (one disposition per aged row), and
`docs/secret-rotation.jsonl` (one rotation record per detection).
`docs/surfaces.json` declares the surface groups and
`docs/evidence-claim-allowlist.txt` the declared marker-scan exemptions.
Every hook and preflight step fails closed on a missing gate script: a missing
gate is a hard error, never a silent pass. Nothing-scanned (exit 3) is not
green anywhere in this wiring.

## Components

| Gate or service | What it does |
|---|---|
| `guardrails-scan.mjs` | Regex rules across ten-plus languages, with reason-required inline exceptions. |
| `semantic-scan.mjs` | TypeScript-compiler AST checks; fails closed when JS/TS exists but the parser is unavailable. |
| `regression_check.py` | Changed-file failure-registry checks, file-size limits, package audit, and blocking soft violations. |
| `run-tests.mjs` | Per-file process isolation, up to eight workers, serial lanes, flake adjudication, and hang-on-exit detection. |
| `deploy.sh` | Gated build, test, lint, and publish for npm, cargo, pip, or Go projects. |
| `schema-health-check.mjs` | Adapter-based SQLite, PostgreSQL, and MySQL schema validation; skips when unconfigured. |
| `bundle-size-check.mjs` | Per-file build-output budget (vite's chunkSizeWarningLimit, made fatal) from a `.guardrails/bundle-size.json` overlay; fail-closed on empty input. |
| `findings_to_spec.py` | Converts registry entries and live findings into OpenSpec requirement skeletons. |
| `hub/` | Shipped runner-fleet monitoring and spec-coherence services. |
| `tools/oap_produce.py` | Observe-only OAP evidence v2 producer CLI — NDJSON envelopes over stdout for a co-located receiver; no socket, no effect. |
| `game_session_start.py` | Validates `aiggp.session/v1`, enforces the determinism seed rule, emits kind-filtered, honest-empty advisory blocks, and appends accepted sessions to `.guardrails/sessions.jsonl`. |
| `engines/godot/game_session_hooks.gd` | Godot adapter for play sessions; wired in the MergeKingdom testbed. A shipped target still needs a consumer-approved Python/runtime path. |
| `templates/hooks/` | Thin session-start adapters for Claude Code, pi-extension, Codex, OpenCode, and MiMo. The phase-gate matrix (`game-matrix-01..03`) remains planned, not enforced. |
| `hub/sessions.py` | Defensive session-log ingestion and registry joins. A tested library, not an HTTP route; `hub/server.py` does not expose it. |
| `fleet-manager/` | Tested value, contract, planning, and reconciliation boundary. It has no live Podman/Docker adapter or executor and is not a shipped fleet manager service. |
| `open_item_aging_check.py` | Aged open item needs a live triage disposition; an expired deferral fails. Reads an explicit backlog and triage ledger. |
| `branch_drift_check.py` | A local ref reachable from no advertised remote ref is drift; an archived commit is a recorded decision. |
| `tree_clean_check.py` | Classifies working-tree entries (committed change, declared generated churn, mode-only churn, real dirt); only real dirt fails by default. |
| `secret_rotation_check.py` | Scrubbing from `HEAD` is not revocation; an unrevoked detection past its window fails the rotation ledger. |
| `surface_reach_check.py` | Every declared surface of one artifact must exist and hold identical content. |
| `evidence_claim_check.py` | `DEFERRED` needs owner, reason, and a future review date; mocks and stubs must point at the real thing or a tracked issue. |

The six open-item gates run at the enforcement points listed above.
Push-time CI reports findings after a change lands. The local hook and
release preflight block the checks assigned to them. The
`tests/test_open_item_gates.py` fixtures exercise passing, failing, and empty
inputs, including deterministic results for the surface reach check. See
the [archived OpenSpec change](openspec/changes/archive/2026-11-20-add-open-item-gates/)
for the gate contracts and wiring.

### Corruption review boundaries

Ordinary corruption checks remain strict when no detached receipt is configured. The opt-in detached mode accepts an external review only when its digest, repository/run, full base, target tree, and complete finding inventory match; a stale or mismatched review cannot suppress findings. The separately opt-in protected-transition mode is still active work, and neither mode falls back to the other. This evaluator support does not provision production authority or enable protected CI. See the [published detached-review contract](openspec/specs/data-corruption/spec.md), the [archived package plan](openspec/changes/archive/2026-11-27-consume-detached-corruption-review/sprint-plan.md), the [protected-transition runbook](docs/runbooks/reviewed-corruption-transitions.md), and the [active provisioning plan](openspec/changes/provision-exact-corruption-reviews/sprint-plan.md).

### Releases and documentation

Product changes on `main` must be released, not accumulated behind a green
version-file check. `scripts/deploy.sh <version>` folds the `Unreleased`
notes into a dated `CHANGELOG.md` section, updates `VERSION`, commits and
annotates the release, runs the gates, and pushes the commit and tag. Before
tagging it regenerates and verifies `CHECKSUMS.sha256` (the shipped artifact
digests) and checks the staged index for shebang'd files that lost `100755`,
so neither a stale manifest nor a mode drop can be tagged; CI verifies both
again on the pushed commit. The
tag-triggered **Release Published** workflow creates and verifies the GitHub
Release; **Release Coverage** rejects an untagged `main` HEAD. Generated
fleet/spec trend-report-only pushes are explicitly skipped, not counted as
product releases; the skip compares against where `main` was (`HEAD^1`), so a
merge that brought only those reports is skipped too. `gh release create`
failure in the deploy pipeline is fatal,
not a warning followed by a false `PUBLISHED` line.

Keep `README.md` aligned with the shipped behavior in the same slice: a tested
library, a wired integration, and a deferred runtime are different states and
must not be described as the same thing.

### Rules and test evidence

Rules are data, not code: pattern rules, silent-success rules, and an AST-rule
catalog are checked by `scripts/rules_check.py`. Two AST checks ship with
checkers (Promise `.catch` and React `useEffect` dependencies); catalog entries
without checkers are advisory and disabled.

Most pattern rules cover TypeScript/JSX/TSX/Svelte, Python, Go, Rust,
GDScript, Kotlin, Java, Ruby, PHP, YAML/CI configuration, Dockerfiles, and
shell. Agent-behavior rules live in skills because a file scanner cannot enforce
them.

The isolated runner discovers `.test.js` / `.spec.js` files for `node --test`
and `test_*.py` / `*_test.py` files for `pytest`.

```bash
DEVGATE_TEST_TIMEOUT=120000    # per-file hard cap in ms
DEVGATE_TEST_POOL=8            # parallel worker count
DEVGATE_TEST_HANG_MS=10000     # silence threshold before force-kill
```

Grade evidence accurately:

- **Behavioral:** calls the real code path and asserts the outcome.
- **Contract:** parses or validates the real produced artifact.
- **Presence:** checks a substring or file exists; this detects deletion, not
  breakage, and must not be reported as strong testing.

### Regression scanner

`scripts/regression_check.py` cross-references changed files with the append-only
failure registry, enforces source/test size limits, audits packages, and supports
`--base REF` and `--all`. A zero-file scope prints `NOTHING SCANNED`; it never
uses an empty scope as evidence of a clean result.

### Pattern and semantic scanners

`guardrails-scan.mjs` walks detected source files and supports
`guardrails-allow RULE-ID: <reason>` and file-scope
`//! guardrails-allow-file RULE-ID: <reason>` annotations. Reasons are required.

`semantic-scan.mjs` implements `SEMANTIC-001` (Promise `.then()` chains without
`.catch()`). If TypeScript/JavaScript exists and the parser is unavailable, it
fails with the install command. A project that knowingly cannot provide the
parser may set `DEVGATE_SEMANTIC_REQUIRED=0`; that is reported as `SKIPPED`, not
green.

### Deploy pipeline

| If found | Commands used |
|---|---|
| `package.json` | `npm run build`, `npm test`, `npm run lint`, `npm publish` |
| `Cargo.toml` | `cargo build --release`, `cargo test`, `cargo clippy`, `cargo publish` |
| `pyproject.toml` / `setup.py` | `pytest`, `twine upload` |
| `go.mod` | `go build`, `go test` |
| `project.godot` | Skips build; run Godot headless tests manually. |
| None of the above | Skips build/test; tag is pushed and publishing remains manual. |

### Schema health

Create `<project>/.guardrails/schema-health.json`; never edit files inside
`.devgate/`:

```json
{
  "adapter": "postgres",
  "expected_columns": [
    ["users", "id", "TEXT NOT NULL PRIMARY KEY"],
    ["users", "email", "TEXT NOT NULL UNIQUE"]
  ]
}
```

A half-configured gate fails loudly. `--db <path>` or `DEVGATE_DB_PATH` supplies
the connection string.

### Failure registry and findings-to-spec loop

`.guardrails/failure-registry.jsonl` records affected files, root cause,
prevention rule, and status. When a file changes, the regression scanner checks
it against active failures.

```bash
python3 .devgate/scripts/findings_to_spec.py --list        # dry run
python3 .devgate/scripts/findings_to_spec.py               # group by category
node .devgate/scripts/guardrails-scan.mjs 2>&1 \
  | python3 .devgate/scripts/findings_to_spec.py --stdin   # fold live findings in
```

`spec_traceability.py` discovers requirements in both
`openspec/specs/<capability>/spec.md` and active change-package specs. The loop
is: `log_failure.py` records a bug → `findings_to_spec.py` turns it into a
requirement → a `// spec: <id>` marker ties the fix back to that requirement.

## Runner fleet monitoring (`hub/`)

The active [monitor credential-lifetime qualification](openspec/changes/2026-12-02-ci-daemon-token-lifetime/sprint-plan.md)
ships both sides of the opt-in contract: the atomic 30-minute producer under
`templates/runner-monitor/` and the expiry-aware `hub/github_client.py`
consumer. Native deployment, live soak, release, fleet, and external-adoption
claims remain separate until independently evidenced.

The stdlib-only hub watches a self-hosted runner fleet from one machine. Spokes
enroll with one-time tokens and heartbeat with per-runner revocable tokens;
only salted hashes are stored at rest. The hub polls the GitHub API for runner
online state, queue-drain age, watched-branch check conclusions, and drift-scan
recency, combining those with heartbeats as independent evidence channels.

Alerts are deduplicated by `(repo, check-class, runner)`: one GitHub issue per
key, recurrence as a comment, and every event appended to an append-only JSONL
log. `scripts/hub-watchdog.sh` fails its systemd unit when the hub dies—the hub
cannot report its own death. The service binds loopback by default; read
[docs/runner-monitor-monitor-hub.md](docs/runner-monitor-monitor-hub.md) for
TLS, firewall, and exposure notes.

The runner standard in `templates/runner/` installs the official
`ghcr.io/actions/actions-runner` image on your hardware as a Podman quadlet.
`runner-enroll.sh`, `runner-heartbeat.sh`, and `runner-image-cycle.sh` manage
enrollment, health reporting, and pinned evaluator-image convergence.

## Spec coherence service (`hub/coherence/` + `container/`)

The coherence service evaluates whether a repository meets its OpenSpec
specifications. An OpenSpec package, policy bundle, and signed evaluation
context produce a canonical result with the frozen exit-code matrix (0 PASS,
10 ADVISORY, 20 FAIL, 30–40 ERROR classes) plus sealed, secret-redacted
evidence. `python -m hub.coherence --request` runs the evaluator; `--launch-config`
runs it inside a digest-pinned, read-only, non-root, network-none Podman
container whose isolation is derived host-side.

The service and its decision/evidence stack are shipped DevGate components.
Adoption-ladder and fleet-integration work remains in progress; do not read the
service as an organization-security kernel or as OAP authority. See the
published [OpenSpec specs](openspec/specs/) for the normative contract and the
[archived design record](openspec/changes/archive/2026-10-01-devgate-spec-coherence-service/)
for the delivery history.

`scripts/coherence-local` runs the gate from a checkout through the same builder
and driver invocations used by the CI template. `--build-only` emits the request
and launch without a container; `--dry-run` prints the commands. The template's
command is replayed and byte-compared so local and CI paths are checked rather
than merely asserted to match.

## OAP evidence v2 pipeline (observe-only)

DevGate ships a complete, strictly-parsed, signature-verified **evidence
pipeline** for the `devgate.oap-evidence/v2` wire — and nothing on that path
authorizes anything. Every module carries `NON_AUTHORIZING = True`; a verified
envelope is a mathematical and binding statement about fixed bytes, never
authenticity, authorization, or permission to act.

The path: a DevGate evaluation seals result, evidence-manifest, and
detached-attestation bytes → `hub/coherence/oap_v2_producer.py` binds their
digests into a canonical v2 envelope and signs it →
`hub/coherence/strict_parse.py` parses the raw bytes under resource bounds and
rejects duplicate keys, unknown critical fields, invalid UTF-8, out-of-window
timestamps, unsupported versions, and status laundering **before
canonicalization** → the vetted Ed25519 verifier
(`hub/coherence/ed25519_vetted.py`, PyCA `cryptography`, strict cofactorless
profile; a pure-Python reference implementation with the same strict point
validation lives in `ed25519.py`) checks domain-separated signed bytes bound
to a 64-hex key id → `hub/coherence/trust_store.py` authorizes a key only from
a provisioned file (never from the artifact or caller input), with revocation
snapshots and key windows → `hub/coherence/replay_guard.py` enforces durable,
atomic replay/idempotency → `hub/coherence/oap_observer.py` renders a
non-authorizing observation.

Canonical JSON profile (`hub/coherence/canon.py`): sorted keys, ASCII
escaping, no duplicate keys, int64-only integers, floats rejected.

The producer CLI `tools/oap_produce.py` emits contract-v2 NDJSON envelopes
(`python tools/oap_produce.py --all`) so a co-located consumer can read them
from a real pipe. It opens no socket and performs no effect.

### Frozen cross-language vectors

`openspec/changes/archive/2026-10-13-add-oap-evidence-consumer/vectors/oap-evidence-v2-vectors.json`
freezes 13 canonical-byte / signature / verdict cases — one valid artifact,
the rest forgery, structural, timestamp-window, context, binding, and replay
negatives. The file is locked to LF by `.gitattributes`: byte-identity to the
committed file IS the contract. `tests/test_oap_evidence_vectors.py`
regenerates the vectors from the current code and asserts byte-identity plus a
SHA-256 pin, so silent drift in the producer, parser, trust store, or observer
fails CI. The vectors are Python-produced reference material; a second
implementation must reproduce them exactly.

### Mutation testing battery

`tests/mutation_battery_oap_acceptance.py` reintroduces the unsafe acceptances
the verifier exists to prevent — identity/low-order key acceptance in both
Ed25519 implementations and duplicate-key acceptance in the strict parser —
and requires the existing suite to kill each one (observed 3/3 killed, with
the negative control surviving). It is one of thirteen mutation batteries CI
runs on every push, alongside mutation-strength checks on the evidence module
and negative controls.

### Signature test split

The signature suite is split to stay under the file-size limit, with a
deliberate seam: `tests/test_oap_evidence_signature.py` pins the Ed25519
primitive itself (RFC 8032 positives, strict point validation, adversarial
forgery, cross-provider interop); `tests/test_oap_envelope_signature.py` pins
the envelope half (canonical bytes, sign/verify, evidence binding,
caller-keyring refusal, the bounded public surface, and the frozen schema
bytes).

### Schema pinning

The canonical DevGate schemas (`hub/coherence/schemas/*.schema.json`) and the
vector file are pinned twice: `.gitattributes` forces LF so a `core.autocrlf`
checkout materializes the committed bytes, and the tests carry SHA-256 pins
over those committed LF bytes. A pin once taken from a CRLF checkout passed on
Windows and failed on Linux; the LF rule makes one pin correct everywhere.

### Secret-scan allowlist model

The pinned gitleaks scan (`scripts/secret-scan.sh`, checksum-verified binary,
version-pinned in CI) reports findings as locations only — rule, path, line,
commit; never the secret value. Synthetic OAP fixtures that deliberately carry
credential-shaped placeholders are dispositioned by rule+path entries in
`.guardrails/secret-allowlist.json`, each with a reason on file. In a
full-history sweep an unmatched entry is reported **stale** rather than
silently ignored, so the allowlist cannot grow into a suppress-anything list.

### Honest limitation — the Go receiver is not here

This repository has no Go OAP receiver or consumer. Cross-language
conformance is exercised by the independent Go receiver (`cmd/oap-observer`)
in the sibling `openagentplatform` repository (branch
`feat/oap-evidence-v2-receiver`), which consumed this repo's producer output
across a process/language boundary with the expected verdicts for its cases —
local file transport, observe-only (see
`openspec/changes/archive/2026-10-13-add-oap-evidence-consumer/evidence-se4-local-pipe.md`).
That exercise stops short of deployed transport, full negative-fixture parity,
and acceptance: independent review has not happened. The frozen vectors in
this repository remain the conformance fixtures a second implementation must
reproduce exactly.

## Configuration and project overlays

All source file types are checked. The defaults in `scripts/regression_check.py`
are:

```python
SRC_SOFT = 300    # warning
SRC_HARD = 500    # blocks commit
TEST_HARD = 600   # test-file hard limit
```

A consuming project adds its own rules in a project-root `.guardrails/` overlay;
it never edits or copies the bundled baseline:

```
<project>/
├── .devgate/.guardrails/       # shared baseline; upstream-owned
├── .guardrails/                # this project's delta only
└── .guardrailsignore            # per-project scan scoping
```

Overlay rules merge by rule ID. Agent-behavior rules belong in skills, including
the Git safety, secrets, scope, and halt-condition rules listed in
`templates/skills/`.

This repository vendors the scanners at `scripts/` rather than under `.devgate/`,
so its own `.guardrails/scope.json` is the winning contract, not a delta over
one. It carries the full pinned `skip_dirs` list plus `extra_source_dirs` naming
the four roots the default candidate list does not cover — `actions`,
`fleet-manager`, `templates`, `engines`. Without those entries the size gate
reports them as `NOT IN SIZE-GATE SCOPE` and sizes none of their 68 source
files; with them (v1.3.35) it reports 0 scope gaps. When a new top-level source
directory is added here, add it to that list in the same commit.

## CI, runner templates, and agent skills

Seven workflow templates ship in `templates/github-workflows/`: guardrails
compliance, secret validation, file size, smoke gate, scheduled drift scan,
spec coherence, and specs validation. Each has a `SETUP` header and
`CUSTOMIZE` placeholders. `detect-host-ci.py` reads the host repository's
`runs-on:` labels instead of assuming `ubuntu-latest`.

DevGate runs its secret-scanning template on itself and reports findings by rule,
path, line, and commit—never by value. See
[.github/workflows/ci.yml](.github/workflows/ci.yml) for the reference CI and
its full test, scanner, traceability, and container-image jobs.

A job that needs a container engine (`podman build`, a digest-pinned
`podman pull`/`run`) needs a runner that *is not itself a container*: a nested
rootless podman cannot create a sub-userns inside a containerized runner's own
userns, so `newuidmap` fails regardless of subuid ranges, added capabilities or
userns mode. Route those jobs to a dedicated label — this repository uses
`runs-on: devgate-podman`, a host-level unprivileged runner on the same
self-hosted machine, with its own rootless podman storage, no sudo and no
podman socket. Keep every other job on the ordinary fleet label: a single
engine-capable runner is deliberate, not a pool.

A required CI step must not assume the `gh` CLI exists on a self-hosted runner.
The lane images ship the actions/runner toolchain and nothing else, so `gh` is
present only where someone installed it into a running container by hand —
which is why the release publisher talks to the REST API with `curl` instead,
and why `secret-fleet.yml` guards its `gh` calls behind `command -v gh`.

Six skills ship in `templates/skills/`: four-laws, scope-validator,
halt-conditions, production-first, commit-validator, and three-strikes. Agent directions are
in [AGENTS.md](AGENTS.md); template usage is in
[templates/README.md](templates/README.md).

## Verification records

The following references are records of checks at their cited hosted revision;
they are not claims that every proposed integration is deployed.

| Claim | Checked by | State |
|---|---|---|
| Specs validate under the strict delta grammar | `specs` job → `openspec validate --all --strict` | **GREEN** |
| Strict validation refuses malformed material | `specs` job → `scripts/specs-validate-negative-control.sh` | **GREEN** |
| `openspec/INDEX.md` is generated, not typed | `specs` job → `python3 scripts/spec_index.py --check` | **GREEN** |
| A spec-state transition cannot be declared without a ledger row, resolved commits, marked work, and sealed evidence | `scripts/hooks/pre-commit` (local block) + `spec-state` workflow (push-time audit) → `scripts/spec_state_gate.py`, with `scripts/spec-state-validate-negative-control.sh` (ten cases) | **GATE WIRED — pre-commit blocks locally (`--no-verify` bypasses); CI audits after the ref moved, it does not prevent** |
| The per-file runner discovers this repository's tests | `tests` job → discovered count ≥ 1 | **GREEN** |
| Scanners resolve the project root without escaping to an ancestor | `tests` job → `tests/test_scanner_root_anchor.mjs` | **GREEN** |
| A pushed commit cannot carry a credential into `main` | `secrets` job → `scripts/secret-scan.sh` | **GREEN** — [run 36048653103](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/36048653103) |
| The evaluator image builds reproducibly with frozen schemas | `container-image` job → `podman build` and schema load | **GREEN** |
| The recorded identity is fetchable by consumers | `container-image` job → anonymous pull by recorded digest | **GREEN** — [run 36055148205](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/36055148205) |
| The OAP v2 producer→parser→verifier→observer loopback rejects every recorded negative | `tests` job → `tests/test_oap_v2_conformance.py` and the OAP suite (146 tests, 147 subtests at `3d92411`) | **GREEN** — [run 37354967182](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/37354967182) |
| The frozen OAP vectors are byte-identical to the current code | `tests` job → `tests/test_oap_evidence_vectors.py` | **GREEN** — [run 37354967182](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/37354967182) |
| Reintroduced unsafe OAP acceptance is killed by a named test | `evaluator-integrity` job → `tests/mutation_battery_oap_acceptance.py` (3/3 killed, negative control survives) | **GREEN** — [run 37354967182](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/37354967182) |
| No credential-shaped finding is left uncovered by a disposition | `secrets` job → `scripts/secret-scan.sh` (0 uncovered on the pushed range in CI; 0 uncovered / 0 stale on a full-history sweep re-verified locally at `3d92411`) | **GREEN** — [run 37354967182](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/37354967182) |
| Every aged open item carries a live triage disposition | `open_item_aging_check.py` → `scripts/hooks/pre-commit` (local block) + `open-item-gates` workflow (push-time, **detects**) | **GATE WIRED — measured 2026-11-15: 6 open rows, 3 aged, 3 triaged, rc=0** |
| A scrubbed secret is not a revoked secret | `secret_rotation_check.py` → `open-item-gates` workflow (push-time, **detects**) + `scripts/release_preflight.sh` (blocks a release) | **GATE WIRED — RED on the 2026-11-15 measurement: 5 fixture-classification rows fail real-secret rules (OI-006)** |
| A change must reach every declared surface | `surface_reach_check.py` → `open-item-gates` workflow (push-time, **detects**) over `docs/surfaces.json` | **GATE WIRED — measured 2026-11-15: 10 forge-twin groups, 20 surfaces, rc=0** |
| An unevidenced DEFERRED/MOCK/STUB/TODO marker must carry a followable reference | `evidence_claim_check.py` → `open-item-gates` workflow (push-time, **detects**) + `scripts/release_preflight.sh` (blocks a release) | **GATE WIRED — RED on the 2026-11-15 measurement: 1 finding, `hub/alerts.py:67` (OI-005)** |
| Unclassified working-tree dirt blinds review | `tree_clean_check.py` → `scripts/hooks/pre-commit` only (needs the working tree; a CI checkout cannot see it) | **GATE WIRED — local block; measured 2026-11-15 on a clean clone rc=0, on the working tree it names the uncommitted change** |
| A local ref must exist on a remote or be explicitly archived | `branch_drift_check.py` → `scripts/hooks/pre-push` only (needs local ref tips; a CI checkout has none) | **GATE WIRED — local block; measured 2026-11-15: 5 drift refs on this clone (34/7/1/0/0 ahead)** |

## Proposed integrations and roadmap

The [AIGGP future readiness audit](docs/AIGGP-FUTURE-READINESS.md) maps
consumer delivery, runtime evidence, and monitor recovery to current
capabilities and proposed OpenSpec work.

### AIGGP unification — proposed, not shipped

AIGGP names a future direction: bring a separate agent-guardrails system into
DevGate so the projects can be evaluated together. The unification plan and
other open packages live in the private staging repository
[`TheArchitectit/repo-brainstorming`](https://github.com/TheArchitectit/repo-brainstorming)
under `devgate-open-changes/`. The stated plan is a non-squashed subtree merge
under `modules/guardrails/`, with the predecessor archived only after continuity
is proven.

The imported draft packages remain frozen for provenance in
[openspec/aiggp-source/](openspec/aiggp-source/). No AIGGP draft package is
implemented, and no DevGate gate or traceability ID wires those drafts into
shipped behavior. `guardrails-control-plane` is an integration design that
composes pinned components; it is not a shipped full platform.

The retired drafts `aiggp-00` (kernel truth model: signed envelopes, org CA,
append-only ledger, and waivers) and `aiggp-09` (runner enrollment/fleet
identity) described capabilities no product implements. DevGate's shipped
evidence bundles, HMAC attestation, scoped exceptions, and coherence-run ledger
are not those proposed organization-security-kernel capabilities. See the
[retirement record](openspec/changes/AIGGP-RETIREMENT-2026-10-02.md) and
[disposition record](openspec/changes/AIGGP-DISPOSITION-2026-10-03.md).

### OAP evidence integration — shipped observe-only, not authorized

The OAP evidence v2 pipeline ships (see
[OAP evidence v2 pipeline](#oap-evidence-v2-pipeline-observe-only)) — as an
observe-only, non-authorizing evidence path. It is still not a deployed OAP
integration or an effect-authority path: no OAP grant, identity issuer, effect
engine, network service, or production enablement ships, and the Go
receiver's acceptance is pending independent review.

Mandatory enablement remains blocked until the real producer → serialized
artifact → parser → cryptographic verifier → independent trust store → receiver
path is proven end-to-end (deployed transport, full negative-fixture parity on
the Go receiver) with malicious cases and approved by independent security and
OAP owners for one exact operation. Observe-only fixtures, the frozen vectors,
or a unit-level signature pass are not OAP integration.

## Development setup

The framework is a stdlib-first Python tree with a pytest suite and a Node
scanner lane. There is no package manifest; dependencies are pinned in CI
(Python 3.12, Node 22, TypeScript 5):

```bash
# pip
python3 -m pip install pytest cryptography==45.0.7
# or, with uv
uv pip install pytest cryptography==45.0.7

python3 -m pytest tests/          # full suite
python3 -m pytest tests/ -k oap   # the OAP evidence v2 suite alone
```

`cryptography` is pinned at 45.0.7 in both the suite job and the
evaluator-integrity job because the vetted Ed25519 provider behind the OAP
evidence v2 signature path must be the same version where tests run and where
mutations are killed — a skipped provider test cannot kill a mutation.

Strict OpenSpec validation uses the pinned CLI:
`npm install --no-save --no-audit --no-fund @fission-ai/openspec@1.14.3`
then `npx openspec validate --all --strict`.

## License

BSD 3-Clause

## Author

TheArchitectit

---

## ☕ Support This Project

If this project helps you, consider [sponsoring on GitHub](https://github.com/sponsors/TheArchitectit). Every donation goes straight back into the work — GPU hardware and cloud compute for AI development, API credits for the agents that build and test these projects, and keeping everything free and open source. As a solo architect shipping on nights and weekends, even a small monthly sponsor makes a real difference.

Help keep this project going — use a referral link below and both of us get credits!

| Service | Your Bonus | Details | Referral Code |
| --------- | ----------- | ----------- | ----------- |
| [**Neuralwatt**](https://portal.neuralwatt.com/auth/register?ref=NW-ROGER-ET3Y) | $5 in credits | Refer a friend — when they use $25 in compute, you both earn $5 in credits | `NW-ROGER-ET3Y` |
| [**Synthetic**](https://synthetic.new/?referral=UAWqkKQQLFkzMkY) | $10 in credits | Subscribe → both get $10 credit | `UAWqkKQQLFkzMkY` |
| [**Ozore**](https://ozore.com/?ref=cwe4kdx0) | 50% off first month | AI-ready cloud — code **lundrog50** | `lundrog50` |

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-TheArchitectit-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/TheArchitectit)

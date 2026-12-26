# DevGate — Agent Instructions

> **You are working in a project that uses DevGate as a quality gate.**
> DevGate is NOT the project you're building — it's a tool cloned in to enforce engineering standards.

## What DevGate Is

DevGate is a language-agnostic quality engineering framework. It provides:
- Pattern-based guardrails (SQL injection, unhandled promises, hardcoded creds, etc.)
- File-size enforcement (soft/hard limits, auto-detects source directories)
- Test isolation (per-file subprocess, parallel pooling, flake adjudication)
- Regression scanning (failure registry cross-reference)
- Deploy gating (clean tree → build → test → lint → scan → publish)
- Schema validation (adapter-based — SQLite, PostgreSQL, MySQL, or none)

## What DevGate Is NOT

- ❌ It is NOT your project's codebase
- ❌ It is NOT a starter kit or project template
- ❌ It is NOT an agent framework or AI model
- ❌ It does NOT impose architecture, language, database, or directory structure decisions
- ❌ It does NOT assume you use npm, SQLite, TypeScript, or any specific technology

## How It's Structured

```
your-project/               ← YOUR project code lives here (any structure, any language)
├── your source files...    ← Whatever directories your project uses
├── your config files...    ← package.json, Cargo.toml, pyproject.toml, go.mod, etc.
└── .devgate/               ← DevGate lives here (don't rename)
    ├── .guardrails/
    │   ├── failure-registry.jsonl
    │   ├── pre-work-check.md
    │   ├── silent-success-allowlist.json
    │   └── prevention-rules/
    ├── docs/
    │   ├── NEW_REPO_ONBOARDING.md  ← Wiring DevGate into a new repository
    │   ├── RELEASE_GATE.md         ← Release stages and why each exists
    │   └── WRITE_AUDIT_REVIEW.md   ← The four-gate agent process
    ├── scripts/
    │   ├── deploy.sh
    │   ├── baseline_ownership_check.py  ← base-own-01: bundled baselines name only this repo
    │   ├── guardrails-scan.mjs
    │   ├── log_failure.py          ← Append a failure-registry entry
    │   ├── regression_check.py
    │   ├── run-tests.mjs
    │   ├── schema-health-check.mjs
    │   ├── semantic-scan.mjs
    │   ├── silent-success-scan.sh  ← Simulated-success detector
    │   └── detect-host-ci.py       ← Host-repo CI/runner detector (secrets-redacted)
    ├── AGENTS.md           ← This file
    ├── LICENSE             ← BSD 3-Clause
    └── README.md
```

## Auto-Detection

DevGate scripts auto-detect your project's technology stack. You do NOT need to configure:
- **Project root** — found by walking up to find `package.json`, `Cargo.toml`, `pyproject.toml`, `go.mod`, `project.godot`, or `.git`
- **Source directories** — scans whatever exists (`src/`, `lib/`, `app/`, `scripts/`, `pkg/`, `cmd/`, `game/`, or project root)
- **Package manager** — npm, cargo, pip, or go detected automatically in `deploy.sh`
- **Test files** — `.test.js`, `.spec.js`, `test_*.py`, `_test.py` found anywhere in your project
- **Database engine** — schema-health-check defaults to `"none"` (skips) unless you configure it

## Before You Write Code

1. **Read `.devgate/.guardrails/pre-work-check.md`** — mandatory pre-work checklist
2. **Check the failure registry** — see if your files have known bug patterns:
   ```bash
   grep -f <(echo "your_file.py") .devgate/.guardrails/failure-registry.jsonl
   ```
3. **Understand the rules** — scan `.devgate/.guardrails/prevention-rules/pattern-rules.json` for the 32 prevention rules across 10+ languages

## Before You Commit

Run these gates (all must pass):

```bash
# Pattern scan (auto-detects your source files, any language)
node .devgate/scripts/guardrails-scan.mjs

# Semantic scan (TypeScript/JavaScript AST — skips if none found)
node .devgate/scripts/semantic-scan.mjs

# Regression check (file sizes, package audit, failure-registry patterns)
python3 .devgate/scripts/regression_check.py --staged --pre-commit

# Topology hygiene: infrastructure names (needs your deny-list; docs/TOPOLOGY-HYGIENE.md)
python3 .devgate/scripts/topology_hygiene.py --staged

# Silent-success scan (skips when no detector families are enabled)
bash .devgate/scripts/silent-success-scan.sh

# Schema health (skips if no database configured)
node .devgate/scripts/schema-health-check.mjs
```

When changing this framework's shipped scripts, stage new script paths, run
`python3 scripts/gen-checksums.py generate`, and commit `CHECKSUMS.sha256`
with the script changes. Verify the result with `python3 scripts/gen-checksums.py verify`.
The framework CI checks this inventory on pushes to `main`.

## The Four Gates (Write → Audit → Review → Commit)

DevGate's scanners catch *known* failure patterns. They cannot tell whether the work does what was asked, whether a test asserts anything, or whether an agent reported success it never achieved. So work moves through four gates:

| Gate | Actor | Definition of done |
|------|-------|--------------------|
| 1. Write | Writer agent | Only in-scope files changed; self-checked |
| 2. Audit | **Independent** agent | Evidence gathered first-hand; explicit verdict |
| 3. Review | Lead | Findings reconciled; gates re-run |
| 4. Commit & Push | Lead | Clean diff, documented message, pushed |

**The separation rule:** the agent that *writes* must not be the only agent that *validates*. The audit is performed by a **different agent in a different session**, and it sees the produced artifact — not the writer's reasoning. The lead reviews after the audit and is the **only** role that commits and pushes.

Never report a check as passed when it failed, was skipped, or was never run. Use `NOT_RUN` with the blocker stated — a gate falsely reported green is worse than one that was never run, because it removes the reason to look.

## OpenSpec Conventions

The spec tree is the source of truth for gate behavior, and two tools must
agree on it: the OpenSpec CLI (`openspec validate --all --strict`, which CI
runs as a hard gate) and the marker gate (`scripts/spec_traceability.py`).

- **Spec format**: every capability spec under `openspec/specs/` carries a
  `## Purpose` section, a `## Requirements` section with `### Requirement:`
  headings, and `#### Scenario:` blocks with **WHEN/THEN** bullets.
- **Requirement IDs**: every requirement carries an `<!-- id: <req-id> -->`
  marker right under its heading. ID namespaces: `mon-*` (monitor hub),
  `gate-*`, `base-*`, `doc-*`, `pub-*`, `rel-*`, `rule-*`, `scan-*`,
  `fw-ci-*`, `game-*`, `screen-*`, `coh-*` (spec-coherence service),
  `comm-*` (community sub-site capabilities), and the security requirements
  (`coh-sec-*`, `mon-sec-*`, `ci-sec-*`).
- **Source markers**: enforcing code carries `// spec: <id>` (C-family, JS)
  or `# spec: <id>` (Python/Ruby/shell) — both comment styles count; the
  marker line may carry several comma-separated IDs.
- **Changes** land through `openspec/changes/<change>/` (proposal, tasks,
  optional design + spec deltas). While a change is ACTIVE, its spec deltas
  are the authoritative draft for the capabilities they touch; publication
  into `openspec/specs/` happens at archive time together with a
  traceability re-run so requirement IDs are never double-counted. This is
  deliberate (the coherence service's GD-3): main specs and active-change
  deltas diverging is not drift.
- Regenerate the [OpenSpec index](openspec/INDEX.md) after adding, moving or
  archiving a requirement, change package or evidence batch. Run
  `python3 scripts/spec_index.py --write`, inspect the links and run
  `python3 scripts/spec_index.py --check` before committing.
- Keep each published capability plan in `openspec/sprints/capabilities/` and each active change plan beside its tasks as `sprint-plan.md`. Update the historical routing entry on archive. Preserve the independent audit and accountable owner decisions in the [sprint dispatch guide](openspec/SPRINTS.md).
- **Archive ceremony**: mark tasks complete → `openspec archive <change>`
  → `openspec validate --all --strict` → re-run `spec_traceability.py` →
  update CHANGELOG. A change whose tasks are all checked but which is not
  archived is process debt and shows up in audits.

## Gate Honesty (No Vacuous Green)

A gate that evaluated zero inputs is not a passed gate:

- `regression_check.py --staged` on a clean checkout has NOTHING to scan (it only sees uncommitted work). It prints a NOTHING SCANNED notice; treat that as no evidence. To audit committed content, run `--base <ref>` (e.g. `--base origin/main`) or `--all`. In CI use `--fail-if-empty` so zero-input runs fail the job.
- `semantic-scan.mjs` without the `typescript` parser FAILS (it could not evaluate your files). If the project knowingly cannot provide the parser, set `DEVGATE_SEMANTIC_REQUIRED=0` and report the gate as SKIPPED, never as green.
- Run the gates AT THE HEAD YOU PUSH. A green run on an earlier commit that later commits broke is a stale result — re-run after every change, before pushing.

### NOT_RUN has an owner

Every repo may report NOT_RUN, but not silently. A NOT_RUN/SKIP row must name
its blocker. `scripts/not_run_monitor.py` fails an anonymous skip; use
`--require-owner` and `--require-expiry` where the blocker is a decision. Zero
NOT_RUN rows means the monitor evaluated nothing (exit 3), never green. The
rule is in `docs/NOT-RUN.md` and the suite manifest carries `not-run-monitor`.
- **When working on DevGate itself:** CI runs your commit's gates in `.github/workflows/ci.yml` (tests, self-gates, spec traceability, image build). Watch it before calling work done — a local green run that CI never saw is not evidence the branch is clean.

## Tests That Prove Something

run-tests.mjs runs your tests; it cannot judge whether they prove anything. When you write tests:

- Prefer **behavioral** tests that call the real code path and assert on outcomes. Presence/substring checks (`assert "function" in source`) detect deletion, not breakage — a suite made only of them is weak evidence and must be called out as such in handoffs.
- Never round-trip a hand-written literal and claim it validates save/load (or any) code. Build fixtures by CALLING the real function, or delete the test.
- Expose a seam (e.g. `window.__hooks`) so tests can exercise real logic instead of copies of it.

See **[docs/WRITE_AUDIT_REVIEW.md](docs/WRITE_AUDIT_REVIEW.md)** for the full process, the auditor checklist, and the acceptance-report contract. Release-specific gates are in **[docs/RELEASE_GATE.md](docs/RELEASE_GATE.md)**. Wiring DevGate into a new repository — submodule path contract, the `.guardrails/` overlay, OpenSpec package digests, CI ordering, and secrets boundaries — is in **[docs/NEW_REPO_ONBOARDING.md](docs/NEW_REPO_ONBOARDING.md)**.

## When You Fix a Bug

1. **Fix the bug**
2. **Append to the failure registry** — use the helper (it validates the enums and generates the ID):
   ```bash
   python3 .devgate/scripts/log_failure.py \
     --error-message "what broke" --category runtime --severity high \
     --root-cause "why it happened" --affected-files path/to/file \
     --regression-pattern 'the_signature_that_must_not_return' \
     --prevention-rule "what prevents recurrence"
   ```
   The `regression_pattern` is the important field: `regression_check.py` compiles it and fails the build if that pattern reappears in newly **added** code. Scope it with `--file-glob` when the pattern would otherwise match docs or helpers. Or append the JSONL entry by hand:
   ```json
   {"failure_id":"FAIL-YYYYMMDD01","timestamp":"2026-08-08T12:00:00Z","category":"runtime","severity":"high","error_message":"Description","root_cause":"Why it happened","affected_files":["path/to/your/file"],"fix_commit":"abc1234","prevention_rule":"What prevents recurrence","status":"resolved"}
   ```
3. **Never edit existing registry entries** — append only
4. **Consider adding a new prevention rule** to `pattern-rules.json` if the bug pattern is generic

## Inline Rule Suppression

Use `// guardrails-allow RULE-ID: <reason>` to suppress a rule on a specific line:

```python
# guardrails-allow PREVENT-007: This bare except is intentional for the crash handler
except:
    handle_crash()
```

```typescript
// guardrails-allow PREVENT-029: This is the API boundary — network calls are intentional
fetch("https://api.example.com/data");
```

The reason text is required. Audited exceptions should be deliberate.

## Adding Custom Rules

Add rules to YOUR PROJECT's overlay — `<project>/.guardrails/prevention-rules/pattern-rules.json`
— never inside `.devgate/` (the submodule is upstream-owned; the overlay MERGES
with the bundled baseline by rule id, and a same-id overlay entry replaces the
bundled one in place). See the README's overlay contract section:

```json
{
  "rule_id": "PREVENT-CUSTOM-001",
  "name": "No eval() usage",
  "enabled": true,
  "pattern": "eval\\(",
  "forbidden_context": null,
  "message": "Do not use eval()",
  "severity": "error",
  "file_glob": ["*.js", "*.ts"],
  "suggestion": "Use Function() or a proper parser"
}
```

Rule IDs must match `^PREVENT(-[A-Z]+)?-\\d+$`.

## File-Size Limits

Applies to ALL source file types (`.ts`, `.py`, `.rs`, `.go`, `.gd`, `.java`, `.kt`, `.rb`, `.php`, `.js`, `.c`, `.cpp`, `.cs`, `.swift`) in whatever source directories your project uses.

| Category | Soft (warning) | Hard (blocks) |
|----------|:---:|:---:|
| Source files | 300 lines | 500 lines |
| Test files | — | 600 lines |

When a file hits the soft limit, split it. Don't squeeze toward the hard limit.

## Database Configuration (Optional)

If your project uses a database, configure the adapter via the project
config file — `<project>/.guardrails/schema-contract.json` (the spec-named
spelling) or its documented alias `<project>/.guardrails/schema-health.json`
(create either; never edit files inside `.devgate/` — identical declarations
in both files are one contract stated twice, disagreeing ones fail closed):

```json
{
  "adapter": "postgres",
  "expected_columns": [
    ["your_table", "your_column", "expected_type"]
  ]
}
```

If no config file exists the gate skips gracefully (`DB_ADAPTER = "none"`).
Adapter implementations are selected by the config `adapter` name at runtime
(sqlite / postgres / mysql / none) — a half-configured gate (adapter without
columns, columns without adapter, unknown adapter name) FAILS, never skips
green. Do not hand-edit the script; flag the gap instead.

**DevGate will NOT change your database engine or suggest one.** It only validates schema integrity for whatever engine you've chosen.

## Deploy

```bash
bash .devgate/scripts/deploy.sh 1.0.0
```

The deploy pipeline auto-detects your package manager and runs the appropriate build/test/publish commands. Nothing publishes if any step fails.

| If your project has | Deploy uses |
|---------------------|-------------|
| `package.json` | `npm publish` |
| `Cargo.toml` | `cargo publish` |
| `pyproject.toml` / `setup.py` | `twine upload` |
| `go.mod` | Tag pushed (Go has no central registry) |
| `project.godot` | Tag pushed (manual export) |
| None of the above | Tag pushed, publish manually |

## The OpenSpec work procedure (read before any spec work)

**[docs/OPEN-SPEC-WORK-PROCEDURE.md](docs/OPEN-SPEC-WORK-PROCEDURE.md)** is
the agent-facing contract for openspec work. The platform is 100%
AI-agent-run: everything an agent writes into the spec surface is read as
FACT by other agents and by the gates. The ten rules, in short:

1. the green is a BINDING certificate (id -> artifact -> sha256), never a
   completion certificate — never say "proven" where you mean "bound";
2. the closure states are EARNED: EXERCISED only where named tests are
   bound to the scenarios (run green at the recorded base + sealed bundle);
   WIRED where only the implementation exists;
3. a state change and its ledger row are ONE diff (the repair is a
   follow-up pair — never a rewrite of main);
4. classify every non-code implementation: DOC-DELIVERABLE /
   RECORD-DELIVERABLE / BEHAVIOR-PENDING (the last is the red — write the
   code or demote; never leave it EXERCISED);
5. the acceptance claim is the AUDIT role's (`seal-gap-acceptance.py`) —
   the writer cannot self-certify; any manifest change voids it (the
   staleness anchor) and it must say what it verified (the bindings), not
   what it did not (the behavior);
6. an archive move re-bases EVERY path-pinned record in the same push;
7. every gate reports through `gate_report.py` — zero evaluated inputs is
   NEVER green, and the enforcement never depends on the reporter;
8. a bug fix includes its registry record (the true fix SHA, THIS repo's
   files, the regression pattern, the prevention rule);
9. a pin bump carries the proof-ledger rebuild (the pin files carry
   `spec:` markers);
10. the four gates still apply: the writer is never the only validator.

## Key Principles

- **DevGate is a tool, not the project** — your code lives in the parent directory
- **Don't modify DevGate scripts** unless adding rules to `pattern-rules.json`
- **The failure registry is append-only** — never edit or delete entries
- **Rules apply to all matching files** — use inline annotations for deliberate exceptions
- **The pre-commit gate is mandatory** — never use `--no-verify` to skip it
- **DevGate auto-detects your stack** — don't override unless you have a specific need

# DevGate Reusable Templates

This directory contains reusable CI workflow templates and agent-behavior skill templates that project owners can copy into their own repositories. Every project that pulls DevGate gets the complete set.

## Directory Structure

```
templates/
├── README.md                        # This file
├── github-workflows/                # Copy-into-.github/workflows templates
│   ├── guardrails-compliance.yml    # Process gates (scope, forbidden files, commits, AI attribution)
│   ├── secret-validation.yml        # Pinned gitleaks via scripts/secret-scan.sh + .env check
│   ├── file-size-check.yml          # CI-enforced source-file line-count limit
│   ├── smoke-gate.yml               # Headless run + completion-sentinel validation
│   ├── spec-coherence.yml           # Spec coherence-service gate (pinned image, digest-checked)
│   ├── drift-scan.yml               # Scheduled full-tree sweep, host-aware runner targeting
│   ├── storage-hygiene.yml          # Artifact retention audit + scheduled artifact/cache trim
│   └── specs.yml                    # OpenSpec strict validation + negative control + traceability
├── runner/                          # Self-hosted runner standard (ghcr.io + Podman/Docker)
│   ├── README.md                    # The standard: official image, quadlet, secrets hygiene
│   ├── add-a-runner.md              # Adding the N+1th runner to an existing fleet
│   └── self-hosted-runner.container # Podman quadlet template (ghcr.io/actions/actions-runner)
├── runner-monitor/                  # Monitor-hub deployment (see docs/runner-monitor-monitor-hub.md)
│   ├── Containerfile                # Hub service image (digest-pinned, non-root, HEALTHCHECK)
│   └── devgate-hub.container        # Podman quadlet for the hub
└── skills/                          # Agent-behavior skill templates
    ├── four-laws/                   # The Four Laws of Agent Safety (mandatory)
    ├── scope-validator/             # Stay-in-scope enforcement
    ├── halt-conditions/             # When to stop and ask the user
    ├── three-strikes/               # Halt after 3 failed attempts
    ├── commit-validator/            # Conventional commit + AI-attribution rules
    └── production-first/            # Production code before tests/infrastructure
```

## How to Use

### GitHub Workflow Templates

Each file in `github-workflows/` is a drop-in workflow. To use one:

1. Copy the file to your repo at `.github/workflows/<filename>.yml`
2. Open the file and read the `SETUP` header comments
3. Replace any `CUSTOMIZE` placeholders with values for your project
4. Commit and push — the workflow runs on your next PR

The templates are deliberately generic: no game-specific paths, no hard-coded binary names. They work for any project — game engine, web app, CLI tool, data pipeline.

One template ships with a companion script rather than standing alone:
`secret-validation.yml` is a thin caller for `scripts/secret-scan.sh`, which is
copied in beside it and kept executable. That is on purpose — the scanning
behaviour is then the behaviour this repository tests, instead of a second
implementation that drifts. Details are in the template's `SETUP` header.

`storage-hygiene.yml` follows the same pattern with
`scripts/artifact_hygiene.py`: the workflow audits every upload step's
retention bound on each push, and trims artifacts and caches past policy on a
schedule. The trim is a dry run unless the scheduled job (or an explicit
`apply` input) runs it, so the first thing anyone does with it is read what it
would delete.

`not-run-monitor.yml` is the honesty gate for skips. It consumes the fleet's
report artifact and fails any `NOT_RUN`/`SKIP` row that does not name its
blocker. Enable `require_owner`/`require_expiry` where a skip is an owner
decision rather than an environment fact.

### Self-Hosted Runner Standard

`runner/` defines how DevGate projects produce CI evidence on their own
hardware: the **official `ghcr.io/actions/actions-runner` image** deployed as a
Podman quadlet (or Docker equivalent). See [`runner/README.md`](runner/README.md)
for the standard and [`runner/self-hosted-runner.container`](runner/self-hosted-runner.container)
for the copy-in quadlet. Registration tokens go in a drop-in `.env`, never in a
committed file.

Workflows that target your own runner should not hardcode `ubuntu-latest`.
When DevGate is embedded as `.devgate/`, `scripts/detect-host-ci.py` reads the
host repo's own `runs-on:` labels and `schedule:` crons from
`.github/workflows/*.yml` (secrets-redacted) — `drift-scan.yml` shows the
two-job pattern that resolves the target runner at runtime.

### Skill Templates

Each directory in `skills/` contains a `SKILL.md` following the [agent skill convention](https://github.com/anthropics/knowledge-work-plugins). To use one:

1. Copy the entire skill directory to your project's skills location
2. Place it where your agent runtime discovers skills (e.g. `~/.claude/skills/`, `.claude/skills/`, or your platform's equivalent)
3. The skill's frontmatter (`applies_to`, `tools`, `globs`) is already generic — no edits required for basic use

All six skills are **language-agnostic and project-agnostic**. They contain no references to specific file paths, engines, or frameworks. If you need a project-specific variant, copy the file and adapt — but the base versions are the canonical starting point.

## Customization Notes

Every workflow template has `CUSTOMIZE` markers in header comments showing what to change. The most common edits are:
- **Branch names** in `on:` blocks (default: `main, develop`)
- **Forbidden file patterns** in guardrails-compliance.yml
- **Source directories and file patterns** in file-size-check.yml
- **Launch command and sentinel strings** in smoke-gate.yml

If a customization is project-specific and would be useful to other projects, consider upstreaming it back to this directory.

## Versioning

These templates are versioned alongside DevGate. Breaking changes are documented in the project changelog. The `version` field in each SKILL.md follows semver.

<p align="center">
  <img src="docs/assets/banner.svg" alt="DevGate: quality gates for AI-assisted development. A gate that checked nothing has not passed." width="100%">
</p>

<p align="center">
  <a href="https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/workflows/ci.yml"><img src="https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status on main"></a>
  <a href="https://github.com/TheArchitectit/AIGGP-Agentic-Framework/releases"><img src="https://img.shields.io/github/v/release/TheArchitectit/AIGGP-Agentic-Framework?color=2b2d30" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-BSD--3--Clause-2b2d30" alt="License: BSD-3-Clause"></a>
  <a href="https://github.com/sponsors/TheArchitectit"><img src="https://img.shields.io/badge/sponsor-GitHub%20Sponsors-b4531f" alt="Sponsor on GitHub"></a>
</p>

<p align="center">
  <a href="#why-devgate">Why</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#what-you-get">What you get</a> ·
  <a href="#where-it-is-today">Status</a> ·
  <a href="#build-with-us-humans-and-agents">Build with us</a> ·
  <a href="#sponsor">Sponsor</a> ·
  <a href="docs/REFERENCE.md">Reference</a>
</p>

# DevGate: AI-assisted development quality gates

**Coding agents are fast, and they will tell you the work passed. DevGate checks what was actually looked at.**

DevGate is a language-agnostic quality gate that sits beside your project in `.devgate/`. It does not rearrange your code or pick your language, package manager or test framework. It looks at what you have and gates it.

**AIGGP** (Agent Intelligence Gate Loop Guardrails Platform), the name of this repository, is where DevGate is heading: one platform for repository gates and agent guardrails. That unification is a proposal. Everything under [What you get](#what-you-get) is DevGate today.

## Why DevGate

A green check can mean the code is fine. It can also mean the scanner found no files, the test runner discovered no tests, or a step was skipped after an earlier failure. The second kind is worse than a red one, because nobody looks.

- A scan with nothing to evaluate prints `NOTHING SCANNED`, not `clean`.
- A test run that discovers zero files does not exit 0.
- A gate that cannot run is meant to say `NOT_RUN` and why.
- A passing test command is not treated as proof that the tests mean anything.

<p align="center">
  <img src="docs/assets/gate-flow.svg" alt="A change passes local git hooks, which block but can be bypassed, then push-time CI, which detects after the push, then release preflight, which can refuse a release. Gates report OK, FAIL or NOT_RUN." width="100%">
</p>

The enforcement points are not equal, and DevGate says so. On a repository that takes direct pushes to `main`, CI reports a problem after it has landed.

## Quick start

You need Git, Python 3, and Node. TypeScript and JavaScript projects also need `typescript@5`; secret scanning needs a pinned `gitleaks`; the test runner needs `pytest` for Python tests. Details and version pins are in [onboarding](docs/NEW_REPO_ONBOARDING.md).

```bash
# From your project root. The folder name is part of the contract.
git clone https://github.com/TheArchitectit/AIGGP-Agentic-Framework.git .devgate
echo ".devgate/" >> .gitignore

node .devgate/scripts/guardrails-scan.mjs     # pattern scan
node .devgate/scripts/semantic-scan.mjs       # AST scan for TS/JS
node .devgate/scripts/run-tests.mjs           # each test file in its own process
python3 .devgate/scripts/regression_check.py --staged --pre-commit   # after you git add
```

The last line checks what you have staged. With nothing staged it exits 2 with a notice instead of passing. Use `--base origin/main` for a branch range or `--all` for a full sweep.

Keep `.devgate/` as a local checkout. `PREVENT-SUB-001` flags committing it as a submodule. Project-specific rules go in your own `.guardrails/` overlay, never inside `.devgate/`. See [submodule wiring](docs/SUBMODULE_WIRING.md).

## What you get

| Area | What ships | Detail |
| --- | --- | --- |
| **Pattern and AST scans** | Regex rules across ten-plus languages, plus two TypeScript AST checks. Exceptions need a written reason. | [Scanners](docs/REFERENCE.md#pattern-and-semantic-scanners) |
| **Regression and size checks** | An append-only failure registry, file-size limits and a package audit on changed files. | [Regression scanner](docs/REFERENCE.md#regression-scanner) |
| **Test runner** | Per-file process isolation, parallel pool, flake adjudication, hang detection. | [Components](docs/REFERENCE.md#components) |
| **Gated deploy** | Build, test, lint and publish for npm, cargo, pip or Go. | [Deploy pipeline](docs/REFERENCE.md#deploy-pipeline) |
| **Secrets and topology** | Pinned secret scan that reports locations, never values; a deny-list gate for your infrastructure names. | [Topology hygiene](docs/TOPOLOGY-HYGIENE.md) |
| **Silent-success scan** | Finds simulated success. Every detector family ships **off** until you enable it. | [Components](docs/REFERENCE.md#components) |
| **CI and runners** | Workflow templates for GitHub and GitLab, a self-hosted runner standard and fleet monitoring. | [Runner fleet](docs/REFERENCE.md#runner-fleet-monitoring-hub) |
| **Spec coherence** | Evaluates a repository against its OpenSpec requirements, optionally in a locked-down container. | [Coherence service](docs/REFERENCE.md#spec-coherence-service-hubcoherence--container) |
| **Multi-writer coordination** | Claim, check in and independently review parts of a spec without sharing a checkout. | [Collaborative slices](docs/COLLABORATIVE_SLICES.md) |
| **Agent skills** | Six skills for behavior a file scanner cannot enforce. Agent-behavior rules live in skills. | [templates/skills/](templates/skills/) |
| **OAP evidence v2** | Signed evidence envelopes, **observe-only**. It authorizes nothing. | [OAP pipeline](docs/REFERENCE.md#oap-evidence-v2-pipeline-observe-only) |

### Uniform gate suite

Every fleet repository runs the same 31 gates, defined in
[`.guardrails/openspec-gate-suite.json`](.guardrails/openspec-gate-suite.json).
A gate that cannot run reports `NOT_RUN` with a reason. In manifest order:

`pattern-scan`, `semantic-scan`, `secret-scan`, `topology-hygiene`,
`silent-success`, `regression`, `artifact-hygiene`, `baseline-ownership`,
`boundary`, `charset`, `corruption`, `encoding`, `exec-bits`, `manifest-join`,
`version-truth`, `failure-registry`, `not-run-monitor`, `negative-controls`,
`rules-check`, `allowlist-health`, `evidence-claim`, `proof-gate`,
`proof-negative-control`, `traceability`, `spec-state`, `spec-index`,
`gap-scan`, `id-inventory`, `checksums`, `completion-audit`,
`openspec-validate`.

The full contracts, open-item gates, release rules and verification records are in the [reference](docs/REFERENCE.md). Requirements live in [openspec/](openspec/INDEX.md).

## Where it is today

DevGate is in active development and runs its own gates on itself. The CI badge above is live. **Read it before relying on any green claim**, including the historical ones in the reference.

Known limits:

- When a project has no TypeScript or JavaScript, the semantic scan prints that it skipped, but its `gate-report` line still reads `OK`.
- `fleet-manager/` is a tested library. There is no shipped fleet manager service.
- The OAP pipeline is not an OAP integration. Its Go receiver lives elsewhere and has not had independent acceptance review.
- Guardrails unification (AIGGP) is a plan, not shipped code. See the [retirement](openspec/changes/AIGGP-RETIREMENT-2026-10-02.md) and [disposition](openspec/changes/AIGGP-DISPOSITION-2026-10-03.md) records and the [readiness audit](docs/AIGGP-FUTURE-READINESS.md).

## Build with us: humans and agents

Much of this repository was written by coding agents, under one rule: **whoever writes it is not the only one who checks it.** The same rules apply to people.

<p align="center">
  <img src="docs/assets/work-loop.svg" alt="Write, audit by a different agent, review, then commit and push, with findings returning to the writer. An optional claim ledger adds next, checkout, check-in and accept or reject." width="100%">
</p>

**If you are a person:** pick up an [open issue](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/issues) or browse the [OpenSpec index](openspec/INDEX.md). Behavior changes start as a change package under `openspec/changes/`. Bring a test that fails before your fix, and a negative control for a new gate. See [CONTRIBUTING](CONTRIBUTING.md) and the [audit process](docs/WRITE_AUDIT_REVIEW.md).

**If you are handing this to an agent**, paste this:

```text
Read AGENTS.md, docs/OPEN-SPEC-WORK-PROCEDURE.md and openspec/SPRINTS.md.
Take one scoped item. Change only files in scope. Run the gates at the exact
commit you hand back. Report anything skipped or unrun as NOT_RUN with the
reason. Do not accept your own work: a different session audits it.
```

**Running several agents on your own project?** Once you have published a slice manifest and initialized the claim ledger, each writer works like this:

```bash
python3 .devgate/scripts/collaboration.py --human next
python3 .devgate/scripts/collaboration.py checkout PT-0001 --agent writer-one --job example
python3 .devgate/scripts/collaboration.py check-in PT-0001 --agent writer-one --evidence evidence/review.md
```

Check-in does not merge or approve anything. [Set it up](docs/COLLABORATIVE_SLICES.md) from the [example manifest](templates/collaborative-slices/manifest.example.json). This repository has not initialized a claim ledger for itself, so use issues and change packages here.

### Developing DevGate

```bash
python3 -m pip install pytest cryptography==45.0.7
python3 -m pytest tests/
```

CI pins Python 3.12, Node 22 and TypeScript 5. Changes to shipped scripts also need `python3 scripts/gen-checksums.py generate`.

## Sponsor

DevGate is a solo architect's nights-and-weekends project, built with a lot of agent help. It is BSD-3-Clause with no paid tier. If it has ever caught a green check that should have been red, consider [sponsoring on GitHub](https://github.com/sponsors/TheArchitectit). Sponsorship goes back into the work: GPU hardware and cloud compute, API credits for the agents that build and test these projects, and keeping them free and open source.

Help keep this project going — use a referral link below and both of us get credits!

| Service | Your Bonus | Details | Referral Code |
| --------- | ----------- | ----------- | ----------- |
| [**Neuralwatt**](https://portal.neuralwatt.com/auth/register?ref=NW-ROGER-ET3Y) | $5 in credits | Refer a friend — when they use $25 in compute, you both earn $5 in credits | `NW-ROGER-ET3Y` |
| [**Synthetic**](https://synthetic.new/?referral=UAWqkKQQLFkzMkY) | $10 in credits | Subscribe → both get $10 credit | `UAWqkKQQLFkzMkY` |
| [**Ozore**](https://ozore.com/?ref=cwe4kdx0) | 50% off first month | AI-ready cloud — code **lundrog50** | `lundrog50` |

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-TheArchitectit-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/TheArchitectit)

## License

[BSD 3-Clause](LICENSE). Built by [TheArchitectit](https://github.com/TheArchitectit).

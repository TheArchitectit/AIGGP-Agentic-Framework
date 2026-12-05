---
id: commit-validator
name: Commit Validator
description: Validates git commits follow conventional-commit and AI-attribution standards
version: 1.0.0
tags: [safety, workflow]
applies_to: [claude, cursor, opencode, openclaw, windsurf, copilot]
author: TheArchitectit
tools: [Bash, Read, Grep]
globs: "**/*"
alwaysApply: false
---

# Commit Validator

Validate all git commits against conventional-commit and AI-attribution standards.

## Validation Rules

### 1. AI Attribution (REQUIRED)

Every commit message MUST include AI attribution: `Co-Authored-By: <AI Name> <noreply@anthropic.com>`

### 2. Single Focus Rule

- One commit = One logical change
- No unrelated changes in the same commit

### 3. No Secrets in Diff

Scan for API keys, tokens, passwords, private keys, .env contents, DB
connection strings. Block immediately if found (former `PREVENT-SEC-001`,
No Secrets in Code).

### 4. Pre-Commit Requirements

- All relevant tests MUST pass
- No linting or formatting errors
- Code has been self-reviewed

### 5. Git Safety Rules (MUST NOT)

Prohibitions carried from the former `extracted-rules.json` behavior rules —
`PREVENT-GIT-001`, `PREVENT-GIT-002`, `PREVENT-GIT-003`, `PREVENT-GIT-004`,
`PREVENT-GIT-005`, `PREVENT-GIT-006` (named per rule so the mapping from each
former rule to this covering skill template stays verifiable): a file scanner
cannot enforce agent behavior, so they live in this skill instead of dead
JSON:

- **No force push** — `git push --force` (anything short of
  `--force-with-lease` on a branch you own alone) is prohibited; it can cause
  data loss.
- **No hard reset** — `git reset --hard` can destroy uncommitted work and is
  prohibited on shared branches.
- **No git-config changes** — modifying git config (identity, hooks path,
  remotes) without explicit permission; it changes security and identity
  behavior of every later command.
- **No amend without permission** — amending a commit you did not create in
  this session breaks collaborator history.
- **No skipping hooks** — `--no-verify` and equivalent bypasses are
  prohibited; the hooks are the safety checks.
- **No rebase on shared branches** — rebasing a branch others build on
  destroys their work.

## Commit Message Format

```
<type>: <description>

[optional body]

Co-Authored-By: <AI Name> <noreply@anthropic.com>
```

Types: feat, fix, docs, style, refactor, test, chore

## Validation Failure Actions

If validation fails:
1. Block the commit
2. Explain the violation
3. Provide specific fix instructions
4. Require user confirmation before proceeding

## Task

Validate the current git state against the commit standards above. Check staged changes, commit messages, and diffs for violations. If issues are found, explain the violations and provide specific fix instructions. Require user confirmation before allowing the commit to proceed.

## References

- `skills/scope-validator/SKILL.md` — Scope rules for staged changes
- AGENTS.md — Core safety protocols

# Qualify game-session and scene Windows portability

## Why

Native Windows output used host separators in repository-relative reports and the carrier harness selected WSL aliases instead of installed tools.

## What Changes

Normalize report paths, allow an explicit Python executable for carriers, select Git Bash in the harness, and preserve scene-report portability.

## Impact and boundaries

This qualifies existing game-session and scene-inventory portability only. It does not alter policy, exit codes, ledger receipts, deployment, or production behavior.

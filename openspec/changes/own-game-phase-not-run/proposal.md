# Own the game-phase no-manifest report

## Why
The framework self-gate deliberately invokes the phase CLI without a manifest. The CLI explains the skip on stderr, but its run log receives the generic zero-input fallback. The strict owner check correctly rejects that row.

## What Changes
Supply the actual blocker and framework maintainer role to the existing reporter only when the CLI lacks a manifest argument. Preserve exit 3, zero checked inputs, explicit-path failures and all monitor and CI policies.

## Impact
Only `scripts/game_phase_gate.py` and its CLI regression tests change outside this proposal. No consumer game adoption, matrix enforcement or waiver is implied.

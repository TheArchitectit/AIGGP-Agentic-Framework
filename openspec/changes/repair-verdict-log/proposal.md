# Change: Initialize gate reporting at step runtime

## Why
GitHub rejects job-level `env` expressions that refer to the runner context before a runner exists. The identical error in the hub workflow produced a failed run with no jobs (49317898517).

## What Changes
Initialize a private, run-specific log in the first executable setup step. Pass it via GITHUB_ENV and check it after all producers. Never treat an absent log as an empty skip set.

## Impact
Only the existing local CI lane. No extra scheduled runs, permissions, third-party actions or publication steps.

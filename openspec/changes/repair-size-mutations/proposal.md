# Repair size-scope mutations

## Why
S3 and S4 still target `gate_common.py` after its candidate declaration moved to `scripts/lib/scope_walk.py`. Neither mutation applies at `974c191`.

## What Changes
Retarget both edits and test their individual effects on the public candidate list.

## Impact
Only the size-scope battery and its regression coverage change. Production scope, harness verdicts and the negative control stay unchanged.

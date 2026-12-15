# Rehearse controller decisions without issuing authority

## Why
The protected evaluator exists. Its tests handcraft documents without checking how a controller constrains a decision to one observed finding and caps a run lifetime.

## What Changes
Add an offline, in-memory planner and synthetic Git tests. Keep the evaluator, workflow and approval store untouched.

## Impact
No live event intake, installation, operator decision or runner binding. The parent change `provision-exact-corruption-reviews` remains open.

# Restore framework test inputs

## Why
The standalone Pi fixture omitted scanner modules. Server tests used an obsolete private validator name. The monitor script lost its executable mode and the sprint inventory omitted host capacity.

## What Changes
Package the complete reader dependencies, exercise the actual server validator with both accepted and rejected inputs, restore executable mode and add the missing sprint links.

## Impact
Test fixtures and routing only; no schema, release or customer behavior change.

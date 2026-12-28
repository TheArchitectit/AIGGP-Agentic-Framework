# Example specification

## Purpose

Provide two independent slices of one change so two workers can claim one
partition each without touching the other partition's requirements or tasks.

## Requirements

### Requirement: Reader parses a manifest without executing it

#### Scenario: data-only manifest

- WHEN a package manifest is loaded
- THEN it is parsed as JSON data only
- AND no value from it is executed as an instruction

### Requirement: Reader reports generated scope without inventing completion

#### Scenario: deterministic scope report

- WHEN metadata is generated twice from the same manifest
- THEN both runs produce identical bytes
- AND the report records bindings without claiming completion

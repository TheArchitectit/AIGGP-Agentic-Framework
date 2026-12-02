# Qualify bounded sweep hardening

## Purpose

Define the public contract for a resumable fleet sweep that remains wait-only
under GitHub primary and secondary rate limits. The contract keeps transport
classification, durable progress, installation reach, and findings separate
so a partial observation cannot be reported as a clean fleet result.

The implementation owner is adding the real transport and sweep paths; tests
use synthetic responses and clocks. This package does not claim a live fleet
run, a production deployment, or a completed requirement transition.

## What changes

- Name four requirements (`sweep-01` through `sweep-04`) for rate-limit class,
  durable resume, reach accounting, and complete-versus-findings exit status.
- Exercise the real hub paths with synthetic transport responses and clocks;
  keep the existing fleet report stages as downstream consumers.
- Require explicit partial, outside-reach, unfinished, and findings states.
- Candidate CI may be dispatched through the owner’s `ci.yml` with
  `publish=false`; operational fleet workflow dispatches remain out of scope.
- Keep credentials, internal aliases, host details, and private row data out of
  public documentation.

## Non-goals

- No operational fleet dispatch in this qualification lane. Candidate CI is
  separately collected through the owner's LAB-HOST-2 path with `publish=false`.
- No credential enrollment, image publication, release, or consumer pin.
- No claim that the current hub or fleet reports satisfy these requirements.

## Scope distinctions

The enrolled declaration is the sweep's source-of-truth scope; an installation
reach snapshot is separate evidence and is intersected with that declaration,
never used to expand it. Legacy direct mode may scan a supplied declaration
without an installation snapshot, but cannot claim owner-wide reach. An
unusable scanner/reach result is a bounded non-clean failure (exit 2 at the
scanner boundary or exit 4 at the coverage handoff), never a clean scan.

# Publish the uniform gate report (gate-report-01..03)

## Why

The 2026-12-10 full AIGGP gate validation (the census: 24 script gates run
against the real tree AND an empty tree) measured the fleet's gate surface
and found it ununiform: 23 of 24 gates reported without binding any digest
(only the openspec proof gate named what it checked), and the workflows
carry 41 inline steps with no script at all. The user's answer to the
proof-gate review ("this entire platform is 100% ai agent ran and
automated") extends to every gate: a gate's PASS must be a digest-bound
proof — what was checked (the subject), what enforced (the standard) — and
it must report the same way, so a green can be read, compared and trusted
without opening the gate.

## What Changes

- Adds `scripts/gate_report.py` — the uniform gate report: the terminal line
  every gate prints is `gate-report: <name> <result> — <N> checked;
  <surfaces> (subject sha256:…, standard sha256:…)` with the subject (the
  tree commitment or the named artifacts' digests) and the standard (the
  rule/contract files' digests) bound into the line. The result vocabulary
  is OK | FAIL | NOT_RUN, and a zero-input run is NEVER green: the result is
  forced to NOT_RUN and exit 3 (the vacuous-green rule, measured on every
  gate in the census).
- Every census gate adopts the report (`gate_report.finish(...)` at the
  gate's exit — the shell gates wrap their verdict, the JS scanners wrap
  their exit sites): pattern scan, semantic scan, secret scan,
  silent-success, regression, artifact hygiene, baseline ownership,
  boundary, charset, corruption, encoding, exec bits, manifest join,
  version truth, failure registry, negative controls, the proof gate,
  traceability, spec-state, spec index, gap scan, id inventory, rules
  check, checksums.
- `tests/test_gate_report.py` pins the contract: the digest bindings are
  real commitments, the single-artifact subject is the artifact's own
  sha256, zero inputs is never green (the caller's claimed OK is refused),
  the empty subject counts as empty, and the exit vocabulary is frozen
  (0 OK / 1 FAIL / 3 NOT_RUN / 2 usage).

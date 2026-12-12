# Gate honesty and fleet gate-suite coverage (2026-12-12)

## Why

Two streams of the 2026-12-12 overnight queue land here: the gate suite
becomes part of the hub's own CI (Stream A), and five detector defects the
fleet's agents reported are repaired where they live (Stream C, hub items).
They are one change because they answer one question — *can a gate that never
ran be mistaken for a gate that passed?*

The measured defects:

1. **A skipped ratchet was invisible.** GitHub Actions skips every later step
   in a job once one step fails. The hub's `self-gates` job died early and the
   completion audit and its ratchet, the charset, the regeneration check and
   the test floors were all reported `skipped` — on a run that still looked
   like an ordinary failure. The ratchet that says the unbacked claims may
   shrink but never grow was never evaluated. This is how a red fleet read
   green.
2. **The regeneration read NOT_RUN on docs-tree repos.**
   `regenerate_openspec.py` globbed `root/openspec/**/spec.md` only, so a repo
   whose specs live under `docs/openspec/specs/` (radicalopenmcpplatform's
   layout) evaluated nothing — an honest zero-input verdict applied to the
   wrong scan.
3. **The UNCITED message under-reported.** `uncited[:2]` made a cell naming
   four uncited carriers read as two, so the reader could not tell the whole
   binding from the part.
4. **The audit's collection was unbounded.** `tests_in()` spawned
   `pytest --collect-only` once per verification file per requirement, so the
   same carrier named by twenty requirements was collected twenty times; a
   full run took ~20 minutes.
5. **The acceptance claim overstated itself.** `seal-gap-acceptance.py` runs
   inside the regeneration, i.e. in the writer's session, and its claim said
   the manifest's entries "are each realized" — a behavior word for a binding
   check. The role boundary is a process label, not a mechanism, and the
   record did not say so.

Stream A's other half: the suite is defined in
`.guardrails/openspec-gate-suite.json` and enforced by
`scripts/gate_coverage_check.py`, which measured 0 gaps at the hub — but
nothing in the hub's CI ran that check, so a later workflow edit that dropped
a gate would have been discovered by the next census rather than by the push
that dropped it. And the `--fleet` mode's result (5 of 6 sibling repos ran
4-8 of the 29 gates) was not visible anywhere from the hub.

## What Changes

- **`ci.yml` `self-gates`**: every run-bearing step carries `if: always()`
  and an `id`; a closing `self-gate-verdict` step reads their outcomes and
  fails on any that is not `success` (`skipped` included). The completion
  audit also fails, by name, when it produced no report or evaluated zero
  requirements.
- **`ci.yml`**: a new blocking step runs `gate_coverage_check.py --repo .`
  (the hub's own 0-gap claim, checked on every push), and a new advisory job
  runs `--fleet` through `scripts/lane/gate-coverage-fleet.sh`: gaps are
  printed, annotated and written to the job summary, and the hub's push is
  never charged for another repo's debt.
- **`regenerate_openspec.py`**: discovery routes through
  `spec_discovery.find_spec_files` (published specs, active change deltas and
  the docs-tree layout); the tool prints how many spec files it discovered,
  and an empty scan still exits 3.
- **`implementation_audit.py`**: the UNCITED-BINDING and TEST-MISSING
  messages name every offending path; test collection is cached per file.
- **`seal-gap-acceptance.py`** + **`docs/OPEN-SPEC-WORK-PROCEDURE.md`**: the
  claim states the bindings (artifact exists, sha256 matches, the artifact
  names the id, no circular citation), records its invoker (`sealed_by`) and
  independence scope (`process-label`), and the procedure records the residual
  — the independent audit is a separate session's re-run, not the label.
- **`gate_coverage_check.py`**: a listed repo that is absent or whose check
  crashed no longer counts its 29 gates as evaluated inputs (the `--fleet`
  report could claim 203 checked while checking nothing); zero checked now
  reports NOT_RUN.

## The audit's F5-F8 (the independent read of the gate-suite landing)

- **F5 - the boundary was red.** The dg-02 reconciliation controls
  (`tests/test_dg02_recon_proof.py`) import `fleet_manager` internals from the
  open-core `tests/` tree, which the boundary gate correctly refuses. The
  control moves to the boundary's own suite
  (`fleet-manager/tests/test_dg02_recon_proof.py`), where the allowed
  direction (boundary -> core) holds and the fleet-contract-tests lane runs
  it; the active change's cells follow it. `invocation_paths` gains ONLY the
  lane that names the boundary to run its suite - never the test file, whose
  imports are the coupling the gate exists to catch.
- **F6 - two gates had no uniform report.** `allowlist_health.py` and
  `evidence_claim_check.py` now terminate with the digest-bound
  `gate-report:` line on the pass and fail paths (the advisory keeps its
  exit 10; the `--json` document keeps stdout).
- **F7 - the generated runner was broken.** `--write` emitted `break` outside
  any loop and baked `.` into repo-scoped arguments. It now substitutes the
  root argument and continues past a failing gate, and a control runs the
  generated script from another cwd.
- **F8 - the docstring census was stale.** 27 -> 29, the suite's size.

## Not changed

- No gate is weakened and no threshold is moved. `gate_coverage_check.py` is
  stricter (evaluated-input counting), never looser; the completion-audit
  ratchet stays TEST-MISSING + SCENARIO-UNBOUND = 0.
- No fleet repo's code is touched: their gaps are reported, not repaired here.
- No requirement text is rewritten. Seven requirements are ADDED (the ids the
  implementing files already carry, plus the two the new controls need).

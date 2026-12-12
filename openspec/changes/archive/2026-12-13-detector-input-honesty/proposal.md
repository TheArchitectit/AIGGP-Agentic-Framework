# Detector input honesty (2026-12-13)

## Why

The overnight run closed the fleet's gate-suite gap and, in doing so, put every
repo's detectors on trees they had never been pointed at: an 88 GB `target/`, a
missing `pytest`, a deleted manifest entry, a registry row whose commit a rebase
had orphaned. Five defects came back, each reported by a repo that could not fix
it (openmcp, RADCA, mc, AGT). They are one change because they are one question:
**does the detector measure the thing it says it measured?**

The measured defects, with the number each was measured at:

1. **Three gates ignore `.guardrails/scope.json`.** `gate_report.py`'s tree
   subject hashed the whole root including `target/` — 146,786 files / 88 GB on
   a Rust consumer, **2m25s per `--subject-tree` report** against **0.17s**
   scoped; the same query walked 150,582 files for `semantic-scan.mjs
   --list-checkers` (**2m37s**), so `rules_check.py`'s hard-coded 30 s budget
   expired and the gate reported CANNOT VERIFY on a working scanner.
   `evidence_claim_check.py` read build artifacts as source: **71+ unevidenced
   markers inside `target/`**, and its full consumer run did not finish in
   **25 minutes** (timeout 124); scoped it answers in **0.5s** over 1,042 files
   with **0 findings from `target/`**.
2. **`gen-checksums.py` crashed** (`FileNotFoundError` traceback) when a
   manifest-listed file had been deleted (RADCA) instead of naming the file.
3. **Bundled failure-registry rows cite SHAs unreachable from a fresh clone**
   (`FAIL-85c13236`, `FAIL-e2521720`; this tree also carried
   `FAIL-08035fbf` with a SHA absent entirely). The old check tested object
   PRESENCE (`git cat-file -t`), which says "yes" in a developer clone that
   still has the orphaned objects — so the defect was invisible at the owner and
   red at every consumer.
4. **`implementation_audit.py` read "pytest missing" as "collects no tests"**
   (RADCA) — a missing runner became a false TEST-MISSING, charged to the test
   file and to the ratchet.
5. **The acceptance claim's independence is a label** (`independence_scope:
   process-label`). The label stays honest; the claim now records what it bound
   and the commands a later auditor must re-run, and `--check` re-derives it.

## What Changes

- **`scripts/lib/scope_walk.py`** (new, split out of `gate_common.py` at the
  500-line hard limit): the scope contract's operations — the skip list, the
  loader for an EXPLICIT root (`load_skip_dirs_at`), the pruning walk
  (`scoped_files`), the size-gate walk roots and path containment.
  `gate_common` re-exports every name, so no gate's import surface changes.
- **`gate_report.py`**: the tree subject is the SCOPED tree (skip dirs pruned,
  never hashed); a renamed `scoped_tree_commitment` keeps
  `content_commitment`'s canonical shape. A tree with no scope contract at all
  is committed whole and the report says so on stderr; an unparseable contract
  is a configuration error (NOT_RUN), never a silent choice. A FAIL is never
  rewritten as NOT_RUN by the reporter.
- **`evidence_claim_check.py`**: the marker scan walks the scoped tree.
- **`semantic-scan.mjs`**: `--list-checkers` is a QUERY — it binds the checker
  registry (not the tree), prints JSON alone on stdout, and routes its report
  line to stderr. The rule registry moved to `scripts/lib/semantic-checkers.mjs`
  (`CHECKER_IDS` + `makeCheckers(ts)`), which is also what keeps the scanner
  under the hard limit.
- **`rules_check.py`**: the listing budget is 120 s and the failure names its
  real cause (node missing / timeout / broken payload), instead of one message
  for three causes.
- **`gen-checksums.py`**: a tracked-but-absent file is a NAMED failure in both
  `verify` and `generate`; default mode never writes a manifest with a hole.
- **`failure_registry_check.py`**: fix_commit verification tests REACHABILITY,
  not presence (`rev-list <sha> --not --all`), distinguishes shallow/absent/
  no-git, fails in the OWNER's checkout, and reports a bundled row a consumer
  cannot repair as NOT_RUN (exit 3) with the row, sha and owner named.
- **`.guardrails/failure-registry.jsonl`**: three rows re-based to the same
  fixes on main (`eba70e8`, `0ce23d8`, `3bedc45`), with an append-only re-base
  log naming each old/new pointer; the claim, the failure and the fix are
  unchanged.
- **`implementation_audit.py`**: a verification the runner cannot evaluate is
  `TEST-NOT-RUN` with the runner's message; it is never "collects no tests",
  never charged to the ratchet, and a run whose only outcome is "could not
  evaluate" exits 3. CI fails by name when any such claim exists.
- **`seal-gap-acceptance.py`**: the claim records `bindings` (id -> path ->
  sha256) and `audit_commands`; new `--check` re-derives them without writing
  (exit 0 clean / 1 drift / 3 no seal); the regeneration runs it on every push.

## What this changes about what a gate MEASURES

Named, because three of these are not just reporting:

| Gate | Before | After |
| --- | --- | --- |
| uniform subject (every gate) | 13,581 files hashed in this repo, 150,582 on a consumer | 3,354 (this repo), 1,044 (consumer) — the same tree the gate evaluated |
| `evidence_claim_check` | 3,264 files incl. `.pytest_cache` + `actions/*/dist`; 146k on a consumer | 3,154 here; 1,042 on the consumer; the 110 dropped here are provably build/state files |
| `semantic-scan --list-checkers` | 150,582 evaluated inputs, 2m37s | 2 (the checkers), 0.21s |
| `failure_registry_check` | presence test; consumer FAIL | reachability test; owner FAIL / consumer NOT_RUN |
| `implementation_audit` | runner failure => TEST-MISSING | runner failure => TEST-NOT-RUN (exit 3 when it is the only outcome) |
| completion ratchet | TEST-MISSING + SCENARIO-UNBOUND = 0 | unchanged 0; NOT_RUN claims fail the CI step by name |

No threshold moves. No gate is weakened: the subject shrinks to the tree that
was evaluated, the marker scan shrinks to first-party source, and the two
verdict changes are both "cannot verify" classes made explicit.

## Not changed

- `hub/coherence/verification.content_commitment` is untouched: evidence
  bundles bind whole trees on purpose.
- No fleet repo's tree is edited. Their findings stay theirs.
- The dated `Status:` counts (`rule-coverage-truth`, `publish-safety`,
  `openspec-proof-gate`) stay as written: the repo's convention freezes that
  line at closure and calls the Requirement Closure table the current truth.
  Bumping a count without a cell transition would manufacture a row.
- The two `scripts/` files already over the 500-line hard limit
  (`spec_state_gate.py` 513, `spec_gap_scan.py` 501) are not touched here; both
  were already over at the base and the size gate reports them pre-existing.

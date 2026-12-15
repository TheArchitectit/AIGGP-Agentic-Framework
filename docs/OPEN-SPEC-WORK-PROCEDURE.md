# The OpenSpec work procedure — what agents MUST do (and must not)

**Requirement id:** `agent-procedure-01`

> This is the agent-facing contract for openspec work on this platform. The
> platform is 100% AI-agent-run: there is no human reviewer to catch a
> wrong claim. Everything an agent writes into the spec surface is read by
> other agents and by the gates as FACT. This document is what fact means.

## 1. The green is a binding certificate, never a completion certificate

`openspec_proof_gate.py --check` reports OK when every requirement is
BOUND: the requirement id is tied to an artifact that exists, whose sha256
matches, and whose text names the id. That is three mechanical facts. It
does NOT mean the behavior exists. The completion check is
`implementation_audit.py`; the honest state is the closure cell.

**An agent NEVER writes "proven" where it means "bound", and never reports
a green it did not measure.**

## 2. The closure states are earned, not typed

| State | What it means | What an agent must have done |
|---|---|---|
| **EXERCISED** | named tests are bound to the requirement's scenarios — the behavior is demonstrated | run the tests green at the recorded base; name them in the Verification cell; seal the evidence bundle — and the bundle cites the run (`run.json`: the command + the base, G7; a sealed manifest object for new seals, the recorded sidecar for the pre-citation bundles) |
| **WIRED** | the implementation exists, no test is bound — asserted, not demonstrated | nothing more; do NOT claim EXERCISED |
| **NOT_RUN** | nothing backs it | leave the claim out entirely |
| **EVIDENCE-ONLY / DOC / RECORD** | the artifact is a document or record | classify per Sec. 4 before labeling |

A cell says EXERCISED only when a named test references the requirement id
OR its implementation module (the test-of-module binding) OR its scenario
words. `bind_verifications.py` resolves this; if it cannot, the state is
WIRED.

## 3. A state change and its ledger row are ONE diff

The spec-state gate (`spec_state_gate.py`) rejects a row whose transition
did not happen in the same diff, and a cell that changed without a row.
There is no repair that rewrites history — the repair is a follow-up pair
(demote with rows, re-promote with rows), and the lesson is: **write the
row in the same commit as the cell**. The row cites the window in which the
work landed: the marker-carrying source (`spec: <id>`) or, for a
gap-proven requirement, the implementation artifact (the document-side
marker — the artifact names the id).

## 4. Classify every implementation claim

When the "implementation" is not code, name its class:

- **DOC-DELIVERABLE** — the requirement demands documentation; the doc IS
  the product (the TLS guidance, the adoption reviews). Bind it (the doc
  names the id) and label it.
- **RECORD-DELIVERABLE** — the requirement demands a record with fields
  (the qualification record family); the record IS the product. The record
  must carry the id and its honest labels (planned / exercised / accepted /
  rejected / unavailable / not applicable).
- **BEHAVIOR-PENDING** — the requirement demands behavior; a record stands
  in for it. This is the red. Either write the code + its test, or demote
  the cell to NOT_RUN/ABSENT with the reason. NEVER leave it EXERCISED.

## 5. The acceptance claim is the audit role's, and it binds the entries

Every gap manifest carries an acceptance claim (`.guardrails/
gap-acceptance.claim.json`): a `hub.coherence.verification` claim at state
VERIFIED with an independent verification record, bound to a digest of the
entries. The WRITER cannot seal it — `seal-gap-acceptance.py` is run by the
audit role, and the claim ladder rejects self-certification. Any change to
the manifest's entries voids the claim (the staleness anchor): re-seal it
after reviewing the change. The claim verifies the BINDINGS (the artifact
exists, the digest matches, the artifact names the id) — its observation
must say exactly that, never "the behavior is verified", and never a gate
run the seal did not perform (the seal's old default asserted "the proof
gate ran green" without running it — true only via the regeneration's
ordering).

The anchor keys on the ENTRIES digest: a manifest change voids the claim;
an artifact edited without an entry change does NOT void it — the gate's
re-resolution (`--gaps`) is what catches artifact drift between seals. And
the role boundary itself is a LABEL: `--verifier` is process-enforced (the
writer is never the only validator), not mechanic-enforced — the seal
refuses a verifier equal to the actor, but a writer running
`--verifier audit-agent` satisfies it mechanically. On a 100%-agent-run
platform that is the truth check: the audit re-runs the gates independently
and reads the artifacts, not the writer's reasoning.

**The residual, recorded (rule-proof-07).** `regenerate_openspec.py` runs
the seal automatically, so in the common case the claim is sealed inside the
WRITER's session under the audit label. The claim therefore records its
proximate invoker (`sealed_by`) and its scope (`independence_scope:
process-label`), and its observation says what the seal really did — it
re-resolved the entries' bindings (artifact exists, sha256 matches, the
artifact names the id, no circular citation). It never says "the proof gate
ran green" and never says the behavior is verified. The residual is exactly
this: a green acceptance claim is a verified BINDING, and the INDEPENDENT
audit role — a different session that re-runs `--check`/`--gaps` and reads
the artifacts — is what makes it an acceptance rather than a signature.
Treating a writer-sealed claim as the audit is the failure this paragraph
exists to prevent.

## 6. An archive move re-bases every path-pinned record

Archiving a change package moves its files under
`openspec/changes/archive/<date>-<name>/`. Every record that pinned the
pre-archive path must be re-based in the SAME push:

- the gap manifest's `implementation.path` entries (the history-scoped
  rows keep their bound commit's path — they describe the old tree),
- `.gitattributes` byte-identity rules,
- the test path constants and the tree-scan exclusions,
- the working-tree secret dispositions (history-only records must retain
  their original commit, path and line numbers; verify old and archived
  paths independently, never broaden the match to both trees),
- the sprint-plan links and the archive routing record,
- the closure-table path cells.

This lesson was learned four times (the manifest, the evidence paths, the
secret allowlist, the gitattributes). Do not learn it a fifth.

## 7. The gate reports the same way, and the enforcement never depends on the reporter

Every gate terminates with `gate-report.py`'s line: the result
(OK|FAIL|NOT_RUN), the evaluated-input count, the SUBJECT and STANDARD
sha256 commitments. Zero evaluated inputs is NEVER green. If the reporter
is unavailable, the verdict stands and the missing report is a note — the
reporter's exit code must never replace the gate's.

The spec-state gate reconciles **the push** — its default range is
`HEAD^..HEAD`, and the statement is "reconciled per push", never
"reconciled" in perpetuity: a full-range re-audit re-checks every ledger
row against the range's NET state, and a demote/re-promote pair inside one
range can never cancel against a net. The full-range classes (prior-state
artifacts, pair-cancellation, marker-window rows, stale digests under
re-seals) are triaged in `docs/qa/UNIT3-HUB-RECONCILIATION.md` (G1); a
full-range green is not the contract, the per-push reconciliation is.

## 8. When you fix a bug, the record is part of the fix

`log_failure.py` with the true fix SHA (the registry validates it against
THIS repo's history — a cross-repo record belongs in the other repo's
registry), the affected files in THIS tree, the regression pattern that
catches the recurrence, and the prevention rule. The append-only rule: a
correction is a new row; a malformed row is completed, never silently
rewritten.

## 9. The pin bump carries the ledger rebuild

The pin files (the workflow DEVGATE_SHA, the submodule, the action ref,
the upstream-devgate pin) carry `spec:` markers — editing them IS a source
edit. A pin bump requires the proof-ledger rebuild in the same push. This
pattern cost three follow-up commits; do it right the first time.

## 9b. The regeneration is ONE command

After any spec work, run `python3 scripts/regenerate_openspec.py --root .`.
It runs the regenerable ceremony (the gap-manifest re-pin, the acceptance
re-seal, the proof-ledger rebuild, the spec index, the checksums) and names
the manual judgments (the closure cells + rows + bundles in ONE diff; the
CHANGELOG/VERSION + the tag). The gates (the index check, the catalog
control, the spec-state, the proof, the checksums) then see a tree
regenerated on purpose. Never hand-regenerate the pieces — the surface is
either regenerated as one or left honest about what was not.

## 10. The four gates still apply

Write (the agent) → AUDIT (an independent session) → Review (the lead) →
Commit. The audit re-runs the gates independently and reads the artifacts,
not the writer's reasoning. The acceptance report is the audit's artifact;
the writer's report is a claim.

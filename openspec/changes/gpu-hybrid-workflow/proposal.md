# Propose a hybrid GPU development workflow

## Purpose

Define a repeatable GPU-project loop that allows live device iteration while
keeping code, runs and gate verdicts reviewable, then confirms the final
accepted code on a second GPU host at the exact landed revision.

## Scope

This change proposes a framework-level procedure and its contract tests. It
does not run a GPU, qualify a model, or claim that any consumer adopted the
workflow. It does not prescribe host identities, artifacts, GPU vendor,
project-specific gates or qualification classes. Consumers bind those through
their own policy-labelled host pair, tracked run record, gate invocation and
structural rules.

The test suite checks the procedure contract and the manifest carries a test
floor. It does not stand in for an end-to-end run. The second-host scenario
remains NOT_RUN until a consumer records a gates-clean final SHA and independent
runs from both host labels at that exact SHA.

## Current closure assessment (pre-archive)

| Requirement | Current state | Basis |
| --- | --- | --- |
| `gpu-hybrid-loop-01` | WIRED | Procedure is the DOC-DELIVERABLE; focused test checks contract structure only. |
| `gpu-hybrid-record-02` | WIRED | Procedure is the DOC-DELIVERABLE; no workflow execution is claimed. |
| `gpu-hybrid-gates-03` | WIRED | Procedure is the DOC-DELIVERABLE; gate concurrency is not exercised by this test. |
| `gpu-hybrid-structure-04` | WIRED | Procedure is the DOC-DELIVERABLE; consumer structure conformance is not exercised. |
| `gpu-hybrid-second-host-05` | NOT_RUN | No consumer two-host exact-SHA run; owner `@solo-author`, review by 2027-01-08. |

The closure assessment is provisional and is not a published requirement
closure table. The archived capability's binder output and evidence bundle
must preserve these distinctions; no end-to-end GPU workflow claim is made.

## Acceptance

- The spec uses honest lifecycle states; no document verifies itself as an
  exercised behavior.
- Procedure-contract tests assert requirement/spec consistency, section order,
  closure states and required fields, without being treated as proof of an
  end-to-end two-host run.
- The active change has a plan, tasks and an evidence record; the independent
  audit records its exact candidate SHA.
- OpenSpec index, spec-state ledger, proof ledger and checksums are regenerated
  through the prescribed ceremony after the closure cells and ledger rows are
  settled.
- The second-host end-to-end scenario remains NOT_RUN until a consumer supplies
  evidence satisfying that scenario.

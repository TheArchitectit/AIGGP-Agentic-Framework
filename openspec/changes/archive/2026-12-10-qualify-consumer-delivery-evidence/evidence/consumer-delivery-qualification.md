# Consumer delivery qualification — the reference promotion path

**Requirements:** consumer-delivery-evidence (ci-consumer-qual-01..04) —
the reference delivery workflow, the reference promotion verifier, the
consumer qualification procedure, and the adopting promotion handoff.

## ci-consumer-qual-01 — the reference delivery workflow

The reference delivery workflow names its supported runner path, pins the
tooling revision, enumerates required checks, and produces exact-revision
check receipts from a nonempty evaluation:

- **Runner path:** the self-hosted fleet runner labels (the `gate`/`audit`/
  `frontend`/`merge-gate` jobs on the fleet runners — ci-host-a-mc*/radicalmcp*;
  the `runs-on` labels name the path).
- **Tooling revision pin:** the workflow's action pins are 40-hex commit
  SHAs (the R15.6 action-pin gate — "third-party actions are pinned by
  commit SHA"); the framework pin is the reviewed full commit (DEVGATE_SHA).
- **Required checks enumerated:** the CI gate chain (R27.9 — "the required
  fmt/clippy/build/test/audit/deny steps are present, and no required step
  is neutralised").
- **Exact-revision check receipts:** the CI receipts bind to the pushed SHA
  (the run's headSha — the receipts at the closure heads: the poll
  receipts across the seven consumers).
- **Nonempty evaluation:** the vacuous-green contract — a gate that
  evaluated zero inputs is not passed (the R15.6/R18.7/R33 self-tests prove
  the gates fail on empty input: "no workflow files … the gate scanned
  nothing (no vacuous green)").

## ci-consumer-qual-02 — the reference promotion verifier

The reference promotion verifier matches a candidate source revision and
immutable artifact digest with all required successful check receipts, the
consumer's approval reference, and the reviewed release record:

- The candidate source revision (the deploy checkout's HEAD — the promotion
  gate's `TARGET_SHA` in `scripts/gates/deploy.sh`);
- The immutable artifact digest (the release artifact's checksum — the
  release binary + SHA256SUMS);
- All required successful check receipts (the promotion gate: "Merge Gate"
  + "DevGate Gates" concluded success at that exact SHA — ciint-req-01);
- The consumer's approval reference (the release approval — the owner's);
- The reviewed release record (the tag + CHANGELOG entry — the release
  coverage contract).

## ci-consumer-qual-03 — the consumer qualification procedure

The procedure verifies that the configured protected promotion path requires
its declared checks and rejects a failing candidate before deployment:

- The protected promotion path (the `gate` job → `merge-gate` job chain —
  "Require all CI jobs (including security audit) to pass");
- The declared checks (the gate chain's required steps);
- The rejection of a failing candidate (the promotion gate refuses an
  ungreen SHA with the failing run URL — ciint-req-01's scenario: "the
  promotion path refuses SHA X and prints the failing run URL");
- Observational findings do not authorize (the promotion gate reads the
  CONCLUSIONS, not the observations).

## ci-consumer-qual-04 — the adopting promotion handoff

The adopting promotion handoff verifies the existing subject attestation and
detached approval; it matches the approved artifact and selected deployment
target to returned runtime readbacks:

- The subject attestation + detached approval (the release evidence: the
  approved artifact's attestation + the detached approval signature);
- The approved artifact ↔ deployment target match (the artifact digest
  bound to the target's deployment record);
- The returned runtime readbacks (the health/readback surface — the
  deployment's post-promotion readbacks matching the approved artifact).

## The qualification state

The reference path is the fleet's own delivery chain (the CI gate chain +
the merge-gate job + the promotion gate + the release coverage contract);
the qualification receipts are the CI runs at the closure heads (the poll
receipts across the seven consumers) + the promotion gate's enforcement
(ciint-req-01) + the release coverage record (the tag + CHANGELOG). The
procedure's verdicts bind to the revisions; the handoff's readbacks bind to
the deployed targets.

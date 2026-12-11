# // spec: coh-int-03, coh-int-04, coh-consumer-evidence-01, coh-consumer-evidence-03
"""hub.coherence.consumer_policy — the consumer decision-level gate.

Every pipeline consumer applies this before advancing a candidate. It
implements the two integration rules verbatim:

  * coh-int-03: "A pipeline consumer MUST promote only PASS results unless its
    centrally approved policy explicitly accepts ADVISORY for the current
    stage." Promotion therefore requires a PASS decision on a
    promotion-authorizing (fresh-promotion) run; an ADVISORY decision advances
    ONLY under an explicit, central, stage-scoped acceptance.
  * coh-int-04: "An upstream build success, test pass, or signed artifact MUST
    NOT substitute for spec-coherence evaluation." A record that is not a
    canonical coherence decision is rejected BY NAME at the decision level,
    however valid its signature — it may only ever be an input to an explicit
    assertion (e.g. a captured fact).

FAIL-CLOSED, central-only: acceptance is read only from the centrally approved
policy document the consumer is provisioned with — never from the repository,
the candidate, the result itself or the consumer's own configuration. The
frozen v1 policy-bundle contract (policy-bundle.schema.json) carries no
advisory-promotion acceptance field, so NO valid v1 bundle accepts ADVISORY
promotion: under the shipped central policy, only PASS promotes.
"""
from __future__ import annotations

# Named rejection for a record presented as a decision that is not one.
UPSTREAM_NOT_A_DECISION = "upstream-record-is-not-a-coherence-decision"
NOT_PROMOTION_PASS = "sealed-decision-not-promotion-pass"
NOT_ACCEPTED = "advisory-not-accepted-by-central-policy"
NOT_FRESH = "replay-is-not-promotion-authorizing"


def central_advisory_acceptance(bundle: dict | None,
                                stage: int | None) -> tuple:
    """(accepted, reason): does the CENTRALLY approved policy explicitly
    accept an ADVISORY decision at this stage?

    The acceptance, if any, lives in the central policy document as
    `advisory_promotion.accepted_stages` (a list of stage ordinals). A v1
    bundle cannot carry one (the frozen schema forbids it), so every valid
    shipped bundle answers False — the requirement's "unless" branch is
    fail-closed under the current contract, by design, not by accident.
    """
    if not isinstance(bundle, dict):
        return False, NOT_ACCEPTED + ": no central policy supplied"
    acceptance = bundle.get("advisory_promotion")
    if not isinstance(acceptance, dict):
        return False, NOT_ACCEPTED + ": policy carries no advisory acceptance"
    stages = acceptance.get("accepted_stages")
    if isinstance(stages, list) and isinstance(stage, int) and stage in stages:
        return True, f"central policy accepts ADVISORY at stage {stage}"
    return False, (NOT_ACCEPTED
                   + f": policy does not accept ADVISORY at stage {stage!r}")


def promotion_verdict(decision, semantics, stage=None,
                      policy_bundle=None) -> tuple:
    """(may_promote, reason) for a canonical coherence decision.

    PASS promotes only as a fresh-promotion run (a replay never authorizes
    promotion, coh-ctx-03). ADVISORY needs the central, stage-scoped
    acceptance above. Everything else (FAIL, ERROR, UNKNOWN) halts.
    """
    if semantics != "fresh-promotion":
        return False, NOT_FRESH
    if decision == "PASS":
        return True, "ok"
    if decision == "ADVISORY":
        return central_advisory_acceptance(policy_bundle, stage)
    return False, f"{NOT_PROMOTION_PASS}: decision={decision!r}"


def admit_decision_record(record) -> tuple:
    """(admitted, reason, kind) for a record a consumer was handed as its
    decision basis (coh-int-04).

    A canonical coherence result is admitted to verification. An upstream
    record — a signed OAP evidence envelope, a build success, a test pass — is
    rejected BY NAME at the decision level: its signature proves who said it,
    not that any spec-coherence evaluation happened. Such records are inputs
    to explicit assertions (captured facts), never decisions.
    """
    if not isinstance(record, dict):
        return False, f"{UPSTREAM_NOT_A_DECISION}: not a record", "not-a-record"
    api_version = str(record.get("api_version") or "")
    if api_version.startswith("devgate.spec-coherence.result") \
            and "decision" in record:
        return True, "ok", "canonical-result"
    if str(record.get("contract_version") or "").startswith("devgate.oap-evidence"):
        return False, (UPSTREAM_NOT_A_DECISION
                       + ": a signed upstream evidence envelope is not a "
                         "coherence decision"), "oap-evidence-envelope"
    return False, (UPSTREAM_NOT_A_DECISION
                   + ": a build/test/artifact record is not a coherence "
                     "decision"), "upstream-record"

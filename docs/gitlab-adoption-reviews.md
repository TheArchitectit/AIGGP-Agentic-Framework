# GitLab adoption and deferral reviews — OI-001/002/003

**Requirements:** gitlab-instance-adoption-review (glf-oi-001),
gitlab-parity-deferral-review (glf-oi-002), gitlab-restore-deferral-review
(glf-oi-003) — the owner decision records for the GitLab instance deferrals.
**Decision owner:** Roger (the fleet owner of record).
**Date:** 2026-12-10.

## OI-001 — the instance adoption review (glf-oi-001)

An overdue GitLab instance deferral SHALL have an owner decision record
stating whether the instance work remains dormant or is explicitly activated.

**Decision: DORMANT (explicitly, not by drift).** The GitLab instance work
(adoption of a GitLab forge instance alongside the GitHub fleet) remains
**dormant**: the forge support ships as capability (add-gitlab-forge-support
— the forge adapter, instance registration, the review surfaces) but no
GitLab instance is activated in the fleet map. The fleet's forge of record
remains GitHub (the GitHub App identity, the Actions runners, the fleet
enrollment). The deferral is explicit: the instance work activates only on a
recorded owner decision naming the instance, the adoption target, and the
activation receipt — not by the capability's presence.

The readiness state (what exists should activation be decided): the forge
adapter (`hub/forge/`), the instance contract (`hub/forge/instance.py`),
the review surfaces (reviewer-surfaces — SARIF, parity, evidence-linked
comments), and the runner image provenance verification (dg10) all ship;
what does not exist is the live instance itself (no operator-supplied
GitLab endpoint).

## OI-002 — the live parity deferral review (glf-oi-002)

A review of the OI-002 live parity deferral SHALL state its readiness in
relation to the latest OI-001 owner decision, distinguishing the
capabilities that ship from the live parity that does not.

**Readiness: capability-ready, live parity DEFERRED with OI-001.** The
parity capability ships (the forge parity drill — GLF-01/GLF-03, the pinned
corpus through both forge paths against the real gates; the parity contract
is exercised against the GitHub path today). The LIVE parity (the GitLab
instance producing equivalent gate verdicts) is deferred **in relation to
OI-001**: with the instance dormant (OI-001), there is no second forge to
parity against. The readiness statement: the parity machinery is exercised
(pinned corpus, both paths, real gates); the live parity lands with the
instance activation (OI-001's successor decision).

## OI-003 — the backup/restore deferral review (glf-oi-003)

An OI-003 review SHALL state whether backup/restore work is dormant or
activated in relation to the latest OI-001 adoption and instance decision.

**Decision: DORMANT (in relation to OI-001).** The backup/restore work for
the GitLab instance (instance state backup, restore drill) is **dormant**:
it is instance-scoped work — with the instance dormant (OI-001), there is no
instance state to back up or restore. The review is stated in relation to
OI-001's decision: OI-001 dormant → OI-003 dormant; when OI-001 activates
the instance, OI-003 activates with it (the backup/restore drill precedes
the instance's production use). The fleet's backup/restore machinery that
does exist (the secret-store backup/restore, the monitor recovery contract
— mon-recovery-01..05) is the template the instance drill follows.

## The decision chain

OI-001 (instance adoption: DORMANT) → OI-002 (live parity: DEFERRED with
OI-001) → OI-003 (backup/restore: DORMANT in relation to OI-001). Each
review states its readiness in relation to the latest OI-001 decision; a
future OI-001 activation re-opens OI-002 and OI-003 in the same relation.
The records are signed and dated (the owner decision form: the decision,
the relation, the trigger).

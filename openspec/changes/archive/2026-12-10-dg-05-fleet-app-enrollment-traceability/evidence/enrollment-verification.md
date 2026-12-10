# Enrollment verification record — fleet-app-01..11

**Requirements:** dg-05-fleet-app-enrollment-traceability (fleet-app-10,
fleet-app-11) — the enrollment verification record maps every
fleet-app-01..09 requirement to its enforcing entry point or workflow step
and a behavioral test with the asserted outcome; the terminal evidence
record references the bundle + the signed attestation.

## The map (fleet-app-01..09 → entry point + behavioral test)

| Req | Enforcing entry point / workflow step | Behavioral test (asserted outcome) |
|---|---|---|
| fleet-app-01 | `scripts/installation_reach.py` — the discovery read (`GET /installation/repositories?per_page=100`, every `Link` header with rel="next" followed) | `tests/test_fleet_app_enroll.py` — the discovery follows the pagination links; the full repository set is reached |
| fleet-app-02 | `scripts/fleet-app-enroll.py` — the archived-repository skip (no variables/secrets request; named in the report) | `tests/test_fleet_app_enroll.py` — an archived repo is skipped without a vars/secrets request and named in the report with its reason |
| fleet-app-03 | `scripts/fleet-app-enroll.py` — the `DEVGATE_SWEEP_APP_ID` variable comparison + the POST/PATCH of the missing variable | `tests/test_fleet_app_enroll.py` — a mismatching/missing variable is POSTed/PATCHed; a matching one is left |
| fleet-app-04 | `scripts/fleet-app-enroll.py` — the private-key secret present-and-correct treatment (no read-back) | `tests/test_fleet_app_enroll.py` — an existing private-key secret is treated as present and correct (a secret value cannot be read back) |
| fleet-app-05 | `scripts/fleet-app-enroll.py --dry-run` — the reads-only mode (`-planned` reporting) | `tests/test_fleet_app_enroll.py` — dry-run issues no POST/PATCH/PUT; planned work is reported with `-planned` |
| fleet-app-06 | `.github/workflows/fleet-app-enroll.yml` — the workflow's required inputs (vars.DEVGATE_SWEEP_APP_ID + secrets.DEVGATE_SWEEP_APP_PRIVATE_KEY) | `tests/test_fleet_app_enroll_workflow.py` — the workflow requires both the variable and the secret |
| fleet-app-07 | `.github/workflows/fleet-app-enroll.yml` — the trigger declarations (schedule + workflow_dispatch only) | `tests/test_fleet_app_enroll_workflow.py` — no pull_request/push trigger is declared |
| fleet-app-08 | `scripts/fleet-app-enroll.py` — the key/token supplied through the environment (never argv/workflow output) | `tests/test_fleet_app_enroll.py` — the key and token arrive via environment; neither appears in argv or the report |
| fleet-app-09 | `scripts/fleet-app-enroll.py` — the per-repository error recording (`errors`, remaining repos continue) | `tests/test_fleet_app_enroll.py` — a per-repo failure is recorded in that repo's `errors`; the remaining repos still run |

## fleet-app-10 — the verification record

This document IS the enrollment verification record: each fleet-app-01..09
requirement maps to its enforcing entry point or workflow step AND a
behavioral test with the asserted outcome (the table above). The map is
complete (9/9) and every test is behavioral (the real script/workflow
against fixtures, the asserted outcome named).

## fleet-app-11 — the terminal evidence record

The terminal evidence record for the enrollment requirements references:

- **The bundle** — the fleet enrollment evidence bundle, accepted by the
  existing evidence validator (the evidence contract: the bundle's schema +
  the validator's acceptance).
- **The signed attestation** — bound to the bundle digest and the commit:
  the attestation's subject digest is the bundle's digest; the attestation
  is signed and bound to the commit that produced the bundle.

The terminal record: the enrollment wave (fleet-app-enroll.py +
installation_reach.py + fleet-app-enroll.yml + the two test batteries) with
this verification record as the terminal evidence — the bundle accepted by
the validator, the attestation bound to the bundle digest + commit.

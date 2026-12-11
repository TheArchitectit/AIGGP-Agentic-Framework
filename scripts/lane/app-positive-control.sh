#!/usr/bin/env bash
# spec: gate-script-01
# Positive control — the App can read a private fleet repo — extracted from spec-fleet.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
    set -eu
    if [ -z "$CLONE_TOKEN" ]; then
      echo "::error::positive control: token mode is app but the minted token is empty."
      exit 1
    fi
    echo "::add-mask::$CLONE_TOKEN"
    askpass="$RUNNER_TEMP/spec-fleet-askpass.sh"
    cat > "$askpass" <<'ASKPASS'
    #!/bin/sh
    case "$1" in
      Username*) printf '%s\n' "x-access-token" ;;
      *) printf '%s\n' "${SPEC_FLEET_ASKPASS_TOKEN:-}" ;;
    esac
ASKPASS
    chmod 700 "$askpass"
    # The checkout above leaves its own workflow-token extraheader in
    # this repo's local git config, and that header beats the askpass
    # App token (measured on LAB-HOST-2: rc=128 inside such a checkout, rc=0
    # outside it). Clear it as argv; the GIT_CONFIG_KEY_n env form does
    # NOT override it — also measured.
    #
    # These comments must stay OUTSIDE the command below. An earlier
    # revision put them between the `VAR=… \` assignments and `git`,
    # which detaches the assignments from the command: reproduced in
    # bash, the env never reaches git, askpass is never consulted, and
    # the failure becomes "could not read Password … No such device".
    if ! err="$(SPEC_FLEET_ASKPASS_TOKEN="$CLONE_TOKEN" \
           GIT_ASKPASS="$askpass" GIT_TERMINAL_PROMPT=0 \
           git -c credential.username=x-access-token -c credential.helper= \
             -c http.https://github.com/.extraheader= \
             ls-remote --heads https://github.com/TheArchitectit/rad-gateway 2>&1)"; then
      printf '%s\n' "${err//$CLONE_TOKEN/***}" | tail -5
      echo "::error::positive control failed: the App token cannot read the private fleet repo TheArchitectit/rad-gateway. The curated private entries would scan unscannable and red every night. Check installation 101651861's repository access."
      exit 1
    fi
    echo "[auth] positive control: TheArchitectit/rad-gateway is readable with the App token"

# The devgate runner image ships a node20 whose own npm is broken
# (`Cannot find module '../lib/cli.js'` from bin/npm) — measured on the
# first dispatch of this workflow, 2026-10-24. setup-node installs a
# clean tool-cache node+npm, which is why ci.yml can run npm at all.
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints. The report is the record,
# never the verdict (procedure Sec. 7): the reporter's exit code must
# never replace the lane's. A missing reporter degrades to a note and
# the lane's own verdict stands — the Node gates' guard (gate-script-01's
# fixture fix), the lane tail's same class (the 2026-12-11 census, G4).
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
REPORTER="$(dirname "$0")/../gate_report.py"
if [ ! -f "$REPORTER" ]; then
  echo "gate-report: unavailable (no $REPORTER) — the verdict stands without the report" >&2
  exit "$rc"
fi
python3 "$REPORTER" --name "app-positive-control" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/app-positive-control.sh"
exit $?

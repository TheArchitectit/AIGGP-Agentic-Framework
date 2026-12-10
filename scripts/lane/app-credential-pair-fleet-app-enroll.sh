#!/usr/bin/env bash
# spec: gate-script-01
# Check the App credential pair (fail closed, named) — extracted from fleet-app-enroll.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
    set -eu
    if [ -z "$APP_ID" ]; then
      echo "::error::vars.DEVGATE_SWEEP_APP_ID is missing."
      exit 1
    fi
    if [ -z "$APP_KEY" ]; then
      echo "::error::secrets.DEVGATE_SWEEP_APP_PRIVATE_KEY is missing."
      exit 1
    fi
    echo "[auth] GitHub App credential pair is configured."

# 2. Mint the installation token after the credential pair passes validation.
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints.
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
python3 "$(dirname "$0")/../gate_report.py" --name "app-credential-pair" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/app-credential-pair-fleet-app-enroll.sh"
exit $?

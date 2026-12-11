#!/usr/bin/env bash
# spec: gate-script-01
# Check the App credential pair (fail closed, named) — extracted from release.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
    set -eu
    if [ -n "$APP_ID" ] && [ -z "$APP_KEY" ]; then
      echo "::error::vars.DEVGATE_SWEEP_APP_ID is set but secrets.DEVGATE_SWEEP_APP_PRIVATE_KEY is missing."
      echo "::error::Failing closed: a configured App never falls through to a wider identity."
      exit 1
    fi
    echo "[auth] app id variable: $([ -n "$APP_ID" ] && echo set || echo unset)"

# 2. Mint the installation token. Skipped only when the variable is unset;
#    the pin is a full SHA, never a tag.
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
python3 "$REPORTER" --name "app-credential-pair" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/app-credential-pair.sh"
exit $?

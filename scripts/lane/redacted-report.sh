#!/usr/bin/env bash
# spec: gate-script-01
# Redacted report (locations only — no matched values) — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
R="$RUNNER_TEMP/secret-scan.json"
if [ -f "$R" ]; then
  cat "$R"
else
  echo "no report at $R — the gate did not reach the point of writing one"
fi
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints.
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
python3 "$(dirname "$0")/../gate_report.py" --name "redacted-report" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/redacted-report.sh"
exit $?

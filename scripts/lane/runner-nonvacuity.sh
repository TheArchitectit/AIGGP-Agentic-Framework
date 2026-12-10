#!/usr/bin/env bash
# spec: gate-script-01
# runner discovered tests (non-vacuity) — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
if [ -z "${RUNNER_REPORT:-}" ] || [ ! -f "$RUNNER_REPORT" ]; then
  echo "FAIL: missing file-runner completion report."
  exit 1
fi
count="$(sed -nE 's/^TOTAL: [0-9]+ passed, [0-9]+ failed across ([0-9]+) files in .+$/\1/p' "$RUNNER_REPORT")"
if [[ ! "$count" =~ ^[1-9][0-9]*$ ]]; then
  echo "FAIL: the runner completion report has no positive file count."
  exit 1
fi
echo "runner discovered $count test file(s)"
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints.
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
python3 "$(dirname "$0")/../gate_report.py" --name "runner-nonvacuity" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/runner-nonvacuity.sh"
exit $?

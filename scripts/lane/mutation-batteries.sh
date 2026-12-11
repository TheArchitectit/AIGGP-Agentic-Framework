#!/usr/bin/env bash
# spec: gate-script-01
# mutation batteries (every guard killable by exactly one named test) — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
for b in tests/mutation_battery_size_scope.py \
         tests/mutation_battery_image_cycle.py \
         tests/mutation_battery_image_state.py \
         tests/mutation_battery_publish_trigger.py \
         tests/mutation_battery_secret_scan_fleet.py \
         tests/mutation_battery_runner_sweep.py \
         tests/mutation_battery_scan_report.py \
         tests/mutation_battery_scan_view.py \
         tests/mutation_battery_monitor_default_deny.py \
         tests/mutation_battery_runbook_claims.py \
         tests/mutation_battery_zig_comment.py \
         tests/mutation_battery_compat.py \
         tests/mutation_battery_fork_guard.py \
         tests/mutation_battery_oap_acceptance.py; do
  echo "::group::$b"
  python3 "$b" || exit 1
  echo "::endgroup::"
done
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
python3 "$REPORTER" --name "mutation-batteries" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/mutation-batteries.sh"
exit $?

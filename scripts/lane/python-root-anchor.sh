#!/usr/bin/env bash
# spec: gate-script-01
# python scanner root-anchoring fixture suite — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
python3 -m pytest tests/test_python_root_anchor.py -q
      # The Node sibling — deleted by 9c19259 under a container-only commit
      # message, restored 2026-09-26. All three scanner headers name it as
      # the fixture that locks their root contract; without it live here the
      # claim was orphaned. Explicit step (not just runner-collected) keeps
      # the contract visible by name, same as the Python step above.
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
python3 "$REPORTER" --name "python-root-anchor" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/python-root-anchor.sh"
exit $?

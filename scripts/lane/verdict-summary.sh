#!/usr/bin/env bash
# spec: gate-script-01
# Verdict summary — extracted from open-item-gates.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
echo "open_item_aging   $OPEN_ITEM_AGING_OUTCOME"
echo "secret_rotation   $SECRET_ROTATION_OUTCOME"
echo "surface_reach     $SURFACE_REACH_OUTCOME"
echo "evidence_claim    $EVIDENCE_CLAIM_OUTCOME"
echo "These gates DETECT violations that have already landed on this"
echo "branch. They do not block a push. Local hooks block in the moment"
echo "(scripts/hooks/, install: git config core.hooksPath scripts/hooks)."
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
python3 "$REPORTER" --name "verdict-summary" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/verdict-summary.sh"
exit $?

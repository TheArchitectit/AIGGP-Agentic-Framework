#!/usr/bin/env bash
# spec: gate-script-01
# Schemas resolve inside the image — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
podman run --rm --read-only --read-only-tmpfs --cap-drop=ALL \
  --security-opt=no-new-privileges --network=none \
  --entrypoint python3 devgate-coherence -c \
  "from hub.coherence import schemacheck; schemacheck.load('request.schema.json'); schemacheck.load('result.schema.json'); print('schemas OK in image')"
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
python3 "$REPORTER" --name "schemas-in-image" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/schemas-in-image-ci.sh"
exit $?

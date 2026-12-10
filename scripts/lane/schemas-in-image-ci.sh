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
# digest-bound report line every gate prints.
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
python3 "$(dirname "$0")/../gate_report.py" --name "schemas-in-image" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/schemas-in-image-ci.sh"
exit $?

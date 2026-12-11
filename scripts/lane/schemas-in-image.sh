#!/usr/bin/env bash
# spec: gate-script-01
# Schemas resolve inside the image — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
    if ! command -v podman >/dev/null 2>&1; then
      echo "SKIPPED (same reason as above)"
      exit 0
    fi
    podman run --rm --read-only --read-only-tmpfs --cap-drop=ALL \
      --security-opt=no-new-privileges --network=none \
      --entrypoint python3 devgate-coherence -c \
      "from hub.coherence import schemacheck; schemacheck.load('request.schema.json'); schemacheck.load('result.schema.json'); print('schemas OK in image')"
# The identity record names THE BYTES CONSUMERS PULL, so that is what
# gets checked — not a local store's digest. Measured 2026-09-23: a
# locally built image's `podman image inspect {{.Digest}}` is a value no
# registry ever serves (the push re-encodes the manifest: local
# 2eff3fd9…, registry manifest f470110c… for the same bytes), so the
# previous comparison here was config-against-config — it agreed with
# itself and the S4 pin shipped UNPULLABLE (`manifest unknown` for every
# consumer, while this job was green). Fetchability is the property the
# consumer chain depends on, and it is checkable from here. Measured
# again 2026-09-24: a PULLED image's local `.Digest` is no better an
# axis than a built one's (run 36052355931), so the pull is the whole
# check and nothing local is compared to the record.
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
  --subject-tree --standard "scripts/lane/schemas-in-image.sh"
exit $?

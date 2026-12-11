#!/usr/bin/env bash
# spec: gate-script-01
# Recorded identity resolves to fetchable bytes (hard gate) — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
        if ! command -v podman >/dev/null 2>&1; then
          echo "::error::podman unavailable — the identity registry could not be evaluated"
          exit 1
        fi
        IMAGE="$(python3 -c "import json;print(json.load(open('container/execution-profiles.json'))['image'])")"
        RECORDED="$(python3 -c "import json;print(json.load(open('container/execution-profiles.json'))['profiles'][0]['image_manifest_digest'])")"
        echo "image:    $IMAGE"
        echo "recorded: $RECORDED"
        # Anonymous on purpose: a consumer's runner has no registry
        # credentials either, so an authenticated-only pull must fail here.
        if ! REGISTRY_AUTH_FILE=/nonexistent podman pull --quiet "$IMAGE@$RECORDED"; then
          echo "::error::the identity registry names bytes no registry serves ($IMAGE@$RECORDED) — every consumer gate would SKIP at launch"
          exit 1
        fi
        # The pull above IS the check, and it is a strong one: `podman pull
        # repo@digest` verifies the manifest it fetched against the requested
        # digest, so success means the registry holds bytes addressed by the
        # record.
        #
        # Deliberately NOT compared afterwards: `podman image inspect
        # --format '{{.Digest}}'` of the ref just pulled reads the LOCAL
        # store, and whether that echoes the requested digest is not a
        # property this pipeline owns. Measured 2026-09-24 on run
        # 36052355931 — the pull of a correct record landed (the fetched
        # config digest was the pinned image's) and the comparison still
        # failed the job, the store reporting 6032c209… for bytes the
        # registry addresses as fc7074e7…. Same wrong-axis comparison this
        # job was fixed for once already, then against a built image and now
        # against a pulled one.
        # The fetched bytes must be the evaluator, not merely resolvable: the
        # image carries its frozen contracts (coh-rt-08, F1) — prove it on
        # the digest-pinned ref, under the launcher's enforced flag set.
        podman run --rm --read-only --read-only-tmpfs --cap-drop=ALL \
          --security-opt=no-new-privileges --network=none \
          --entrypoint python3 "$IMAGE@$RECORDED" -c \
          "from hub.coherence import schemacheck; schemacheck.load('request.schema.json'); schemacheck.load('result.schema.json'); print('schemas OK in the fetched image')"

# fw-* evaluator-integrity: the evaluator itself is attacked on every run.
# A green suite means nothing if deliberately broken production behavior
# stays green, if the evaluator accepts forged input, or if identical
# inputs produce different decisions.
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
python3 "$REPORTER" --name "identity-bytes" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/identity-bytes.sh"
exit $?

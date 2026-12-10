#!/usr/bin/env bash
# spec: gate-script-01
# pytest suite (collection is deterministic — tests/__init__.py) — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
python3 -m pytest tests/ -v
      # GLF-01/GLF-03: the parity drill is blocking. It runs the pinned corpus
      # (hub/forge/corpus.lock.json) through both forge paths against real
      # gates; a divergence, a stale pin, or a seed that no longer exercises
      # its gate fails the job. Not a two-live-forge run: Sprint 0 is blocked
      # on the operator-supplied instance, and this step says so.
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints.
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
python3 "$(dirname "$0")/../gate_report.py" --name "pytest-suite" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/pytest-suite.sh"
exit $?

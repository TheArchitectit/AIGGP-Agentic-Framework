#!/usr/bin/env bash
# spec: gate-script-01
# Benchmark corpus — no-op solver must fail everything — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
python3 .benchmarks/harness.py --all --solver "true" && {
  echo "no-op solver PASSED a task — hidden verification cannot detect work"
  exit 1
}
test $? -eq 1 || { echo "corpus invalid (exit != 1)"; exit 1; }
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints.
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
python3 "$(dirname "$0")/../gate_report.py" --name "bench-noop" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/bench-noop.sh"
exit $?

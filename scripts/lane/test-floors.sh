#!/usr/bin/env bash
# spec: gate-script-01
# Test-count floors — extracted from ci.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
python3 tests/gen_floors.py
      # fw-manifest-join-01: a capability declared in one place and wired in
      # another is joined by NAME, and a drifted join fails silently - the item
      # is advertised and unreachable, or wired and invisible. Measured origin:
      # guardrail-mcp 2026-10-18, seven registered MCP tools absent from the
      # authorization table (every credential refused, tools/list still
      # advertised them) while the repo's own guard reported green over a
      # 39-of-61 enumeration. Joins are reviewed data in
      # .guardrails/manifest-joins.json; a stale join FAILS, never skips.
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
python3 "$REPORTER" --name "test-floors" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/test-floors.sh"
exit $?

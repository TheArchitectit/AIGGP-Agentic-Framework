#!/usr/bin/env bash
# spec: fw-ci-08
# self-gate-verdict.sh — the self-gates job's own verdict: a SKIPPED gate is
# not a passed gate.
#
# Why this exists (fw-ci-08): GitHub Actions skips every later step in a job
# once one step fails, unless the step carries `if: always()`. The hub's
# self-gates job died at an early step and every gate after it — the
# completion audit and its ratchet, the charset, the regeneration check, the
# test floors — was reported `skipped`. A skipped step never evaluated its
# subject, so the most important control in the job (the ratchet that says
# the unbacked claims may shrink but never grow) was not evaluated at all
# while the run still looked like a single, ordinary failure.
#
# The workflow marks every gate step `if: always()`, gives it an `id`, and
# passes each step's outcome here (SELF_GATE_OUTCOMES). This script fails on
# any outcome that is not `success`, names every one of them, and refuses a
# zero-outcome run (an empty verdict is not a green verdict).
#
# Usage:
#   SELF_GATE_OUTCOMES="pattern=success checksums=failure" \
#     bash scripts/lane/self-gate-verdict.sh
#
# Exit: 0 every named gate succeeded; 1 any gate failed/skipped/cancelled or
# nothing was named; 3 no outcomes supplied at all.
set -uo pipefail

if [ -z "${SELF_GATE_OUTCOMES:-}" ]; then
  echo "self-gate-verdict: NOT_RUN — no gate outcomes were supplied; a" \
       "verdict over zero gates is not a passed gate" >&2
  exit 3
fi

rc=0
checked=0
failed=""
for pair in $SELF_GATE_OUTCOMES; do
  name="${pair%%=*}"
  outcome="${pair#*=}"
  if [ -z "$name" ] || [ "$name" = "$pair" ] || [ -z "$outcome" ]; then
    echo "::error::self-gate-verdict: malformed outcome '$pair' (expected name=outcome)"
    failed="$failed malformed:${pair}"
    rc=1
    continue
  fi
  checked=$((checked + 1))
  case "$outcome" in
    success)
      printf 'self-gate: %s success\n' "$name"
      ;;
    skipped)
      echo "::error::self-gate $name was SKIPPED — it never evaluated its subject; give the step 'if: always()' and list it here"
      failed="$failed $name(skipped)"
      rc=1
      ;;
    *)
      echo "::error::self-gate $name was $outcome — the gate did not pass"
      failed="$failed $name($outcome)"
      rc=1
      ;;
  esac
done

if [ "$checked" -eq 0 ]; then
  echo "::error::self-gate-verdict: zero gates named — an empty verdict is not a green verdict"
  exit 1
fi

if [ "$rc" -ne 0 ]; then
  echo "self-gate-verdict: FAIL —${failed:- (unnameable)}"
else
  echo "self-gate-verdict: OK — all $checked gate(s) evaluated and passed"
fi

# The uniform report (gate-report-01..03). The verdict above stands whatever
# the reporter does: its exit code never replaces this lane's (procedure
# Sec. 7), and its count is the number of gates this verdict actually read.
REPORTER="$(dirname "$0")/../gate_report.py"
if [ -f "$REPORTER" ]; then
  if [ "$rc" -eq 0 ]; then RESULT=OK; else RESULT=FAIL; fi
  python3 "$REPORTER" --name self-gate-verdict --result "$RESULT" \
    --checked "$checked" \
    --surfaces "self-gate steps evaluated: $checked; skipped gates are failures" \
    --subject-file .github/workflows/ci.yml \
    --standard "scripts/lane/self-gate-verdict.sh" || true
fi
exit "$rc"

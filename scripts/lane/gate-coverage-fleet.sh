#!/usr/bin/env bash
# spec: fw-gate-suite-02
# gate-coverage-fleet.sh — the fleet's gate-suite coverage, reported from the
# hub, never charged to the hub's own push.
#
# Stream A of the 2026-12-12 overnight queue: the hub runs all 29 gates of
# `.guardrails/openspec-gate-suite.json`; five of the six sibling repos ran
# 4-8 each. `gate_coverage_check.py --repo .` makes ONE repo's gap a failure
# (that is the hub's own step in the self-gates job). This lane runs the
# `--fleet` mode instead, and its contract is different ON PURPOSE: another
# repo's debt must be VISIBLE from the hub without blocking the hub's push.
#
#   rc 0 (every repo covered)    -> reported OK
#   rc 1 (fleet gaps)            -> every gap printed + a warning annotation
#                                   + the full list in the job summary,
#                                   verdict line FAIL, this step still passes
#   --fleet with no repo present -> NOT_RUN, blocker named (the runner has no
#                                   fleet tree mounted), never a fake gap list
#   anything else (usage, no suite manifest: zero gates evaluated) -> FAIL
#
# The exit code is the lane's, not the reporter's (procedure Sec. 7) — and
# the lane's exit code is 0 for both OK and fleet-gaps, because the hub is
# not accountable for another repository's CI. The reason is printed; the
# result is not rounded up to a green.
#
# Usage: FLEET_ROOT=/path/to/fleet bash scripts/lane/gate-coverage-fleet.sh
set -uo pipefail

ROOT="${FLEET_ROOT:-..}"
REPORTER="$(dirname "$0")/../gate_report.py"

report() {  # result checked surfaces
  if [ -f "$REPORTER" ]; then
    python3 "$REPORTER" --name gate-coverage-fleet --result "$1" \
      --checked "$2" --surfaces "$3" \
      --standard "scripts/lane/gate-coverage-fleet.sh" || true
  else
    echo "gate-report: unavailable (no $REPORTER) — the verdict stands without the report" >&2
  fi
}

# The fleet check's own report line carries the evaluated-input count; reuse
# it rather than inventing a second count that can disagree.
evaluated() {
  printf '%s\n' "$OUT" | sed -n 's/^gate-report: gate-coverage [A-Z_]* — \([0-9][0-9]*\) checked.*/\1/p' | tail -1
}

if [ ! -d "$ROOT" ]; then
  echo "::notice::gate-coverage-fleet: NOT_RUN — fleet root '$ROOT' does not exist on this runner; another repo's coverage was not evaluated"
  report NOT_RUN 0 "fleet root '$ROOT' absent — no repo evaluated"
  exit 0
fi

OUT="$(python3 scripts/gate_coverage_check.py --fleet "$ROOT" 2>&1)"
rc=$?
printf '%s\n' "$OUT"

if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  {
    echo "## Gate suite coverage across the fleet (advisory)"
    echo
    echo "Fleet root: \`$ROOT\` — reported from the hub, never blocking this repo's push."
    echo
    echo '```'
    printf '%s\n' "$OUT"
    echo '```'
  } >> "$GITHUB_STEP_SUMMARY"
fi

CHECKED="$(evaluated)"
[ -n "$CHECKED" ] || CHECKED=0

case "$rc" in
  0)
    report OK "$CHECKED" \
      "every fleet repo named in the suite manifest carries the suite"
    exit 0
    ;;
  1)
    gaps="$(printf '%s\n' "$OUT" | grep -c 'GAP ' || true)"
    printf '%s\n' "$OUT" | grep 'GAP ' | while IFS= read -r line; do
      echo "::warning::gate-coverage-fleet: ${line#  }"
    done
    echo "::warning::gate-coverage-fleet: $gaps gap(s) across the fleet — the hub's push is NOT blocked by another repo's debt (reported, not charged)"
    report FAIL "$CHECKED" \
      "$gaps fleet gap(s) — advisory: another repo's coverage never fails this repo"
    echo "gate-coverage-fleet: FAIL — $gaps fleet gap(s) reported; the hub's own coverage is a separate, blocking gate (fw-gate-suite-01)"
    exit 0
    ;;
  *)
    if printf '%s\n' "$OUT" | grep -q 'gate-report: gate-coverage NOT_RUN'; then
      echo "::notice::gate-coverage-fleet: NOT_RUN — no listed fleet repo could be evaluated under '$ROOT' (no fleet tree mounted here); nothing was checked, so nothing is reported"
      report NOT_RUN 0 "no listed fleet repo present under '$ROOT' — nothing evaluated"
      exit 0
    fi
    echo "::error::gate-coverage-fleet: the coverage gate could not evaluate the fleet (exit $rc) — zero gates checked is not a green"
    report FAIL 0 "coverage gate exited $rc — nothing evaluated"
    exit "$rc"
    ;;
esac

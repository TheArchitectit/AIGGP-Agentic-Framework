#!/usr/bin/env bash
# spec: gate-script-01
# Credentialed clone path (token never leaves the runner) — extracted from secret-fleet.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
set -eu
if [ -n "$APP_TOKEN" ]; then
  TOKEN="$APP_TOKEN"
  MODE=app
  echo "[auth] token_mode=app selection=deliberate tier=T1 scope=installation"
else
  if [ -n "$APP_ID_SET" ]; then
    echo "::error::configured App mint returned no token; refusing fallback"
    exit 1
  fi
  [ -n "$DEFAULT_TOKEN" ] || { echo "::error::workflow token is empty; refusing unauthenticated fallback"; exit 1; }
  TOKEN="$DEFAULT_TOKEN"
  MODE=default-only
  echo "Sprint 0.1 is not done (vars.DEVGATE_SWEEP_APP_ID unset)."
  echo "Falling back deliberately to the repository-scoped default token."
  echo "[auth] token_mode=workflow selection=fallback tier=T2 scope=repository-only"
  echo "The declaration will shrink to this repo and the count-parity"
  echo "step below will fail naming the delta. That is the designed"
  echo "output; the fix is Sprint 0.1, not a wider default token."
fi
[ -n "$TOKEN" ] || { echo "no token resolvable"; exit 1; }
echo "::add-mask::$TOKEN"
git config --global credential.helper store
printf 'https://x-access-token:%s@github.com\n' "$TOKEN" > "$HOME/.git-credentials"
chmod 0600 "$HOME/.git-credentials"
echo "token_mode=$MODE" >> "$GITHUB_OUTPUT"
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints.
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
python3 "$(dirname "$0")/../gate_report.py" --name "credentialed-clone" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/credentialed-clone.sh"
exit $?

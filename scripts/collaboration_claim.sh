#!/usr/bin/env bash
# Usage: collaboration_claim.sh <PT-ID|alias> --agent <id> [--operator <login>]
# [--job <id>] [--base origin/main] [--slug <branch-slug>]
# Metadata comes from fetched origin/main. Tools come from the installed DevGate.
# Success records PARTITION_ID, SLICE_ID and SLICE_CLAIM under the local Git
# claims directory; a plain script cannot modify its caller's environment.
# spec: collab-claim-01
set -euo pipefail
SET_ID="" AGENT="" OPERATOR="" BASE="origin/main" SLUG="" JOB=""
while [ $# -gt 0 ]; do
  case "$1" in
    --agent) AGENT="$2"; shift 2 ;;
    --operator) OPERATOR="$2"; shift 2 ;;
    --job) JOB="$2"; shift 2 ;;
    --base) BASE="$2"; shift 2 ;;
    --slug) SLUG="$2"; shift 2 ;;
    *) SET_ID="$1"; shift ;;
  esac
done
[ -n "$SET_ID" ] && [ -n "$AGENT" ] || {
  printf '%s\n' 'need <PT-ID|alias> --agent <id>' >&2; exit 2;
}
case "$SET_ID" in
  *[!A-Za-z0-9._-]*|.*|*..*) printf 'invalid id %s\n' "$SET_ID" >&2; exit 2 ;;
esac
cd "$(git rev-parse --show-toplevel)"
[ "$BASE" = origin/main ] || { printf '%s\n' 'only --base origin/main is supported' >&2; exit 2; }
[ -n "$SLUG" ] || SLUG="$(printf '%s' "$SET_ID" | tr '[:upper:]' '[:lower:]' | tr -d '.')"
branch="work/$SLUG"
git check-ref-format --branch "$branch" >/dev/null
if git show-ref --verify --quiet "refs/heads/$branch"; then
  printf '%s already exists; use a new --slug (no claim made)\n' "$branch" >&2
  exit 2
fi
[ -z "$(git status --porcelain)" ] || { printf '%s\n' 'claim from a clean checkout' >&2; exit 2; }
git fetch --quiet origin refs/heads/main:refs/remotes/origin/main
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
tooldir="$(mktemp -d)"; trap 'rm -rf "$tooldir"' EXIT
for tool in slice_ledger.py slice_bridge.py slice_routing.py slice_partition_store.py slice_partition_replay.py slice_partitions.py collaboration_view.py slice_sessions.py slice_session_state.py; do
  cp "$source_dir/$tool" "$tooldir/$tool"
done
case "$SET_ID" in
  PT-*) python3 -B "$tooldir/slice_partitions.py" claim "$SET_ID" --agent "$AGENT" ${OPERATOR:+--operator "$OPERATOR"} ${JOB:+--job "$JOB"} ;;
  *) python3 -B "$tooldir/slice_ledger.py" claim "$SET_ID" --agent "$AGENT" ${OPERATOR:+--operator "$OPERATOR"} ${JOB:+--job "$JOB"} ;;
esac
# The claim fetches origin/main. Resolve that same revision after it succeeds,
# not a revision captured before the claim. Each checkout has one session.
base=$(git rev-parse --verify refs/remotes/origin/main^{commit})
git switch -c "$branch" --no-track "$base" || {
  printf '%s\n' 'Claim recorded. Keep this checkout and handle; inspect before working or releasing.' >&2
  exit 1
}

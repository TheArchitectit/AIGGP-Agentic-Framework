#!/usr/bin/env bash
# spec: collab-branch-01
# Close one work/ branch by compare-and-delete. No ledger changes.
# usage: bash scripts/retire-work.sh work/<name> <expected-full-sha> [--abandon]
# Without --abandon the tip must already be contained in origin/main.
# With --abandon an unlanded tip is dropped on purpose. A branch that carries a
# live claim is refused until that claim is released. The dropped sha is printed
# so a release reason or audit record can cite it. Never touches main or the
# claim ref refs/claims/ledger, and never deletes a branch that moved past the
# expected tip.
set -euo pipefail
die() { printf 'retire-work: %s\n' "$*" >&2; exit 1; }
abandon="${3:-}"
branch=$1 tip=$2 ref=refs/heads/$1
[[ $branch == work/* && $branch != */ && $branch != *..* && $branch != *[!A-Za-z0-9._/-]* ]] || die 'need a work/ branch name'
[[ $tip =~ ^[0-9a-f]{40}$ ]] || die 'need the full SHA of the tip being retired'
git check-ref-format "$ref" || die 'invalid branch'
cd "$(git rev-parse --show-toplevel)"
for state in MERGE_HEAD REBASE_HEAD CHERRY_PICK_HEAD rebase-merge rebase-apply; do
  [[ ! -e $(git rev-parse --git-path "$state") ]] || die 'integration in progress'
done
git fetch -q origin refs/heads/main:refs/remotes/origin/main
before=$(git rev-parse origin/main)
remote=$(git ls-remote --heads origin "$ref")
[[ -n $remote ]] || die 'no such remote branch; nothing to retire'
[[ $remote == "$tip"$'\t'"$ref" ]] || die 'remote branch moved; kept it'
git fetch -q origin "$ref"
git cat-file -e "$tip^{commit}" || die 'tip object missing after fetch; kept it'
if git merge-base --is-ancestor "$tip" "$before"; then
  how='landed'
else
  [[ -n $abandon ]] || die "tip $tip is not in origin/main; pass --abandon to drop it on purpose"
  how='abandoned'
  if [[ $branch =~ ^work/[0-9]{4}-[0-9]{2}-[0-9]{2}-(.*-)?(pt)-([0-9]{4})-([0-9a-f]{12})$ ]]; then
    id="${BASH_REMATCH[2]^^}-${BASH_REMATCH[3]}"
    handle="${BASH_REMATCH[4]}"
    info=$(python3 -B scripts/collaboration.py status "$id" 2>/dev/null |
      python3 -I -c 'import json,sys; s=json.load(sys.stdin)["status"]; print(s["state"], s.get("claim") or "-")' 2>/dev/null) \
      || die "claim state of $id unreadable; kept the branch"
    status=${info%% *}
    live_claim=${info##* }
    case $status in
      claimed|in_review|blocked)
        [[ $live_claim != "$handle" ]] ||
          die "$id is $status under claim $live_claim; release the claim before abandoning its branch" ;;
    esac
  fi
fi
git push --force-with-lease="$ref:$tip" origin ":$ref"
[[ -z $(git ls-remote --heads origin "$ref") ]] || die 'remote branch still present'
if git show-ref --verify --quiet "$ref"; then
  [[ $(git rev-parse "$ref") == "$tip" ]] || die 'remote branch retired; local branch moved, kept it'
  [[ $(git branch --show-current) != "$branch" ]] || git switch -q --detach
  git branch -q -D -- "$branch"
fi
if [[ -n $abandon && $how == abandoned ]]; then
  printf 'Retired %s at %s, abandoned; origin/main %s is unchanged. Cite %s in the release reason or audit record.\n' "$branch" "$tip" "$before" "$tip"
else
  printf 'Retired %s at %s, landed in origin/main %s\n' "$branch" "$tip" "$before"
fi

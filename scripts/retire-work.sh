#!/usr/bin/env bash
# spec: collab-branch-01, collab-recover-01
# Close one work/ branch by compare-and-delete. No ledger changes.
# usage: bash scripts/retire-work.sh work/<name> <expected-full-sha> [--abandon | --preserve <namespace>]
# Without --abandon the tip must already be contained in origin/main.
# With --abandon an unlanded tip is preserved under preserve/ before retirement.
# --preserve chooses a namespace instead. Live claims must first be released.
# A fresh review commit cites the source, archive and exact revision.
# Origin publishes the archive and receipt atomically with the leased deletion.
# The operation never updates main or the
# claim ref refs/claims/ledger, and never deletes a branch that moved past the
# expected tip.
set -euo pipefail
die() { printf 'retire-work: %s\n' "$*" >&2; exit 1; }
[[ $# -ge 2 ]] || die 'need work/<name> and its full SHA'
branch=$1 tip=$2 ref=refs/heads/$1
shift 2
namespace=""
finish_landed=0
if [[ $# == 1 && $1 == --finish-landed ]]; then
  # finish-work can resume after the remote ref is gone but local cleanup remains.
  finish_landed=1
elif [[ $# == 1 && $1 == --abandon ]]; then
  namespace=preserve
elif [[ $# == 2 && $1 == --preserve ]]; then
  namespace=$2
  [[ $namespace =~ ^[A-Za-z0-9][A-Za-z0-9._/-]*$ && ${namespace%%/*} != work ]] ||
    die 'need a durable namespace outside work/'
  git check-ref-format "refs/heads/$namespace/tip" || die 'invalid preservation namespace'
elif [[ $# != 0 ]]; then
  die 'expected --abandon or --preserve <namespace>'
fi
[[ $branch == work/* ]] || die 'need a work/ branch name'
# finish-work historically accepts every Git-valid work/ name. Keep the
# narrower operator-facing grammar for direct retirement and abandonment.
[[ $finish_landed == 1 || $branch != *[!A-Za-z0-9._/-]* ]] || die 'invalid work/ branch name'
[[ $tip =~ ^[0-9a-f]{40}$ ]] || die 'need the full SHA of the tip being retired'
git check-ref-format "$ref" || die 'invalid branch'
cd "$(git rev-parse --show-toplevel)"
for state in MERGE_HEAD REBASE_HEAD CHERRY_PICK_HEAD rebase-merge rebase-apply; do
  [[ ! -e $(git rev-parse --git-path "$state") ]] || die 'integration in progress'
done
git fetch -q origin refs/heads/main:refs/remotes/origin/main
before=$(git rev-parse origin/main)
remote=$(git ls-remote --heads origin "$ref")
delete_ref=()
if [[ -n $remote ]]; then
  [[ $remote == "$tip"$'\t'"$ref" ]] || die 'remote branch moved; kept it'
  git fetch -q origin "$ref"
  delete_ref=(":$ref")
else
  [[ $finish_landed == 1 ]] || die 'no such remote branch; nothing to retire'
  [[ $(git rev-parse --verify -q "$ref") == "$tip" ]] || die 'no matching local branch to retire'
fi
git cat-file -e "$tip^{commit}" || die 'tip object missing after fetch; kept it'
if git merge-base --is-ancestor "$tip" "$before"; then
  how='landed'
else
  [[ -n $namespace ]] || die "tip $tip is not in origin/main; pass --abandon or --preserve <namespace> to preserve and retire it"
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
# Publish the archive and its review citation in the same ref transaction
# as the leased deletion. A rejected archive or receipt retains the source.
namespace=${namespace:-preserve}
preserved="refs/heads/$namespace/${branch#work/}/$tip"
existing=$(git ls-remote --heads origin "$preserved")
if [[ -n $existing && $existing != "$tip"$'\t'"$preserved" ]]; then
  die "preservation readback mismatch; kept $branch"
fi
# A fresh receipt per attempt makes its creation an actual remote update
# even if a previous reviewer has already archived the same revision.
attempt=$(python3 -c 'import uuid; print(uuid.uuid4().hex)')
record="retirement-review/$tip/$attempt"
record_ref="refs/heads/$record"
# Keep receipt refs outside the release-tag namespace. The original tip is
# the parent of the receipt, so an independently clonable record retains it.
receipt=$(git commit-tree "$tip^{tree}" -p "$tip" <<EOF
Branch retirement record
Source: $ref
Revision: $tip
Preservation ref: $preserved
Integration revision: $before
Review ref: $record_ref
Disposition: $how
EOF
)
git push --atomic --force-with-lease="$ref:$tip" --force-with-lease="$record_ref:" \
  --force-with-lease="$preserved:${existing%%$'\t'*}" origin \
  "$tip:$preserved" "$receipt:$record_ref" "${delete_ref[@]}" || die "atomic retirement refused; inspect the remote refs"
remaining=$(git ls-remote --heads origin "$ref") || die "source deletion could not be verified"
[[ -z $remaining ]] || die 'remote branch still present'
archive_readback=$(git ls-remote --heads origin "$preserved") || die "archive could not be verified"
record_readback=$(git ls-remote --refs origin "$record_ref") || die "review receipt could not be verified"
[[ $archive_readback == "$tip"$'\t'"$preserved" && $record_readback == "$receipt"$'\t'"$record_ref" ]] ||
  die "archived tip or review receipt changed after retirement; inspect $record_ref"
printf 'Preserved %s at %s as %s; review record %s\n' "$branch" "$tip" "$preserved" "$record_ref"
if git show-ref --verify --quiet "$ref"; then
  [[ $(git rev-parse "$ref") == "$tip" ]] || die 'remote branch retired; local branch moved, kept it'
  [[ $(git branch --show-current) != "$branch" ]] || git switch -q --detach
  occupied=$(git for-each-ref --format='%(worktreepath)' "$ref")
  [[ -z $occupied ]] || die 'remote branch retired; local branch is checked out elsewhere, kept it'
  git update-ref -d "$ref" "$tip" || die 'remote branch retired; local branch moved, kept it'
fi
if [[ $how == abandoned ]]; then
  printf 'Retired %s at %s, abandoned; integration revision observed: %s.\n' "$branch" "$tip" "$before"
else
  printf 'Retired %s at %s, landed in origin/main %s\n' "$branch" "$tip" "$before"
fi

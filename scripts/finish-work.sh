#!/usr/bin/env bash
# spec: collab-branch-01, collab-recover-01
# Land a reviewed work tip and retire only that exact branch. No ledger changes.
set -euo pipefail
die() { printf 'finish-work: %s\n' "$*" >&2; exit 1; }
[[ $# == 2 ]] || die 'usage: bash scripts/finish-work.sh work/<branch> <reviewed-full-sha>'
branch=$1 tip=$2 ref=refs/heads/$1
[[ $branch == work/* && $tip =~ ^[0-9a-f]{40}$ ]] || die 'need work/<branch> and a full SHA'
git check-ref-format "$ref" || die 'invalid branch'
retire_script=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/retire-work.sh
# The later switch to main can replace this path. Keep the helper from the
# same checkout as the running finish command until the reviewed tip retires.
exec {retire_fd}<"$retire_script" || die 'retirement helper unavailable'
cd "$(git rev-parse --show-toplevel)"
[[ -z $(git status --porcelain) ]] || die 'commit and push work first'
for state in MERGE_HEAD REBASE_HEAD CHERRY_PICK_HEAD rebase-merge rebase-apply; do
  [[ ! -e $(git rev-parse --git-path "$state") ]] || die 'integration in progress'
done
current=$(git branch --show-current)
[[ $current == "$branch" || $current == main ]] || die 'run from the reviewed branch or main'
git fetch -q origin refs/heads/main:refs/remotes/origin/main
before=$(git rev-parse origin/main)
# Checksum gate: a tracked script edited without CHECKSUMS.sha256 is a red tag
# tree. It enumerates the covered set through git, so it runs in the checkout
# only when HEAD is the reviewed tip. The tooling lives in the untracked
# .devgate clone: its absence is NOT_RUN with a named blocker, not a pass.
root=$(git rev-parse --show-toplevel)
generator=$root/.devgate/scripts/gen-checksums.py
if [[ ! -f $generator ]]; then
  printf 'finish-work: checksums gate NOT_RUN — .devgate tooling absent\n' >&2
elif [[ $(git rev-parse HEAD) != "$tip" ]]; then
  printf 'finish-work: checksums gate NOT_RUN — HEAD is not the reviewed tip\n' >&2
elif ! python3 -B "$generator" --repo "$root" verify >&2; then
  die "checksums verify failed at $tip; regenerate the manifest in the work commit"
fi
remote=$(git ls-remote --heads origin "$ref")
local_tip=$(git rev-parse -q --verify "$ref" || :)
[[ -z $local_tip || $local_tip == "$tip" ]] || die 'local branch moved; kept it'
[[ -z $remote || $remote == "$tip"$'\t'"$ref" ]] || die 'remote branch moved; kept it'
if ! git merge-base --is-ancestor "$tip" "$before"; then
  [[ -n $remote && $current == "$branch" && $local_tip == "$tip" ]] || die 'check in and verify the work branch first'
  git merge-base --is-ancestor "$before" "$tip" || die 'main advanced; merge it on work/, recheck and obtain fresh review'
  git push origin "$tip:refs/heads/main"
fi
git fetch -q origin refs/heads/main:refs/remotes/origin/main
main=$(git rev-parse origin/main)
[[ $(git ls-remote --heads origin refs/heads/main) == "$main"$'\trefs/heads/main' ]] || die 'main moved; rerun cleanup'
git merge-base --is-ancestor "$before" "$main" || die 'previous main not preserved'
git merge-base --is-ancestor "$tip" "$main" || die 'reviewed tip missing from remote main'
if git show-ref --verify --quiet refs/heads/main; then
  git merge-base --is-ancestor refs/heads/main "$main" || die 'local main diverged; branches retained'
fi
# spec: collab-linked-01
owner=$(git for-each-ref --format='%(worktreepath)' refs/heads/main)
if [[ $current != main && -n $owner ]]; then
  printf 'Local main belongs to another worktree; fast-forward it there when clean.\n'
else
  git switch main
  git merge --ff-only "$main"
fi
if [[ -n $remote || -n $local_tip ]]; then
  bash -s -- "$branch" "$tip" --finish-landed <&"$retire_fd"
fi
remaining=$(git ls-remote --heads origin "$ref") || die 'remote cleanup could not be verified'
[[ -z $remaining ]] || die 'remote branch still present'
printf 'Landed %s on origin/main %s; retired %s\n' "$tip" "$main" "$branch"

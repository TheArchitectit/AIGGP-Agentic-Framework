# Successor task: refresh protected promotion-path readback

**Role:** one low-cost evidence investigator. **Framework starting source:**
`origin/main` at `d1f7d17a4272f281d06cc855a4a88caa714e7ea6` (tree
`7536b9e55410947342252ec37149436caa86f672`; re-read both at pickup). Budget
about 30–45 minutes of agent compute, not owner time or a product SLA. This is
a read-only GitHub metadata check. Do not dispatch workflows, create or merge
PRs, modify branch protection, publish checks, deploy, or impersonate an
approver.

As of 2026-12-05, the owning `origin` remote is the AIGGP repository and its
`codex/reference-promotion` branch existed at
`e4c6f33647d54d6c7925eb898f20c6b1bcf3395f`. This is only a starting
observation; the successor must re-read the remote ref and must not assume the
branch is unchanged.

## One task

Refresh the current state of the existing synthetic protected consumer
promotion path (`codex/reference-promotion`) and its exact-head required check
results. Write a compact, redacted, revision-bound readback receipt and update
the consumer lab handoff with the receipt link. This is a new observation of
the enforcement path; it is not a rerun of the prior 11-test/8-subtest local
fixture and it does not claim an artifact approval or deployment readback.

## Read first

- [Repository instructions](../../AGENTS.md), especially mandatory pre-work,
  gate honesty, and the OpenSpec index rules.
- [Consumer delivery tasks](../../openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/tasks.md),
  especially the still-open authority connection in 2.2 and adopting-target
  readback in 4.1.
- [Hosted consumer pilot](../../openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/hosted-pilot.md),
  [prior protected-branch receipt](../../openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/receipts/protected-branch.json),
  and [current lab handoff](../../openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/lab-handoff.md).
- The existing synthetic promotion/readback rehearsal is already recorded in
  [the 2026-12-05 receipt](../../openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/receipts/current-source-replay-2026-12-05.json).
  It verifies fixture controls; do not replay it as the new deliverable.

## Steps and commands

1. Start in a clean isolated worktree at fetched `origin/main`. If the shared
   checkout has edits or is on another revision, create/use a separate
   worktree; do not reset or overwrite it. Record framework source SHA/tree:

   ```sh
   git fetch origin main
   git status --short
   SOURCE_SHA="$(git rev-parse HEAD)"
   SOURCE_TREE="$(git rev-parse HEAD^{tree})"
   test "$SOURCE_SHA" = "$(git rev-parse origin/main)"
   printf 'framework_source=%s tree=%s\n' "$SOURCE_SHA" "$SOURCE_TREE"
   ```

2. Check the synthetic promotion branch's current commit and protection using
   GET requests only. The slash in the branch name is URL-encoded:

   ```sh
   git remote get-url origin
   git ls-remote origin refs/heads/codex/reference-promotion
   gh auth status
   gh api 'repos/TheArchitectit/AIGGP-Agentic-Framework/branches/codex%2Freference-promotion' \
     --jq '{name, commit: .commit.sha, protected}'
   gh api 'repos/TheArchitectit/AIGGP-Agentic-Framework/branches/codex%2Freference-promotion/protection' \
     --jq '{enforce_admins: .enforce_admins.enabled, required_status_checks: .required_status_checks.contexts}'
   ```

   Capture the branch head as `PROMOTION_SHA`. `origin` must resolve to
   `TheArchitectit/AIGGP-Agentic-Framework`. If the branch is missing, use
   only the same owning remote to check whether a current PR still identifies
   the reference branch:

   ```sh
   gh pr list -R TheArchitectit/AIGGP-Agentic-Framework \
     --head codex/reference-promotion --state all \
     --json number,state,headRefName,headRefOid,baseRefName,url
   ```

   Report the branch as absent and current protection as `NOT_RUN`; do not
   substitute `main`, invent a new protected branch, or use a different repo.
   Route any replacement-path choice to the AIGGP repository admin / consumer
   release owner. If protection is unavailable, record `NOT_RUN` and the exact
   HTTP/auth status. Do not infer current protection from the historical JSON
   receipt.

3. Read checks for that exact branch head (not for framework `SOURCE_SHA`):

   ```sh
   gh api "repos/TheArchitectit/AIGGP-Agentic-Framework/commits/$PROMOTION_SHA/check-runs" \
     --jq '{total_count, check_runs: [.check_runs[] | {name, head_sha, status, conclusion, app_id: .app.id}]}'
   ```

   Compare required check names to completed check runs whose `head_sha` is
   exactly `PROMOTION_SHA`. Report missing, in-progress, failed, or different-
   head checks separately. Do not query users, private keys, secrets, or
   endpoint configuration and do not print authentication headers.

4. Write a redacted receipt at
   `openspec/changes/archive/2026-12-10-qualify-consumer-delivery-evidence/receipts/protected-reference-consumer-readback-<YYYY-MM-DD>.json`.
   Include framework SHA/tree, promotion branch name/head SHA, protection
   boolean and required check names (or `NOT_RUN` reason), exact-head check
   summary, collection time, commands, tool version, and evidence limits.
   Append a short dated section to `lab-handoff.md` linking it. Preserve the
   previous protected-branch receipt unchanged.

## Acceptance and boundaries

- `PASS` for this task only means the read-only branch/protection/check
  snapshot is complete and all required checks are successful on the exact
  promotion branch head. Missing access, branch, rule, or checks is `NOT_RUN`
  or `FAIL` as observed; never turn an API error into a green result.
- Compare the new observation to the prior receipt and explain whether it is
  unchanged, superseded, or unavailable. Do not claim the historical PR #65
  receipt proves current branch state.
- Keep raw command output out of the receipt. Record only safe fields projected
  by `--jq`, exit/HTTP status, and sanitized errors. Do not capture request or
  response headers, authentication state blobs, token values, authorization
  headers, personal account names, or private actor/bypass identities. The
  `gh auth status` output is for local operator confirmation only; record only
  whether authentication was available and its exit status.
- This snapshot can establish only GitHub protection configuration and check
  status for the synthetic promotion path. It does not identify a consumer-
  approved signer, record an authorized decision for a selected artifact
  digest, verify detached deployment approval, read back an adopting target,
  or constitute adopter/customer acceptance. Tasks 2.2 and 4.1 remain open
  until their distinct owner evidence exists.
- No customer, personal, or operationally sensitive content is needed. No
  paid provider or external spend is involved. This task does not start or
  consume the separately approved Codex lab session.

## Return payload

Send the lead the exact framework SHA/tree and promotion branch SHA; GET
commands, tool version, statuses, required check comparison, receipt path and
redaction check; changed paths; and the exact remaining release-owner and
deployment-owner inputs. Request independent read-only review. Do not commit or
push unless a later explicit task assigns that role.

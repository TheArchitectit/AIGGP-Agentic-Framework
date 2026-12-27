# Design

## Decisions
1. **The list is data the organization owns.** This repository ships no
   organization's values, only placeholders.
2. **A separate script, not pattern rules.** `pattern-rules.json` is public,
   shared and line-regex only. It cannot hold a private list or a CIDR.
3. **Same shape as the secret gate.** One copyable stdlib script, an explicit
   scope, exit 0 reserved for a scan that ran and found nothing.
4. **Regex rules carry examples.** Compiling is not enough; each pattern must
   match an example or the list is rejected.
5. **Public repositories keep the list outside the tree.** CI passes it from a
   secret, and `--external-only` refuses an in-tree copy.
6. **Values are never printed.** CI logs of a public repository are public.

## Limits
CI reports after a push; only local hooks act before it. Hosted pull request
refs, forks, logs and issue text are not scanned. Encoded or compressed content
is not decoded.

## In the uniform suite
None. The gate is in `.guardrails/openspec-gate-suite.json`. A repository
without a list reports NOT_RUN there (`topology-suite-01`), so it did not need
to wait for every consumer to carry one.

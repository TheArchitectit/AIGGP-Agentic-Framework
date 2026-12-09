# Allow-mark convention

One inline exemption syntax is shared by the agent-guardrails-template scanner
(`scripts/guardrails-scan.mjs`) and the AIGGP framework scanners
(`line_has_allow` in `scripts/gate_common.py`). Digest item NEXT-724.

## Anchor

A line is exempt from one rule when that same line contains:

    guardrails-allow <RULE_ID>: <reason>

- `<RULE_ID>` is the exact rule or failure id (for example `FAIL-e912933d`).
  Matching is per id, so an allow for one id never silences another.
- The mark goes in a comment on the offending line itself. A mark on a
  neighbouring line does not count.
- The regex both implementations use is
  `guardrails-allow\s+<RULE_ID>\s*:\s*\S`.

## Justification

The reason after the colon is required and must say why this line is safe, not
restate the rule. A colon with nothing after it is not an exemption.

## Audit rule

- Every mark is reviewable in one search: `git grep -n "guardrails-allow"`.
- A reviewer rejects a mark whose reason is generic ("false positive", "ok").
- A mark for an id the scanner no longer defines is stale and should be removed.

Current state: the stale-mark and generic-reason checks are review rules, not
automated gates. Only the anchor and the non-empty reason are enforced by the
scanners.

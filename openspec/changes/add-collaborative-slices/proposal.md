# Collaborative slices

## Why
Concurrent writers — human or agent — had no protocol for sharing one OpenSpec
package without sharing a checkout. Whoever edited first owned the file by
accident, claim state lived in chat, and a completed revision could not be
submitted for independent review. The framework's majority users are AI
agents, so the coordination surface has to be machine-readable first and must
trace delegated child work as its own record.

## What Changes
- Add the `devgate.collaboration/v1` manifest contract and
  `scripts/collaborative_slices_setup.py` / `collaborative_slices_render.py`,
  which publish explicit parent/partition scopes as `openspec/slices/`
  metadata. Independence is declared, never inferred from headings, marker
  order or checkbox state.
- Add the append-only Git coordination protocol: `slice_ledger.py` (v1 parent
  lifecycle), `slice_partitions.py` (v2 partition lifecycle), the claim-scope
  binding store, the replay/adversarial checker and the board/status views.
- Add the human/agent front controller `collaboration.py`: JSON results by
  default, `--human` boards, checkout/check-in/status/accept/release, and
  separate `session-*` (`agent-*`) commands for child-agent work sessions.
- Add `docs/COLLABORATIVE_SLICES.md`, a template manifest and demo scopes,
  and behavioral suites for the protocol, the setup builder and a complete
  two-writer workflow including child sessions and parent integration.

## Capabilities
### New Capabilities
- `collaborative-slices`: declared-scope concurrent partition claims,
  exact-revision check-in and independent review, append-only protected
  ledger events, and separate agent/subagent work-session tracing.
### Modified Capabilities
None.

## Impact
Consumers opt in per repository: install DevGate under `.devgate`, publish a
manifest's generated metadata, run the one explicit ledger initialization and
protect the `slice-ledger` branch. The tooling coordinates and audits work; it
does not execute manifests, spawn or stop LLMs/agents, or control hardware.
Claims are not device/model/driver authorization, and audit labels are not
cryptographic identity.

## Suite membership
No new uniform gate suite row. The feature is coordination tooling, not a
scan gate; its own checks are `slice_ledger.py check` and
`slice_partitions.py check` at the actual revision.

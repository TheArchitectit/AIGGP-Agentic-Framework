# Qualify monitor credential lifetime handling

## Why

The existing hub monitor has a GitHub API evidence channel that may outlive a
short-lived installation credential. This change records the owner-side
consumer contract: expiry-aware reads, bounded degraded reuse, and refusal to
authenticate after expiry or with unknown metadata.

## Scope

This change adds `mon-auth-renewal-01` for the producer and
`mon-auth-expiry-01` for the consumer. The producer and consumer lanes are
reviewed separately while sharing the existing monitor token-file interface;
the existing channel and secret-storage contracts remain unchanged.

Private consumer row identifiers and private infrastructure evidence are not
reproduced. Public evidence must be synthetic, secret-free, and tied to the
exact candidate source revision.

## Acceptance boundary

An independent reviewer must inspect both lanes and re-run controls for fresh
expiry, readable expiry at/after expiry, unreadable reads before and after
cached expiry, malformed metadata, per-attempt refusal, same-mint successor
validation, atomic replacement, metadata preservation, 30-minute cadence,
static-environment compatibility, and diagnostic secret exclusion. These
controls do not prove a deployed daemon, live soak, rollout, release, or
external consumer adoption.

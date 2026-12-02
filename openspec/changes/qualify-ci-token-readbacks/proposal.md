# Qualify CI token selection readbacks

## Purpose

Make the four owner workflows report credential mode, tier, and deliberate or
fallback selection before API work. The App path remains T1 installation scope;
the workflow-token path remains T2 repository-only access and never claims
fleet reach. This change removes unsupported fixed quota text without adding a
network call or changing credential selection.

## Scope

The existing resolver blocks in `ci.yml`, `spec-fleet.yml`, `release.yml`, and
`secret-fleet.yml` gain canonical readback lines. Synthetic tests execute those
real shell blocks with fake credentials and no network. `secret-fleet.yml`
retains its legacy `default-only` mode name.

## Non-goals

No credential enrollment, live fallback experiment, fleet sweep, release, or
claim about a universal quota.

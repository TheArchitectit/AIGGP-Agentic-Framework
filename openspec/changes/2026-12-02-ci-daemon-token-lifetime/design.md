# Design

The existing `GitHubClient` remains the consumer seam. A token file is parsed
as a small environment-shaped input containing an opaque token and trusted
expiry metadata. The client stores expiry separately, reports healthy versus
degraded state, and refuses authenticated work if metadata is absent/invalid
or the cached token has expired.

Before expiry, a read failure may retain the last known-good token only with a
visible degraded state. Diagnostics are secret-free. The producer lane owns
successor minting and file replacement: it must validate expiry from the same
mint result, preserve required metadata, and replace the complete mode-600
file atomically. Static environment-token callers remain compatible when no
daemon file is configured.

While active, this delta is authoritative for the two existing capabilities;
publication or archival requires the implementation and independent review
gates described in the sprint plan.

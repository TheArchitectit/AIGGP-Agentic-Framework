# Verdict lifecycle

Use mktemp under RUNNER_TEMP rather than an expression at job scope. One file per invocation prevents stale results on persistent workers. The final monitor always runs and checks all preceding reports. A nonempty log with no skips yields explicit NOT_RUN, not an evaluated skip check. A missing/empty log or ownerless skip blocks. Retain existing failure handling and runner labels.

Use strict parsing only for CI verdict files. Validate each physical row against the reporter format, allow multiword gate names and reject malformed rows with their line number rather than printing raw data. The default mixed TSV/text reader retains its existing CLI contract. Rebuild the shipped script inventory; in OpenAgent this includes the prior vendor refresh.

Use only the existing repository/path/line/SHA-256 exception format on one historical example and four fixture inputs. No glob or file exemptions. Mutating one byte must fail. The fixture still executes the live detector with no repository exemptions.

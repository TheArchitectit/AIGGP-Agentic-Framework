# Tasks

- [ ] 1. Inventory the candidate/deferred/changes partition invariants that the existing controls (membership/counting) do not assert; name each corruption class (duplicates within a list, cross-list leakage, ordering/counting mismatches).
- [ ] 2. For each named class, add a behavioral negative control that fails on the corruption and passes on the clean model; record red-first evidence for any fix the tests force.
- [ ] 3. Decide the normative wording: if `fleet-manager-reconciliation`'s requirement text must name the partition invariants, draft the delta; otherwise record the decision and why the current text suffices.
- [ ] 4. Close only what named tests demonstrate; list every unclosed class as an explicit residual. No aggregate score is closure.

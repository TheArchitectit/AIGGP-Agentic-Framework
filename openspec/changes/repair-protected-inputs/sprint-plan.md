# Sprint plan: Repair protected inputs

1. Writer: trace the evaluator imports and prepare a bounded image context. Run `python3 -m unittest discover -s tests -p 'test_protected_store_smoke.py' -v` using disposable inputs only.
2. Independent auditor: repeat the CLI checks, verify no copied policy grants or host mounts, and require the authorized rootless CI lane to demonstrate strict rejection, visible exact advisory, revocation and malformed trust input rejection. Do not run inner mode on the host.
3. Accountable release lead: reconcile findings, refresh generated records, confirm the actual CI revision and decide integration. If isolation or reporting fails, hold the change rather than weaken checks. This sprint does not authorize operational reviews.

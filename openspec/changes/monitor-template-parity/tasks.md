## 1. Implementation

- [x] 1.1 Reproduce the three inherited template failures and resolve immutable action versions.
- [x] 1.2 Add the pinned monitor mirror and safe report and policy handling.
- [x] 1.3 Extend both exact inventories and run the real monitor through both shell blocks.

## 2. Qualification and integration

- [ ] 2.1 Independent auditor: inspect action pins and job inputs and rerun `python3 -m pytest -q tests/test_gitlab_forge_support.py tests/test_gitlab_template_bootstrap.py tests/test_template_supply_chain.py tests/test_not_run_monitor.py`.
- [ ] 2.2 Lead: reconcile findings, record the fix with its commit, regenerate shared artifacts, run strict validation and review the integrated gates before archive.

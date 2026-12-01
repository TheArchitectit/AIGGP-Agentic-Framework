# DG-02 batch 015 review

**DG02-U-161 through DG02-U-164 remain UNPROVEN.** This bounded review covers
the four `fleet-manager-signed-state` requirements from the exact reviewed
head `e29bbe238cb2505a48bbb8fb3e02a61645182ee8`. The implementation and its
tests were introduced together by historical commit
`7d11f080565f58842253eacc50f3842a19782036`; the source range used here is
`8d73fcbd74290d9ffb013f2387ab084d4be92360..7d11f080565f58842253eacc50f3842a19782036`.
The predecessor batch-014 seal is retained as the immutable chain anchor.

The historical and reviewed trees each pass the signed-state and two-host
test files (54 tests per tree). The named selectors include positive and
negative audience, canonical-body, signature, freshness, replay, refusal,
and two-host controls. This is implementation/test evidence only: no
requirement-specific accepted bundle or lifecycle transition is present, so
all four rows remain `UNPROVEN`.

## Verification

```text
python3 -m pytest fleet-manager/tests/test_state_v1.py fleet-manager/tests/test_two_hosts_v1.py -q
historical 7d11f080565f58842253eacc50f3842a19782036: 54 passed
reviewed e29bbe238cb2505a48bbb8fb3e02a61645182ee8: 54 passed

python3 scripts/evidence-validate.py openspec/changes/dg-02-evidence-ledger-reconciliation/batches/batch-015/evidence --expected sha256:9b360180ff6452eadec7e87f1e1fa365f6da8c86dcc723ee053f0d36e50712c2
```

The raw batch-manifest SHA-256 is
`b06b48f2d2e19bc23f0f64a0dde08046da396d4b9a16ffdc2fd38c9bb7a08089`.

No historical ledger promotion or production interaction is proposed.

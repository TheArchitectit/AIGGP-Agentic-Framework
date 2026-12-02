# Evidence — CI token selection readbacks

`python3 -m pytest -q tests/test_auth_selection_readback.py` executes the real
resolver shell block from each of the four workflows twice: synthetic App and
empty-App fallback. It asserts both selected token and mode in
`GITHUB_OUTPUT`, absence of credential bytes from the readback, isolated
configuration, preserved fail-closed checks, and removal of fixed quota
claims. The three token-output sites expose only the selected synthetic token;
secret-fleet exposes only `token_mode` and writes its exact dummy credential
only to the temporary HOME credentials file with mode `0600`. It also executes
the five always-run auth guards (spec drift, spec
verdict, secret drift, report commit, and secret verdict) with missing and
mode-only credentials, plus the real T2 fleet refusal/alert path.

No live GitHub API, fallback experiment, fleet dispatch, runner execution,
credential mint, release, or consumer readback was performed: `NOT_RUN`.

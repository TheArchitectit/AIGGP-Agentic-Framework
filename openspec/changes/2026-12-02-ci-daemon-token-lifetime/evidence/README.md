# Source qualification

The independent auditor approved implementation tree
`0966626fc7a15e9048128a039a2a3a92d1e3dd18`. It is the tree of
[the owner implementation commit](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/commit/aec5b6c5df0adc3d8ea23372dd3ec464bab576fc).
The base is `89fcd0112e2193b15ebfc9fadb34727bd484e372`.

| Local check | Observed result |
|---|---|
| Python 3.12 focused tests | 47 passed across `test_hub_token_refresh.py`, `test_hub_token_lifetime.py`, `test_hub_auth_integration.py` and `test_hub_monitor.py`. |
| Producer and reader together | A synthetic mint replaced a mode-0600 file. An open reader retained the old complete file, and the next read sent the successor. Failure cases retained the prior inode and enrollment fields. |
| Request-time expiry | A missing or malformed source produced zero authenticated requests. A known token could be reused after a read failure only until expiry. Requests including retries and issue writes observed the cutoff. |
| Normal hub entry | A synthetic enrolled runner exercised the real polling and notification paths. Local checks continued through unavailable authentication. Health and alert evidence excluded fixture credentials. |
| OpenSpec | 99/99 strict items passed. Traceability covered 281/329 requirements and the generated index matched. |
| Distribution | 167 script checksums verified. The schema check skipped because the repository has no configured database adapter. |

Reproduce the focused suite from the repository root:

```sh
python3 -m pytest -q tests/test_hub_token_refresh.py tests/test_hub_token_lifetime.py tests/test_hub_auth_integration.py tests/test_hub_monitor.py
```

The terminal owner CI record belongs to the exact candidate that contains
this source. Use its native jobs and matching App receipts for runner and
checkout verification. Host installation and live renewal require an
operator-owned acceptance record.

The first [native suite](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/actions/runs/46988752284/job/143849627634)
at `9db1685978444757784cde424c3df2a46707905a` recorded 2 failures,
2,280 passes, 10 skips and 221 passing subtests. Two hub entry tests failed
before the hub started because the isolated child could not load the Linux
interpreter's shared library. The [fixture correction](https://github.com/TheArchitectit/AIGGP-Agentic-Framework/commit/d9667ea686aa8f28eb9a791518801897ac140d63)
supplies the selected interpreter's own library directory. A relocated
interpreter control reproduced both failures on the original fixture and
passed both cases on corrected tree `691b58626250a0433590b17ecf33f4c88a11196d`.

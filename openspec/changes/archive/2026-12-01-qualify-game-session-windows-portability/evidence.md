# Cross-platform qualification

On December 1, 2026, two independent Windows runs exercised the game-session,
scene-inventory and spec-gap suites, once with Python UTF-8 mode enabled and
once with it disabled. Each returned 87 passes and one platform-specific skip.
The Bash and OpenCode carriers ran the real session program with a Python
executable installed under a directory containing spaces. The tests verified
the work-session result, refusal exit and number of appended session records.

The inventory scanner rejects a declared root outside the checkout under
both supported path grammars. The combined suite covers that diagnostic and
the exact slash-separated evidence emitted by the scanner. Caller-supplied
advisory evidence remains opaque text.

Run from the repository root:

```sh
python -m pytest -q tests/test_game_session_start.py tests/test_scene_inventory.py tests/test_spec_gap_scan.py
```

The skipped Windows test requires a filesystem that permits a literal backslash
in a filename. Its acceptance is recorded in the [Linux scene receipt](../2026-12-01-qualify-zig-portable-paths/evidence.md).

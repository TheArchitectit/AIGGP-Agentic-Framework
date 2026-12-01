# Linux scene-inventory acceptance

On December 1, 2026, the lead reviewer independently ran the 21 scene-inventory
tests on the local Linux engine with CPython 3.12. All 21 ran and passed,
including `TestZigUiInventoryBehavior.test_linux_literal_backslash_is_preserved_in_report_path`.
The checkout was read-only. The non-root process had a temporary Linux
filesystem for fixture data and no network access.

| Input | Git object or image digest |
| --- | --- |
| `scripts/scene_inventory.py` | `5f6a687326a3290749727b4736b00cca92f5885a` |
| `tests/test_scene_inventory.py` | `95c5267816b9d3b8f382e4209732073f2f2b1bf1` |
| Local `python:3.12-slim` image ID | `sha256:191083cdf6c7bda8c76158983163ead5d5cf7b77cf3033e805bb0f5296f51b4b` |

Run from the project root:

```sh
python -m unittest discover -s tests -p test_scene_inventory.py -v
```

The reviewed files have the same Git object IDs in the combined Windows
qualification. That run accounts for the host-specific skip in its [receipt](../2026-12-01-qualify-game-session-windows-portability/evidence.md).

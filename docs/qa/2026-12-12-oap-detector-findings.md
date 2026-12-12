# OAP detector findings (2026-12-12, Stream C) — reported, not fixed

> Filed by the openagentplatform writer session while vendoring the gate
> suite and backfilling proof there. Both are **hub-detector items**: the fix
> belongs in `scripts/`, and neither was patched from the consumer repo.

## 1. `STATUS_LINE` is case-sensitive, so an all-caps status is invisible

`scripts/spec_state_gate.py`:

```python
STATUS_LINE = re.compile(r"^[>\s]*\**Status:\**\s*(.+?)\s*$", re.M)
```

`Status:` matches `Status:`, `**Status:**` and `> **Status:**` — but **not**
`**STATUS: COMPLETE**`, the shape 20 of openagentplatform's 79 published
specs use. Repro (from the hub checkout):

```bash
cd /mnt/data/git/openagentplatform
python3 - <<'PY'
import sys; sys.path[:0] = ["/mnt/data/git/AIGGP-Agentic-Framework/scripts",
                            "/mnt/data/git/AIGGP-Agentic-Framework/scripts/lib"]
import spec_state_gate as g
from pathlib import Path
text = Path("openspec/specs/endpoint-agent/spec.md").read_text()
print(g.spec_states(text))          # -> only requirement cells; no 'spec-status'
PY
```

`endpoint-agent/spec.md` line 4 is `> **STATUS: COMPLETE**`; the parser returns
`{ENDPOINT-AGENT-07: EXERCISED, ...}` with **no** `spec-status` entry. The same
file with `**Status:**` parses fine (`active-security` demonstrates it).

**Consequence:** a status transition written in the all-caps shape produces no
signature, so the gate never demands the `spec-status` ledger row that
procedure Sec. 3 requires — the status can change with no row and no
reconciliation, silently. That is the vacuous-green class the gate exists to
close.

**Suggested detector fix (not applied here):** `re.IGNORECASE` on
`STATUS_LINE`, plus a negative-control fixture for the all-caps shape.

## 2. The 500-character requirement advisory counts the `<!-- id: -->` marker

Under the fleet pin (`@fission-ai/openspec@1.14.3`), `validate --all --strict`
reports, for openagentplatform:

```
Totals: 63 passed, 22 failed (85 items)
36 [WARNING] requirements[N]: Requirement text is very long (>500 characters)
```

`--strict` promotes the advisory to a failure, so 22 of 79 specs fail. The
CLI's requirement `text` **starts at the id marker** (that is also what
`spec_id_inventory.cli_identity` relies on), so the ~30-character marker line
is counted as requirement prose.

Measured over all 1,288 requirements of the openagentplatform tree:

| count | |
| ---: | --- |
| requirements | 1,288 |
| `text` longer than 500 | 36 |
| **of those, 500 or shorter once the id line is excluded** | **36** |

That is: **every** over-500 warning in that repo is caused only by the marker
line; not one requirement is over the limit on its own prose. Repro:

```bash
cd /mnt/data/git/openagentplatform
python3 - <<'PY'
import json, re, subprocess
specs = json.loads(subprocess.run(["openspec","list","--specs","--json"],
                                  capture_output=True,text=True).stdout)["specs"]
over = tipped = total = 0
for s in specs:
    d = json.loads(subprocess.run(["openspec","show",s["id"],"--type","spec","--json"],
                                  capture_output=True,text=True).stdout)
    for r in d["requirements"]:
        t = r.get("text") or ""
        m = re.match(r"^<!--\s*id:\s*.+?-->\n?", t)
        core = t[m.end():] if m else t
        total += 1
        if len(t) > 500:
            over += 1
            tipped += len(core) <= 500
print(total, over, tipped)   # 1288 36 36
PY
```

**Consequence:** a repo that adopted the hub's marker convention is pushed
over the advisory by the convention itself, and a strict run reads red for a
format choice the hub mandates.

**Suggested detector fix (not applied here):** exclude a leading id-marker
line (and only that line) from the length the advisory measures; a negative
control with a 480-character requirement plus a marker should pass.

## How this was handled downstream (no gate weakened)

- The gate suite is wired in `openagentplatform/.github/workflows/
  aiggp-openspec-gates.yml` with the **pinned 1.14.3 CLI**, so
  `openspec-validate` is red on that repo until item 2 is fixed hub-side or
  the prose is re-cut. Nothing was pinned back to an older CLI to manufacture
  a green.
- `spec_state_gate.py --repo .` reads OK on openagentplatform because the
  ranges it reconciles carry no status transitions; item 1 would hide one if
  it landed in the all-caps shape.

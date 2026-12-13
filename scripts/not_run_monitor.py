#!/usr/bin/env python3
"""not_run_monitor.py — NOT_RUN is a verdict with an obligation.

Every repo in the fleet may report `NOT_RUN`, but a NOT_RUN row is only honest
when it names the blocker. This reads the fleet TSV (or gate-report lines) and
fails owned-but-anonymous skips:

    name<TAB>NOT_RUN|SKIP<TAB>exit<TAB>reason

Rules (not-run-01..03):

* a NOT_RUN/SKIP row with an empty reason is a silent drop -> FAIL;
* with --require-owner, the reason must contain `owner:` (or `@name`);
* with --require-expiry, the reason must contain `expires:` (or a date);
* zero evaluated rows is NOT_RUN (exit 3), never green.

Usage:
  python3 scripts/not_run_monitor.py --report gate-fleet.tsv
  python3 scripts/not_run_monitor.py --report gate-fleet.tsv --require-owner --require-expiry
  python3 scripts/not_run_monitor.py --report gate-fleet.tsv --json out.json

Exit: 0 every NOT_RUN has a reason (and owner/expiry if required),
      1 an anonymous/expired NOT_RUN, 2 usage, 3 nothing evaluated.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RESULTS = {"NOT_RUN", "SKIP"}
OWNER = re.compile(r"(\bowner:\s*\S+|@[A-Za-z0-9_.-]+)", re.I)
EXPIRY = re.compile(r"(\bexpires?:\s*\S+|\b20\d\d-\d\d-\d\d\b)", re.I)
GATE_LINE = re.compile(r"^gate-report:\s*(\S+)\s+(NOT_RUN|SKIP)\b\s*[—-]?\s*(.*)$", re.I)


def rows(path: Path) -> list[dict]:
    out: list[dict] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1].upper() in RESULTS:
            out.append({"name": parts[0], "result": parts[1].upper(),
                        "exit": parts[2] if len(parts) > 2 else "",
                        "reason": "\t".join(parts[3:]).strip()})
            continue
        m = GATE_LINE.match(line)
        if m:
            out.append({"name": m.group(1), "result": m.group(2).upper(),
                        "exit": "", "reason": m.group(3).strip()})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--require-owner", action="store_true")
    ap.add_argument("--require-expiry", action="store_true")
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()

    if not args.report.is_file():
        print(f"not-run: no report at {args.report}", file=sys.stderr)
        return 2
    skips = rows(args.report)
    if not skips:
        print("not-run: zero NOT_RUN/SKIP rows — nothing evaluated", file=sys.stderr)
        return 3

    bad: list[dict] = []
    for row in skips:
        problem = None
        if not row["reason"]:
            problem = "no reason"
        elif args.require_owner and not OWNER.search(row["reason"]):
            problem = "no owner"
        elif args.require_expiry and not EXPIRY.search(row["reason"]):
            problem = "no expiry"
        row["problem"] = problem
        if problem:
            bad.append(row)

    report = {"checked": len(skips), "violations": len(bad), "rows": skips}
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for row in skips:
        state = "FAIL" if row["problem"] else "OK  "
        print(f"{state} {row['name']}: {row['reason'] or '<anonymous>'}"
              f"{' — ' + row['problem'] if row['problem'] else ''}")
    print(f"not-run: {len(skips) - len(bad)}/{len(skips)} NOT_RUN rows carry the required reason")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

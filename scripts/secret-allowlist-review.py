#!/usr/bin/env python3
"""Report secret-scan allowlist entries that are past their review window.

NEXT-744: every .guardrails/secret-allowlist.json entry needs a verification
date and a reason, and something must say when an entry has outlived its
review. The reason is already required by scripts/secret-scan.sh. This script
supplies the date check and the overdue report.

An entry's verification date is its optional "reviewed" field (YYYY-MM-DD) or,
when that is absent, the leading YYYY-MM-DD of "recorded". An entry with
neither is a configuration error (exit 2): a suppression nobody can date is a
suppression nobody will review.

Exit codes: 0 every entry is inside the window (or overdue entries exist and
--fail-on-overdue was not given), 1 overdue entries with --fail-on-overdue,
2 malformed allowlist or an undatable entry.

Reports by rule, path and index only, never by value.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

DEFAULT_ALLOWLIST = ".guardrails/secret-allowlist.json"
DEFAULT_WINDOW_DAYS = 90
ISO = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def entry_date(entry):
    for field in ("reviewed", "recorded"):
        m = ISO.match(str(entry.get(field, "")).strip())
        if m:
            try:
                return datetime.date.fromisoformat(m.group(1))
            except ValueError:
                return None
    return None


def review(entries, today, window_days):
    overdue, undatable = [], []
    for i, e in enumerate(entries):
        d = entry_date(e)
        label = f"entry {i}: rule={e.get('rule')} path={e.get('source_path', e.get('path'))}"
        if d is None:
            undatable.append(label)
        elif (today - d).days > window_days:
            overdue.append((label, d, (today - d).days))
    return overdue, undatable


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--allowlist", default=DEFAULT_ALLOWLIST)
    ap.add_argument("--window-days", type=int, default=DEFAULT_WINDOW_DAYS)
    ap.add_argument("--today", help="ISO date override for tests")
    ap.add_argument("--fail-on-overdue", action="store_true")
    a = ap.parse_args(argv)
    try:
        data = json.loads(Path(a.allowlist).read_text())
        entries = data["entries"]
        if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
            raise ValueError("entries must be a list of objects")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"[allowlist-review] cannot read allowlist: {exc}", file=sys.stderr)
        return 2
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    overdue, undatable = review(entries, today, a.window_days)
    for label in undatable:
        print(f"[allowlist-review] UNDATABLE {label}: needs a 'reviewed' or dated 'recorded' field", file=sys.stderr)
    for label, d, age in overdue:
        print(f"[allowlist-review] OVERDUE {label}: last verified {d} ({age} days, window {a.window_days})")
    print(f"[allowlist-review] {len(entries)} entries, {len(overdue)} overdue, {len(undatable)} undatable")
    if undatable:
        return 2
    if overdue and a.fail_on_overdue:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

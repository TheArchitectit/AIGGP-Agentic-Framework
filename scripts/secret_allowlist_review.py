#!/usr/bin/env python3
# spec: allowlist-review-01
"""secret_allowlist_review.py — the secret-allowlist review
(secret-allowlist-review / allowlist-review-01).

Make a suppression in .guardrails/secret-allowlist.json visible when it has
not been verified recently:

- Each entry carries a verification date, taken from `reviewed` or from the
  leading ISO date of `recorded`.
- Entries older than the review window are reported — by rule, path, and
  index, NEVER a value (the entry's matched content is not the report's
  business).
- Exit contract: 2 on an undatable entry (no reviewed date and no dated
  recorded field); 1 on an overdue entry under --fail-on-overdue; 0
  otherwise (the report prints either way).
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
DEFAULT_WINDOW_DAYS = 180
EXIT_OK = 0
EXIT_OVERDUE = 1
EXIT_USAGE = 2


def entry_date(entry: dict) -> str | None:
    """The entry's verification date: `reviewed`, else the leading ISO date
    of `recorded`. None when undatable."""
    reviewed = entry.get("reviewed")
    if isinstance(reviewed, str):
        m = ISO_DATE.search(reviewed)
        if m:
            return m.group(0)
    recorded = entry.get("recorded")
    if isinstance(recorded, str):
        m = ISO_DATE.search(recorded)
        if m:
            return m.group(0)
    return None


def review(entries: list[dict], window_days: int,
           today: datetime.date | None = None) -> dict:
    """The review: dated entries within the window, overdue entries, and
    undatable entries."""
    today = today or datetime.date.today()
    overdue: list[dict] = []
    undatable: list[dict] = []
    current: list[dict] = []
    for index, entry in enumerate(entries):
        date_str = entry_date(entry)
        if date_str is None:
            undatable.append({"index": index,
                              "rule": entry.get("rule", "?"),
                              "path": entry.get("source_path", entry.get("path", "?"))})
            continue
        try:
            verified = datetime.date.fromisoformat(date_str)
        except ValueError:
            undatable.append({"index": index,
                              "rule": entry.get("rule", "?"),
                              "path": entry.get("source_path", entry.get("path", "?"))})
            continue
        age = (today - verified).days
        if age > window_days:
            overdue.append({"index": index, "rule": entry.get("rule", "?"),
                            "path": entry.get("source_path", entry.get("path", "?")), "age_days": age,
                            "verified": date_str})
        else:
            current.append(index)
    return {"current": current, "overdue": overdue, "undatable": undatable}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--allowlist",
                    default=".guardrails/secret-allowlist.json")
    ap.add_argument("--window-days", type=int, default=DEFAULT_WINDOW_DAYS)
    ap.add_argument("--fail-on-overdue", action="store_true",
                    help="exit 1 on an overdue entry (the report prints either way)")
    args = ap.parse_args(argv)

    path = Path(args.allowlist)
    if not path.is_file():
        print(f"secret-allowlist-review: FAIL — no allowlist at {path}",
              file=sys.stderr)
        return EXIT_USAGE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        print(f"secret-allowlist-review: FAIL — unparseable allowlist: {e}",
              file=sys.stderr)
        return EXIT_USAGE
    entries = data.get("entries") if isinstance(data, dict) else data
    if not isinstance(entries, list):
        print("secret-allowlist-review: FAIL — entries is not a list",
              file=sys.stderr)
        return EXIT_USAGE

    result = review(entries, args.window_days)
    print(f"secret-allowlist-review: {len(entries)} entries — "
          f"{len(result['current'])} current, {len(result['overdue'])} overdue "
          f"(window {args.window_days}d), {len(result['undatable'])} undatable")
    for e in result["overdue"]:
        print(f"  OVERDUE [{e['index']}] rule={e['rule']} path={e['path']} "
              f"verified={e['verified']} ({e['age_days']}d)")
    for e in result["undatable"]:
        print(f"  UNDATABLE [{e['index']}] rule={e['rule']} path={e['path']}")

    if result["undatable"]:
        print("secret-allowlist-review: an undatable entry is refused "
              "(no reviewed date, no dated recorded field)", file=sys.stderr)
        return EXIT_USAGE
    if result["overdue"] and args.fail_on_overdue:
        return EXIT_OVERDUE
    return EXIT_OK


if __name__ == "__main__":
    import gate_report
    rc = main()
    # The evaluated inputs are the allowlist ENTRIES, never the tree's file
    # count: an empty allowlist is NOT_RUN (exit 3), not a green pass.
    n = 0
    try:
        n = len(json.loads(Path(".guardrails/secret-allowlist.json").read_text())
                .get("entries", []))
    except (OSError, ValueError):
        pass
    sys.exit(gate_report.finish("secret-allowlist-review", rc,
                                standard=[__file__], checked=n))

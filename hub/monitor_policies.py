"""hub.monitor_policies — the queue-drain and drift-scan policy decisions.

The polling loop (hub/monitor.py) transports; this module decides. Split out
because monitor.py sits at the file-size gate's hard limit and because these
decisions are pure enough to pin directly:

  * mon-queue-01: queued runs are matched against REGISTERED runner labels,
    the threshold is per repository (default 30 minutes), and the alert names
    the repo, run, label and age.
  * mon-drift-01: the recency window is ONE SCHEDULED PERIOD plus a grace
    window, per workflow — derived from the workflow file's own cron schedule
    or explicitly configured. An absent or unknown schedule is surfaced as
    `drift_schedule_unknown`; it is never replaced by an invented window.

// spec: mon-queue-01, mon-drift-01
"""

from __future__ import annotations

import base64
import re
from datetime import datetime, timedelta, timezone

# ---------------------------------------------------------------------------
# mon-queue-01: registered-label matching and per-repo thresholds
# ---------------------------------------------------------------------------

CRON_RE = re.compile(r"cron:\s*(?:\"([^\"]+)\"|'([^']+)'|([^#\n]+))")


def queue_threshold_min(config, repo: str) -> float:
    """The repo's own threshold if configured, else the global default."""
    override = getattr(config, "queue_threshold_min_by_repo", None) or {}
    return float(override.get(repo, config.queue_threshold_min))


def registered_labels(runners: list[dict]) -> set:
    """The label set the repo's registered runners actually serve."""
    out: set = set()
    for runner in runners or []:
        for label in runner.get("labels") or []:
            if isinstance(label, str):
                out.add(label)
    return out


def run_job_assignments(client, repo: str, run_id) -> list[dict]:
    """Measured job assignment facts: runner name, status and labels.

    Missing/unreadable jobs return no assignments. In particular, callers may
    not infer a runner from labels alone; several registered runners can share
    the same set.
    """
    if run_id is None:
        return []
    result = client.get_with_backoff(
        f"/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100")
    if result is None:
        return []
    status, body = result
    if status != 200 or not isinstance(body, dict):
        return []
    out = []
    for job in body.get("jobs", []) or []:
        labels = {label for label in (job.get("labels") or []) if isinstance(label, str)}
        runner_name = job.get("runner_name")
        if labels or runner_name:
            out.append({"labels": labels, "runner_name": runner_name,
                        "status": job.get("status"), "conclusion": job.get("conclusion")})
    return out


def queue_stall_detail(age_sec: float, threshold_sec: float, run: dict,
                       matched: set) -> str:
    """The alert detail names run (id + name), label(s) and age — the four
    things mon-queue-01's scenario requires the alert to name."""
    name = run.get("name", "?")
    run_id = run.get("id", "?")
    labels = ", ".join(sorted(matched)) or "?"
    return (f"queued {age_sec / 60:.0f}m (threshold {threshold_sec / 60:.0f}m), "
            f"run: {name} (id {run_id}), label: {labels}")


# ---------------------------------------------------------------------------
# mon-drift-01: per-schedule periods
# ---------------------------------------------------------------------------

_MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
           "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
_DOWS = {"sun": 0, "mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6}


def _parse_field(field: str, low: int, high: int, names: dict) -> set | None:
    """Parse one cron field into its value set (None = unrestricted '*')."""
    field = field.strip().lower()
    if field == "*":
        return None
    values: set = set()
    for part in field.split(","):
        step = 1
        if "/" in part:
            part, _, step_s = part.partition("/")
            try:
                step = int(step_s)
            except ValueError:
                return set()
            if step <= 0:
                return set()
        if part == "*":
            start, end = low, high
        elif "-" in part:
            a, _, b = part.partition("-")
            a, b = names.get(a, a), names.get(b, b)
            try:
                start, end = int(a), int(b)
            except ValueError:
                return set()
        else:
            v = names.get(part, part)
            try:
                start = end = int(v)
            except ValueError:
                return set()
        if start < low or end > high or start > end:
            return set()
        values.update(range(start, end + 1, step))
    return values


def parse_cron(expr: str) -> tuple | None:
    """Parse a standard 5-field cron expression into day/hour/minute sets.

    Returns (months, dom, dow, hours, minutes) where dom/dow may be None
    (unrestricted), or None when the expression is not understood. POSIX day
    semantics: when BOTH dom and dow are restricted, a day matches if either
    matches.
    """
    fields = expr.split()
    if len(fields) != 5:
        return None
    minute, hour, dom, month, dow = fields
    minutes = _parse_field(minute, 0, 59, {})
    hours = _parse_field(hour, 0, 23, {})
    doms = _parse_field(dom, 1, 31, {})
    months = _parse_field(month, 1, 12, _MONTHS)
    # Cron accepts 7 as Sunday as well as 0.
    dows = _parse_field(dow.replace("7", "0"), 0, 6, _DOWS)
    if any(f is not None and not f for f in (minutes, hours, doms, months, dows)):
        return None
    # Unrestricted '*' means every value; expand the small sets here so the
    # occurrence walk below can always use plain membership tests. dom/dow
    # keep their None (unrestricted) markers for the POSIX OR rule.
    return (months or set(range(1, 13)), doms, dows,
            hours or set(range(0, 24)), minutes or set(range(0, 60)))


def schedule_max_gap_seconds(crons: list, now: datetime) -> float | None:
    """The longest silence the schedule itself ever leaves: the maximum gap
    between consecutive scheduled instants, over a 74-day window.

    "One scheduled period" is that gap — the deadline past which a scan is
    genuinely overdue. Using the minimum gap would false-alarm on every
    weekend-shaped schedule (`0 0 * * 1-5`); using an invented constant is
    the defect this replaces.
    """
    parsed = [p for p in (parse_cron(c) for c in crons) if p]
    if not parsed:
        return None
    window_start = (now - timedelta(days=8)).replace(second=0, microsecond=0)
    horizon = now + timedelta(days=66)
    occurrences: list[datetime] = []
    day = window_start.replace(hour=0, minute=0)
    while day <= horizon and len(occurrences) < 20000:
        for months, doms, dows, hours, minutes in parsed:
            if day.month not in months:
                continue
            dom_ok = doms is None or day.day in doms
            # datetime weekday(): Monday=0; cron dow: Sunday=0.
            cron_dow = (day.weekday() + 1) % 7
            dow_ok = dows is None or cron_dow in dows
            if doms is not None and dows is not None:
                day_ok = dom_ok or dow_ok
            else:
                day_ok = dom_ok and dow_ok
            if not day_ok:
                continue
            for hour in sorted(hours):
                for minute in sorted(minutes):
                    occurrences.append(day.replace(hour=hour, minute=minute))
        day += timedelta(days=1)
    occurrences = [o for o in occurrences if o >= window_start]
    if len(occurrences) < 2:
        return None
    occurrences.sort()
    max_gap = 0
    for earlier, later in zip(occurrences, occurrences[1:]):
        gap = (later - earlier).total_seconds()
        if gap > max_gap:
            max_gap = gap
    return max_gap or None


def workflow_crons(client, repo: str, wf: dict) -> list | None:
    """The workflow file's declared cron schedules, or None when the file
    cannot be read. An empty list means the file is readable but declares no
    schedule — an absent schedule, which is not a period of any kind."""
    path = wf.get("path")
    if not isinstance(path, str) or not path:
        return None
    result = client.get_with_backoff(f"/repos/{repo}/contents/{path}")
    if result is None:
        return None
    status, body = result
    if status != 200 or not isinstance(body, dict):
        return None
    if body.get("encoding") == "base64":
        try:
            text = base64.b64decode(body.get("content") or "").decode(
                "utf-8", errors="replace")
        except (ValueError, OSError):
            return None
    else:
        text = str(body.get("content") or "")
    # findall returns the three alternation groups per match; keep the one
    # that matched (double-quoted, single-quoted, or bare-to-end-of-line).
    return [next(g for g in groups if g).strip()
            for groups in CRON_RE.findall(text)]


def resolve_drift_schedule(client, config, repo: str, wf: dict,
                           cache: dict, now: datetime):
    """(period_sec, grace_sec, source, reason) for one drift workflow.

    source is "config" or "workflow-schedule" when a period is established;
    reason names why it is not otherwise. The resolution order is explicit
    per-workflow configuration, then derivation from the workflow's own
    schedule. Nothing else — an unknown schedule yields no period.
    """
    name = wf.get("name", "?")
    periods = getattr(config, "drift_periods_min", None) or {}
    graces = getattr(config, "drift_graces_min", None) or {}
    grace_sec = float(graces.get(name, config.drift_grace_min)) * 60
    if name in periods:
        return float(periods[name]) * 60, grace_sec, "config", ""

    key = (repo, wf.get("path") or wf.get("id") or name)
    if key in cache:
        gap = cache[key]
    else:
        crons = workflow_crons(client, repo, wf)
        if crons is None:
            gap = ("unreadable",)
        elif not crons:
            gap = ("no-schedule",)
        else:
            gap = schedule_max_gap_seconds(crons, now)
            if gap is None:
                gap = ("unparseable",)
        cache[key] = gap
    if isinstance(gap, float):
        return gap, grace_sec, "workflow-schedule", ""
    reasons = {
        "unreadable": "the workflow file could not be read, so its schedule is unknown",
        "no-schedule": "the workflow declares no schedule",
        "unparseable": "the workflow's schedule could not be parsed",
    }
    return None, grace_sec, "", reasons.get(gap[0], "schedule unknown")


# ---------------------------------------------------------------------------
# The two checks, as called by hub/monitor.py
# ---------------------------------------------------------------------------


def queue_drain(client, config, repo: str, runners: list[dict], raise_alert,
                parse_iso) -> None:
    """mon-queue-01: alert when a queued run for a REGISTERED runner label
    ages past the repo's threshold.

    The alert's `runner` field carries the run id (not `run_id` — the runs API
    field is `id`; the wrong key once collapsed every stall into one deduped
    issue) so dedupe keys per run.
    """
    result = client.get_with_backoff(
        f"/repos/{repo}/actions/runs?per_page=50&status=queued")
    if result is None:
        return
    status, body = result
    if status != 200:
        return

    threshold_sec = queue_threshold_min(config, repo) * 60
    registered = registered_labels(runners)
    now = datetime.now(timezone.utc)

    for run in body.get("workflow_runs", []):
        created = parse_iso(run.get("created_at"))
        if created is None:
            continue
        age_sec = (now - created).total_seconds()
        if age_sec < threshold_sec:
            continue
        assignments = run_job_assignments(client, repo, run.get("id"))
        matched = set().union(*(a["labels"] for a in assignments)) & registered if assignments else set()
        if not matched:
            continue
        raise_alert(repo, "queue_stall", str(run.get("id", "?")),
                    detail=queue_stall_detail(age_sec, threshold_sec, run, matched))


# spec: runner-podman-rootless-02
def podman_capability_mismatches(repo: str, runners: list[dict],
                                 assignments: list[dict]) -> list[tuple[str, str]]:
    """Return assigned runner/job pairs where rootless Podman is required but
    the runner has not measured that capability as true. Unknown is not ready.
    """
    by_name = {r.get("name"): r for r in runners if r.get("name")}
    out = []
    for assignment in assignments:
        name = assignment.get("runner_name")
        labels = assignment.get("labels") or set()
        runner = by_name.get(name)
        if (runner is not None and "rootless-podman" in labels
                and runner.get("podman_rootless") is not True):
            state = "unknown" if runner.get("podman_rootless") is None else "false"
            out.append((name, f"job requires rootless-podman but runner capability is {state}"))
    return out


def drift_scan(client, config, repo: str, raise_alert, parse_iso,
               non_passing, cache) -> None:
    """mon-drift-01: alert on a failed scan, or on silence longer than one
    scheduled period plus the grace window — the workflow's OWN schedule."""
    match = config.drift_workflow_match
    result = client.get_with_backoff(
        f"/repos/{repo}/actions/workflows?per_page=100")
    if result is None:
        return
    status, body = result
    if status != 200:
        return

    drift_wf = None
    for wf in body.get("workflows", []):
        if match.lower() in wf.get("name", "").lower():
            drift_wf = wf
            break

    if drift_wf is None:
        # No drift-scan workflow found — alert (mon-drift-01: "no scan has completed").
        raise_alert(repo, "drift_overdue", "?",
                    detail=f"no workflow matching '{match}' found")
        return

    result = client.get_with_backoff(
        f"/repos/{repo}/actions/workflows/{drift_wf['id']}/runs?per_page=1")
    if result is None:
        return
    status, body = result
    if status != 200:
        return

    runs = body.get("workflow_runs", [])
    if not runs:
        raise_alert(repo, "drift_overdue", "?",
                    detail=f"no completed runs for workflow '{drift_wf['name']}'")
        return

    latest = runs[0]
    # Any non-passing conclusion alerts (coh-int-05 fleet half).
    if latest.get("conclusion") in non_passing:
        raise_alert(repo, "drift_failed", "?",
                    detail=f"latest drift scan did not pass "
                           f"(conclusion={latest.get('conclusion')}): "
                           f"{latest.get('html_url', '')}")
        return

    completed_at = parse_iso(latest.get("completed_at"))
    if completed_at is None:
        raise_alert(repo, "drift_overdue", "?",
                    detail="latest drift scan has no completion timestamp")
        return

    period_sec, grace_sec, source, reason = resolve_drift_schedule(
        client, config, repo, drift_wf, cache, datetime.now(timezone.utc))
    if period_sec is None:
        # Honest silence is not an option: recency cannot be judged, so the
        # hub says the schedule is unknown instead of inventing a window.
        raise_alert(repo, "drift_schedule_unknown", "?",
                    detail=f"workflow '{drift_wf.get('name', '?')}': {reason}")
        return

    max_age_sec = period_sec + grace_sec
    age_sec = (datetime.now(timezone.utc) - completed_at).total_seconds()
    if age_sec > max_age_sec:
        raise_alert(
            repo, "drift_overdue", "?",
            detail=f"last drift scan completed {latest.get('completed_at')} "
                   f"({age_sec / 3600:.1f}h ago; max {max_age_sec / 3600:.1f}h = "
                   f"one {period_sec / 3600:.1f}h period ({source}) + "
                   f"{grace_sec / 60:.0f}m grace)")

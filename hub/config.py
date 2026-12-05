"""hub.config — every hub knob as a dataclass with env-var defaults.

Q1–Q3 of the archived design are config defaults, not hardcoded logic:
ALERT_CHANNEL (default github_issue), HEARTBEAT_INTERVAL_SEC (default 300),
MONITOR_ONLY (default true). Each is flagged for owner confirmation in
docs/runner-monitor-monitor-hub.md.

// spec: mon-hub-01, mon-local-01
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_minutes_map(name: str) -> dict:
    """Parse a `key=minutes,key=minutes` env var into a dict.

    A malformed entry raises rather than silently dropping the override: a
    per-repo threshold or per-workflow period that vanishes on a typo turns
    back into the default window, which is exactly the invented-schedule
    silence mon-queue-01/mon-drift-01 forbid.
    """
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return {}
    out: dict = {}
    for entry in raw.split(","):
        entry = entry.strip()
        if not entry:
            continue
        if "=" not in entry:
            raise ValueError(f"{name} entries must be NAME=MINUTES, got {entry!r}")
        key, _, value = entry.partition("=")
        key = key.strip()
        try:
            minutes = float(value)
        except ValueError:
            raise ValueError(f"{name} entry {entry!r} must be NAME=MINUTES") from None
        if not key or minutes <= 0:
            raise ValueError(f"{name} entry {entry!r} needs a name and positive minutes")
        out[key] = minutes
    return out


@dataclass
class Config:
    """All hub configuration. Every field has an env-var override (HUB_*)."""

    # --- network ---------------------------------------------------------
    bind_host: str = "127.0.0.1"          # never 0.0.0.0 by default (D7 firewall step)
    bind_port: int = 8443
    # mon-local-01: loopback is always allowed; a LAN bind address is allowed
    # only inside one of these EXPLICITLY configured ranges
    # (HUB_ALLOWED_LAN_RANGES="192.168.0.0/16,10.0.0.0/8,fd00::/8"). Enforced
    # fail-closed at the server boundary by hub/bind_policy.py.
    allowed_lan_ranges: list = field(default_factory=list)

    # --- instance state (hub volume on monitor-hub, never committed) --------------
    data_dir: str = "/data"               # runners.json + alerts/*.jsonl live here

    # --- Q1–Q3 defaults (owner confirmation in the runbook) ----------------
    alert_channel: str = "github_issue"   # Q1: github_issue | null (notifier interface only)
    heartbeat_interval_sec: int = 300     # Q2: 5 min → stale after two intervals
    monitor_only: bool = True             # Q3: hub does not register as a job runner

    # --- monitoring thresholds --------------------------------------------
    queue_threshold_min: float = 30.0     # mon-queue-01 default, per-repo override below
    # mon-queue-01: "default 30 minutes, per-repo override". Keyed by
    # OWNER/REPO; a repo with an entry uses its own threshold instead of the
    # global default (HUB_QUEUE_THRESHOLD_MIN_BY_REPO="owner/repo=45,...").
    queue_threshold_min_by_repo: dict = field(default_factory=dict)
    drift_grace_min: float = 10.0         # mon-drift-01 default grace window
    drift_workflow_match: str = "drift"   # config-provided name pattern (spec does not name it)
    # mon-drift-01: "one scheduled period plus a grace window" is PER
    # SCHEDULED WORKFLOW. Explicit configuration (workflow name -> minutes)
    # wins over derivation from the workflow file's own cron schedule; the
    # grace is likewise per workflow with drift_grace_min as the default. An
    # absent or unknown schedule is never replaced by an invented window —
    # the monitor surfaces it as drift_schedule_unknown.
    drift_periods_min: dict = field(default_factory=dict)   # HUB_DRIFT_PERIODS_MIN="name=60,..."
    drift_graces_min: dict = field(default_factory=dict)    # HUB_DRIFT_GRACES_MIN="name=5,..."
    # Coherence gate workflow name pattern (coh-int-02, S6): check-runs whose
    # name matches this are the coherence evidence channel on watched
    # branches; a failing conclusion raises "coherence_failure" and ABSENCE
    # raises "coherence_absent" (default-deny — the gate may not silently
    # stop existing, mirroring the drift-scan convention).
    coherence_workflow_match: str = "coherence"
    # "default" is a SENTINEL, not a branch name: the monitor resolves it to
    # the repo's actual default branch via the API each cycle (F6 — the old
    # hardcoded literal silently 404'd the gate-results check on every
    # default deployment). Replace with explicit branch names to pin.
    watched_branches: list[str] = field(default_factory=lambda: ["default"])

    # Maximum accepted JSON request body, bytes (F9): Content-Length above
    # this is rejected with 413 before any read — an unauthenticated request
    # must not be able to force an unbounded buffer. Default is the hub's
    # hardcoded ceiling; operators may only lower it (stricter wins).
    max_body_bytes: int = 65536

    # Minimum seconds between recurrence comments on the same open issue.
    # Without this the poll loop re-comments every cycle and trips GitHub's
    # secondary content-creation rate limit (observed 2026-09-15).
    comment_cooldown_sec: float = 3600.0

    # --- GitHub API ---------------------------------------------------------
    github_api_base: str = "https://api.github.com"
    poll_interval_sec: int = 60           # between full cycles
    api_backoff_max_sec: int = 120        # cap for 403/429 Retry-After backoff

    @property
    def registry_path(self) -> str:
        return os.path.join(self.data_dir, "runners.json")

    @property
    def services_path(self) -> str:
        """Discovery metadata map (service name -> host_alias:port)."""
        return os.path.join(self.data_dir, "services.json")

    @property
    def alerts_dir(self) -> str:
        return os.path.join(self.data_dir, "alerts")

    @classmethod
    def from_env(cls) -> "Config":
        """Build a Config from HUB_* environment variables (explicit > env > default)."""
        cfg = cls()
        if v := os.environ.get("HUB_BIND_HOST"):
            cfg.bind_host = v
        if v := os.environ.get("HUB_BIND_PORT"):
            cfg.bind_port = int(v)
        if v := os.environ.get("HUB_ALLOWED_LAN_RANGES"):
            cfg.allowed_lan_ranges = [s.strip() for s in v.split(",") if s.strip()]
        if v := os.environ.get("HUB_DATA_DIR"):
            cfg.data_dir = v
        if v := os.environ.get("HUB_ALERT_CHANNEL"):
            cfg.alert_channel = v
        if v := os.environ.get("HUB_HEARTBEAT_INTERVAL_SEC"):
            cfg.heartbeat_interval_sec = int(v)
        cfg.monitor_only = _env_bool("HUB_MONITOR_ONLY", cfg.monitor_only)
        if v := os.environ.get("HUB_QUEUE_THRESHOLD_MIN"):
            cfg.queue_threshold_min = float(v)
        cfg.queue_threshold_min_by_repo = _env_minutes_map("HUB_QUEUE_THRESHOLD_MIN_BY_REPO")
        if v := os.environ.get("HUB_DRIFT_GRACE_MIN"):
            cfg.drift_grace_min = float(v)
        cfg.drift_periods_min = _env_minutes_map("HUB_DRIFT_PERIODS_MIN")
        cfg.drift_graces_min = _env_minutes_map("HUB_DRIFT_GRACES_MIN")
        if v := os.environ.get("HUB_DRIFT_WORKFLOW_MATCH"):
            cfg.drift_workflow_match = v
        if v := os.environ.get("HUB_COHERENCE_WORKFLOW_MATCH"):
            cfg.coherence_workflow_match = v
        if v := os.environ.get("HUB_WATCHED_BRANCHES"):
            cfg.watched_branches = [b for b in v.split(",") if b]
        if v := os.environ.get("HUB_MAX_BODY_BYTES"):
            cfg.max_body_bytes = int(v)
        if v := os.environ.get("GITHUB_API_BASE"):
            cfg.github_api_base = v
        if v := os.environ.get("HUB_POLL_INTERVAL_SEC"):
            cfg.poll_interval_sec = int(v)
        if v := os.environ.get("HUB_COMMENT_COOLDOWN_SEC"):
            cfg.comment_cooldown_sec = float(v)
        return cfg

    def __post_init__(self):
        # Boundary: the spec requires github_issue or null; a misspelling or a
        # typo like "github_issues" (plural) is a silent misconfiguration
        # that makes every alert vanish without error.
        allowed_channels = ("github_issue",)
        if self.alert_channel not in allowed_channels and self.alert_channel is not None:
            raise ValueError(
                f"HUB_ALERT_CHANNEL must be one of {allowed_channels} or null, "
                f"got {self.alert_channel!r}")
        for sec_name in ("heartbeat_interval_sec", "poll_interval_sec",
                          "comment_cooldown_sec"):
            sec = getattr(self, sec_name)
            if sec < 0:
                raise ValueError(f"{sec_name} must be non-negative, got {sec}")
        for minutes_name in ("queue_threshold_min", "drift_grace_min"):
            minutes = getattr(self, minutes_name)
            if minutes <= 0:
                raise ValueError(f"{minutes_name} must be positive, got {minutes}")
        for map_name in ("queue_threshold_min_by_repo", "drift_periods_min",
                         "drift_graces_min"):
            mapping = getattr(self, map_name)
            if not isinstance(mapping, dict) or any(
                    not isinstance(k, str) or not k
                    or not isinstance(v, (int, float)) or v <= 0
                    for k, v in mapping.items()):
                raise ValueError(f"{map_name} must map names to positive minutes")
        if not isinstance(self.allowed_lan_ranges, list) or any(
                not isinstance(r, str) or not r.strip()
                for r in self.allowed_lan_ranges):
            raise ValueError(
                "allowed_lan_ranges must be a list of address/CIDR strings")
        if self.bind_port < 1 or self.bind_port > 65535:
            raise ValueError("HUB_BIND_PORT must be 1-65535, got %d" % self.bind_port)

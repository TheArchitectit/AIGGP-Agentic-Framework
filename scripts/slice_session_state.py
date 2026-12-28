"""Validate and project agent work-session events in a partition stream.

Sessions are an execution trace beneath a PT claim, not another ownership or
review system. Completed child commits must be included before PT check-in.
"""
# spec: collab-sessions-01
import re

from slice_bridge import load

ledger = load("slice_ledger")
TYPES = ("session-start", "session-heartbeat", "session-checkpoint",
         "session-check-in", "session-abandon")


def apply(state, event, part=None):
    kind, sid = event["type"], event.get("session_id")

    def need(condition, message):
        if not condition:
            raise ledger.Refused(1, "%s %s: %s" % (event.get("slice"), kind, message))

    need(kind in TYPES, "unknown session event")
    need(part is not None and part["id"] == event.get("slice"), "not in a valid partition stream")
    need(event.get("partition") == event.get("slice"), "partition identity mismatch")
    need(isinstance(sid, str) and re.fullmatch(r"WRK-[0-9a-f]{12}", sid) is not None,
         "needs a WRK-nnnnnnnnnnnn session ID")
    need(state["state"] in ("claimed", "blocked") and event.get("claim") == state["claim"],
         "not the live parent claim")
    sessions = state.setdefault("sessions", {})
    if kind == "session-start":
        need(state["state"] == "claimed", "cannot start work in a blocked/reviewed partition")
        need(sid not in sessions, "session already exists")
        tasks = event.get("tasks")
        need(isinstance(tasks, list) and tasks and len(tasks) == len(set(tasks)),
             "needs unique assigned tasks")
        need(set(tasks).issubset(part.get("tasks", [])), "assigned tasks escape parent scope")
        worker = event.get("worker")
        need(isinstance(worker, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}", worker)
             is not None and worker == event.get("agent"), "invalid worker or worker/actor mismatch")
        need(all(run["state"] != "active" or run["worker"] != worker for run in sessions.values()),
             "worker already has an active session")
        sessions[sid] = {
            "id": sid, "worker": worker, "parent_agent": event.get("parent_agent"),
            "parent_claim": state["claim"], "state": "active", "tasks": tasks,
            "since": event["ts"], "last": event["ts"], "commit": None,
            "summary": None, "reason": None,
        }
    else:
        need(sid in sessions and sessions[sid]["state"] == "active", "no active session")
        run = sessions[sid]
        need(event.get("agent") == run["worker"] == event.get("worker"),
             "worker does not own this session")
        if kind == "session-checkpoint":
            need(bool(event.get("summary")), "checkpoint needs a summary")
        elif kind == "session-check-in":
            need(re.fullmatch(r"[0-9a-f]{40}", event.get("commit") or "") is not None,
                 "check-in needs a full commit identity")
            need(bool(event.get("summary")), "check-in needs a work summary")
        elif kind == "session-abandon":
            need(bool(event.get("reason")), "abandoning a session needs a reason")
        run.update(state="completed" if kind == "session-check-in" else
                   "abandoned" if kind == "session-abandon" else "active", last=event["ts"])
        for field in ("commit", "summary", "reason", "evidence"):
            if event.get(field):
                run[field] = event[field]
    state["last"] = event["ts"]


def completion_error(state, commit):
    """Do not lose active work or completed child revisions at PT handoff."""
    active = [sid for sid, run in state.get("sessions", {}).items()
              if run["state"] == "active" and run["parent_claim"] == state["claim"]]
    missing = []
    if not re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        missing.append("containing revision is absent or invalid")
    else:
        missing = [sid for sid, run in state.get("sessions", {}).items()
                   if run["state"] == "completed" and run["parent_claim"] == state["claim"]
                   and (not run.get("commit") or ledger.git(
                       "merge-base", "--is-ancestor", run["commit"], commit, ok=False).returncode)]
    errors = []
    if active:
        errors.append("partition has active work sessions: %s" % ", ".join(active))
    if missing:
        errors.append("PT revision does not contain completed session commits: %s" % ", ".join(missing))
    return "; ".join(errors) or None

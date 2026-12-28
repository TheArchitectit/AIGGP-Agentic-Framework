"""Stable JSON views of collaborative scopes and workers.

Views are observations, not reservations. Only the claim/checkout operation
atomically reserves work. Agent IDs are audit labels; Git access controls who
can append events, not a separate authentication or authorization system.
"""
# spec: collab-status-01
from slice_partition_store import eligible, parent_unmet, part_unmet

SCHEMA = "devgate.collaboration.status/v1"


def partition_view(pt, row, state, ready, waiting):
    return dict(
        state, id=pt, slice=row["slice"], title=row.get("title", ""),
        requirements=list(row.get("requirements", [])),
        task_ids=list(row.get("tasks", [])),
        depends_on=list(row.get("depends_on", [])),
        blocked_on=list(row.get("blocked_on", [])),
        claimable=ready, waiting_on=waiting)


def status(reg, parts, disp, parents, states):
    result = {}
    for pt, row in parts.items():
        waiting = part_unmet(parts, states, pt)
        sid = row["slice"]
        if disposition_waiting(reg, disp, sid):
            waiting.append(disposition_waiting(reg, disp, sid))
        if parents.get(sid, {}).get("state") != "proposed":
            waiting.append("parent %s is %s" % (sid, parents.get(sid, {}).get("state")))
        result[pt] = partition_view(
            pt, row, states[pt], eligible(reg, parts, disp, parents, states, pt), waiting)
    return {
        "schema": SCHEMA,
        "slices": {sid: dict(state, id=sid, alias=row.get("alias"),
                             depends_on=list(row.get("depends_on", [])),
                             blocked_on=list(row.get("blocked_on", [])),
                             waiting_on=parent_unmet(reg, parents, sid))
                   for sid, row in reg.items() for state in [parents[sid]]},
        "partitions": result,
    }


def disposition_waiting(reg, disp, sid):
    row = reg.get(sid)
    if not row:
        return "unknown parent %s" % sid
    if disp.get(row["change"], {}).get("disposition") != "active":
        return "package %s is not active" % row["change"]
    return None


def candidates(reg, parts, disp, parents, states):
    return {
        "schema": "devgate.collaboration.candidates/v1",
        "claimable": [partition_view(pt, parts[pt], states[pt], True, [])
                      for pt in parts if eligible(reg, parts, disp, parents, states, pt)],
    }

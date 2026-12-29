"""Global v1+v2 replay and acceptance-evidence checks for the protected ledger."""
# spec: collab-derived-01, collab-review-01
import copy
import re
import sys

from slice_bridge import load
from slice_partition_store import (
    Store, acceptance_mismatch, part_unmet, eligible, parent_unmet, scope_claim_metadata)

ledger = load("slice_ledger")
session_rules = load("slice_session_state")
Refused = ledger.Refused


def scope_error(store, event, pt=None, sid=None):
    """Verify a claim fingerprint against the exact published main commit."""
    key = sid or pt
    revision, digest = event.get("scope_commit"), event.get("scope_sha256")
    if not revision or not re.fullmatch(r"[0-9a-f]{40}", revision) or not digest:
        return "%s: claim lacks a bound scope revision/fingerprint" % key
    if ledger.git("merge-base", "--is-ancestor", revision, store.ref, ok=False).returncode:
        return "%s: scope revision %s is not on %s" % (key, revision[:8], store.ref)
    args = copy.copy(store.led)
    args.registry_ref = revision
    try:
        expected = scope_claim_metadata(Store(args), pt=pt, sid=sid)["scope_sha256"]
    except (Refused, KeyError, ValueError) as exc:
        return "%s: cannot resolve claimed scope: %s" % (key, exc)
    if expected != digest:
        return "%s: scope fingerprint does not match %s" % (key, revision)
    return None


def live_scope_error(store, event, pt=None, sid=None, at_claim=False):
    """Refuse non-release lifecycle events after a claimed scope changes."""
    if event["type"] == "release" or (event["type"] == "claim" and not at_claim):
        return None
    try:
        current = scope_claim_metadata(store, pt=pt, sid=sid)
    except (Refused, KeyError, ValueError) as exc:
        return "%s: current claim scope is unreadable: %s" % (sid or pt, exc)
    if current["scope_sha256"] != event.get("scope_sha256"):
        return "%s: claimed scope changed during a live claim" % (sid or pt)
    return None


def derived_parents(reg, parts, states, replayed):
    """A slice's state from its partitions, for replay-time eligibility.

    `replayed` holds the slice-level state as replayed so far, so a slice the
    archived slice-level events end in accepted stays accepted here too.
    """
    out = {}
    for sid, row in reg.items():
        state = ledger.baseline(row)
        mine = [pt for pt in parts if parts[pt]["slice"] == sid]
        base = (row.get("baseline") or {}).get("state", "proposed")
        archived = replayed.get(sid, {}).get("state", "proposed")
        if (base == "accepted" or archived == "accepted"
                or (mine and all(states[pt]["state"] == "accepted" for pt in mine))):
            state["state"] = "accepted"
        out[sid] = state
    return out


def _replay(st, event, parents, reg, disp, parts, states, findings, pt):
    if event.get("type") == "claim" and pt in parts:
        parents = derived_parents(reg, parts, states, parents)
        if not eligible(reg, parts, disp, parents, states, pt):
            sid = parts[pt]["slice"]
            reasons = []
            if parents.get(sid, {}).get("state") != "proposed":
                reasons.append("parent is %s" % parents.get(sid, {}).get("state"))
            if disp.get(parts[pt]["change"], {}).get("disposition") != "active":
                reasons.append("package is not active")
            reasons += ["dependency %s" % d for d in parent_unmet(reg, parents, sid)]
            reasons += ["partition dependency %s" % d for d in part_unmet(parts, states, pt)]
            findings.append("%s claimed while ineligible%s" % (
                pt, ": " + ", ".join(reasons) if reasons else ""))
    try:
        ledger.apply_event(st, event, parts[pt])
    except (Refused, KeyError, ValueError) as exc:
        findings.append(str(exc))


def integration_error(sid, scope, parent, states, parts, reviewer=None):
    """A partitioned parent can only review a revision containing every child."""
    if not scope or parent["state"] not in ("in_review", "accepted"):
        return None
    commit = parent.get("commit")
    if not commit or not re.fullmatch(r"[0-9a-f]{40}", commit):
        return "%s: integration review has no full commit identity" % sid
    missing, excluded = [], []
    for pt, row in parts.items():
        if row["slice"] != sid:
            continue
        child = states[pt]
        if reviewer and (reviewer == child["holder"] or any(
                run["worker"] == reviewer for run in child.get("sessions", {}).values())):
            return "%s reviewer participated in %s" % (sid, pt)
        if child["state"] != "accepted" or not child.get("commit"):
            missing.append(pt)
        elif ledger.git("merge-base", "--is-ancestor", child["commit"], commit,
                        ok=False).returncode:
            excluded.append(pt)
    errors = []
    if missing:
        errors.append("%s integration review before every partition accepted: %s" % (
            sid, ", ".join(missing)))
    if excluded:
        errors.append("%s integration commit does not contain accepted partitions: %s" % (
            sid, ", ".join(excluded)))
    return "; ".join(errors) or None


def check(store):
    def report(result, detail):
        print("gate-report: claim-ledger %s — %s" % (result, detail))

    try:
        store.led.fetch()
        reg, parts, disp = store.meta()
        if not reg:
            report("NOT_RUN", "0 checked; no slice registry")
            return 3
        tip = store.led.tip()
        if tip is None:
            raise Refused(1, "registry exists but the claim ref is missing")
        if ledger.git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
            raise Refused(1, "shallow clone; check out with full history")
        findings = []
        for sid, row in reg.items():
            findings += ["%s depends on unknown %s" % (sid, d)
                         for d in row.get("depends_on", []) if d not in reg]
        for pt, p in parts.items():
            if p["slice"] not in reg:
                findings.append("%s names unknown slice %s" % (pt, p["slice"]))
            for dependency in p.get("depends_on", []):
                if dependency not in parts:
                    findings.append("%s depends on unknown partition %s" % (pt, dependency))
        order = ledger.git("log", "--reverse", "--format=%H", tip).stdout.split()
        parents = {sid: ledger.baseline(row) for sid, row in reg.items()}
        states = {pt: ledger.baseline({}) for pt in parts}
        seen_parent, seen_part = {}, {}
        parent_scopes, partition_scopes = {}, {}
        for commit in order:
            if len(ledger.git("rev-list", "--parents", "-n1", commit).stdout.split()) > 2:
                findings.append("ledger has a merge commit %s" % commit[:8])
            changed = ledger.git("diff-tree", "--root", "--no-commit-id", "--name-only", "-r",
                                 commit, "--", "events", "partitions").stdout.split()
            for filename in changed:
                is_parent = filename.startswith("events/")
                key = filename[7:-6] if is_parent else filename[11:-6]
                if not filename.endswith(".jsonl") or "/" in key:
                    findings.append("unexpected event path %s" % filename)
                    continue
                present = key in reg if is_parent else key in parts
                if not present:
                    findings.append("%s: %s removed from registry" % (filename, "parent" if is_parent else "partition"))
                    continue
                events = store.led.events(commit, key) if is_parent else store.v2_events(commit, key)
                seen = seen_parent if is_parent else seen_part
                old = seen.get(key, [])
                if events[:len(old)] != old:
                    findings.append("%s: history rewritten in %s" % (key, commit[:8]))
                seen[key] = events
                for event in events[len(old):]:
                    if event.get("slice") != key:
                        findings.append("%s: event identity does not match its path" % key)
                        continue
                    if ledger.age_hours(event["ts"], ledger.now()) < -0.25:
                        findings.append("%s: event dated in the future" % key)
                    if is_parent:
                        if event.get("type") == "claim":
                            mine = [pt for pt, p in parts.items() if p["slice"] == key]
                            unfinished = [pt for pt in mine if states[pt]["state"] != "accepted"]
                            if event.get("workflow") == "partitioned":
                                parent_scopes[key] = event
                                if unfinished:
                                    findings.append("%s integration claimed before every partition accepted: %s" % (
                                        key, ", ".join(unfinished)))
                                if parent_unmet(reg, parents, key):
                                    findings.append("%s integration claimed with unmet dependencies: %s" % (
                                        key, parent_unmet(reg, parents, key)))
                                if disp.get(reg[key]["change"], {}).get("disposition") != "active":
                                    findings.append("%s integration claimed for a non-active package" % key)
                            elif any(states[pt]["last"] for pt in mine):
                                findings.append("%s legacy claim conflicts with active partition workflow" % key)
                        if key in parent_scopes and event["type"] != "release":
                            error = scope_error(store, parent_scopes[key], sid=key)
                            if error:
                                findings.append(error)
                            error = live_scope_error(store, parent_scopes[key], sid=key)
                            if error:
                                findings.append(error)
                        try:
                            if acceptance_mismatch(parents[key], event):
                                raise Refused(1, "%s: accepted commit differs from submitted commit" % key)
                            ledger.apply_event(parents[key], event)
                        except (Refused, KeyError, ValueError) as exc:
                            findings.append(str(exc))
                        else:
                            error = integration_error(key, parent_scopes.get(key), parents[key], states,
                                                      parts, reviewer=event.get("agent") if event["type"] == "accept" else None)
                            if error:
                                findings.append(error)
                        if event["type"] == "release":
                            parent_scopes.pop(key, None)
                    else:
                        if event["type"] == "claim":
                            partition_scopes[key] = event
                        if key in partition_scopes and event["type"] != "release":
                            error = scope_error(store, partition_scopes[key], pt=key)
                            if error:
                                findings.append(error)
                            error = live_scope_error(store, partition_scopes[key], pt=key)
                            if error:
                                findings.append(error)
                        if acceptance_mismatch(states[key], event):
                            findings.append("%s: accepted commit differs from submitted commit" % key)
                        else:
                            _replay(states[key], event, parents, reg, disp, parts, states, findings, key)
                        if event["type"] in ("submit", "accept"):
                            error = session_rules.completion_error(states[key], states[key]["commit"])
                            if error:
                                findings.append(error)
                        if event["type"] == "release":
                            partition_scopes.pop(key, None)
        derived = derived_parents(reg, parts, states, parents)
        for pt, p in parts.items():
            state, sid = states[pt], p["slice"]
            if state["state"] in ("claimed", "in_review", "blocked") and pt in partition_scopes:
                error = live_scope_error(store, partition_scopes[pt], pt=pt, at_claim=True)
                if error:
                    findings.append(error)
            if state["state"] in ("claimed", "in_review", "blocked") and derived[sid]["state"] != "proposed":
                findings.append("%s is live under a %s parent" % (pt, derived[sid]["state"]))
            if state["state"] == "accepted":
                where = "%s/%s" % (store.led.remote, reg[sid].get("integration", store.led.default))
                if not state["commit"] or ledger.git(
                        "merge-base", "--is-ancestor", state["commit"], where, ok=False).returncode:
                    findings.append("%s: accepted commit not on %s" % (pt, where))
                elif not state["note"] or ledger.git(
                        "cat-file", "-e", "%s:%s" % (state["commit"], state["note"]), ok=False).returncode:
                    findings.append("%s: reviewer note missing at accepted commit" % pt)
        for sid, event in parent_scopes.items():
            if parents[sid]["state"] in ("claimed", "in_review", "blocked"):
                error = live_scope_error(store, event, sid=sid, at_claim=True)
                if error:
                    findings.append(error)
        for finding in findings:
            print("[claim-ledger] " + finding, file=sys.stderr)
        report("FAIL" if findings else "OK", "%d parents; %d partitions; %d finding(s); tip %s" % (
            len(reg), len(parts), len(findings), tip[:12]))
        return 1 if findings else 0
    except (Refused, ValueError, KeyError) as exc:
        report("FAIL", "0 checked; %s" % exc)
        return 1

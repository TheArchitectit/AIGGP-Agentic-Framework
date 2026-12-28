"""Record agent/subagent work sessions inside an existing PT claim.

No command in this module merges source branches, spawns/stops agents, accepts
work, or grants device access. A child works in its own checkout. The holder
can pass the parent claim handle to the child explicitly for this trace API.
"""
# spec: collab-sessions-01
import argparse
import os
import re
import uuid

from slice_bridge import load

ledger = load("slice_ledger")
state_store = load("slice_partition_store")
state_rules = load("slice_session_state")
ACTIONS = {"session-checkout": "session-start", "session-heartbeat": "session-heartbeat",
           "session-checkpoint": "session-checkpoint", "session-check-in": "session-check-in",
           "session-release": "session-abandon"}


def add_commands(sub, default_agent=None):
    for command in ACTIONS:
        parser = sub.add_parser(command, help="record work inside an existing PT claim")
        parser.add_argument("partition")
        parser.add_argument("--agent", help="parent partition holder",
                            default=default_agent, required=default_agent is None)
        parser.add_argument("--claim", default=os.environ.get("SLICE_CLAIM"),
                            help="parent claim; omit only in its original checkout")
        parser.add_argument("--worker", required=True, help="stable child-agent audit label")
        parser.add_argument("--operator")
        if command == "session-checkout":
            parser.add_argument("--tasks", nargs="+", help="TK IDs; default is the whole PT scope")
        else:
            parser.add_argument("--session", required=True, help="WRK-nnnnnnnnnnnn session ID")
        if command == "session-check-in":
            parser.add_argument("--commit", default="HEAD")
            parser.add_argument("--summary", required=True)
            parser.add_argument("--evidence", nargs="+", default=[])
            parser.add_argument("--push", action="store_true",
                                help="also push the current work/ branch and verify its ref")
        if command == "session-checkpoint":
            parser.add_argument("--summary", required=True)
            parser.add_argument("--commit")
            parser.add_argument("--evidence", nargs="+", default=[])
        if command == "session-release":
            parser.add_argument("--reason", required=True)


def revision(args):
    if not args.commit:
        return None
    return ledger.git("rev-parse", "--verify", args.commit + "^{commit}").stdout.strip()


def push_revision(revision, remote):
    branch = ledger.git("branch", "--show-current").stdout.strip()
    if not branch.startswith("work/"):
        raise ledger.Refused(2, "--push requires a work/ branch in the child checkout")
    ref = "refs/heads/" + branch
    ledger.git("push", remote, ref + ":" + ref)
    observed = ledger.git("ls-remote", "--heads", remote, ref).stdout.split()
    if len(observed) != 2 or observed != [revision, ref]:
        raise ledger.Refused(1, "child work branch verification failed")
    return branch


def event(args, action, pt, parent, row, commit=None):
    data = {"type": ACTIONS[action], "slice": pt, "partition": pt,
            "agent": args.worker, "worker": args.worker,
            "parent_agent": args.agent, "operator": args.operator,
            "claim": args.claim, "session_id": args.session,
            "ts": ledger.now().strftime(ledger.FMT)}
    if action == "session-checkout":
        tasks = args.tasks if args.tasks is not None else row.get("tasks", [])
        data["tasks"] = tasks
    if action == "session-check-in":
        data.update(commit=commit, summary=args.summary, evidence=args.evidence)
    elif action == "session-checkpoint":
        data.update(commit=commit, summary=args.summary, evidence=args.evidence)
    elif action == "session-release":
        data["reason"] = args.reason
    return {key: value for key, value in data.items() if value is not None}


def validate_context(store, args, pt, parent):
    if parent["holder"] != args.agent:
        raise ledger.Refused(1, "%s is held by %s, not %s" % (pt, parent["holder"], args.agent))
    if parent["claim"] != args.claim:
        raise ledger.Refused(1, "%s parent claim handle does not match" % pt)
    if parent["scope_sha256"]:
        current = state_store.scope_claim_metadata(store, pt=pt)
        if current["scope_sha256"] != parent["scope_sha256"]:
            raise ledger.Refused(1, "%s scope changed; release and revalidate the parent claim" % pt)


def invoke(store, args):
    pt = args.partition
    if not re.fullmatch(r"PT-[0-9]{4}", pt or ""):
        raise ledger.Refused(2, "sessions require a canonical PT-nnnn partition ID")
    args.session = getattr(args, "session", None)
    args.reason = getattr(args, "reason", None)
    args.summary = getattr(args, "summary", None)
    args.evidence = getattr(args, "evidence", [])
    args.commit = getattr(args, "commit", None)
    if args.claim is None:
        try:
            with open(ledger.handle_path(pt), encoding="utf-8") as handle:
                args.claim = handle.read().strip()
        except OSError:
            raise ledger.Refused(2, "child checkout needs the parent's --claim handle")
    store.led.fetch()
    reg, parts, _ = store.meta()
    if pt not in parts:
        raise ledger.Refused(2, "no partition %s" % pt)
    parents, states = store.all_states(store.led.tip(), reg, parts)
    if parents[parts[pt]["slice"]]["state"] != "proposed":
        raise ledger.Refused(10, "%s parent is not proposed" % pt)
    validate_context(store, args, pt, states[pt])
    commit = revision(args)
    branch = push_revision(commit, store.led.remote) if getattr(args, "push", False) else None
    if commit:
        for path in args.evidence:
            if ledger.git("cat-file", "-e", "%s:%s" % (commit, path), ok=False).returncode:
                raise ledger.Refused(1, "session evidence %s does not exist at %s" % (path, commit[:12]))

    def build(reg, parts, disp, parents, states):
        if pt not in parts:
            raise ledger.Refused(2, "no partition %s" % pt)
        if parents[parts[pt]["slice"]]["state"] != "proposed":
            raise ledger.Refused(10, "%s parent is not proposed" % pt)
        validate_context(store, args, pt, states[pt])
        if not args.session:
            args.session = "WRK-" + uuid.uuid4().hex[:12]
        item = event(args, args.command, pt, states[pt], parts[pt], commit)
        if branch:
            item["branch"] = branch
        return item

    return store.transact(pt, build)

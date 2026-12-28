#!/usr/bin/env python3
"""slice_partitions.py: append-only partition claims (slice-ledger/v2).

The v1 parent ledger remains under events/. New partition events use
partitions/<PT>.jsonl on the same protected branch; no history is rewritten.
Each PT owns disjoint canonical requirements and stable TK identities. Distinct
PTs may be worked concurrently; the parent accepts only after all its PTs.
Disposition, scope blockers and dependency eligibility fail closed. A claim is
not device/model/driver authorization or independent acceptance.

Imports resolve siblings from this checkout or origin/main for piped commands.
Exit codes: 0 ok | 1 refused/gate FAIL | 2 usage | 3 NOT_RUN | 10 already held
| 11 dependency/blocker unmet | 12 remote/push refused | 13 lost race.
"""
# spec: collab-claim-01, collab-release-01
import argparse
import json
import os
import re
import sys
import uuid

def _load_parent():
    """Find v1 through a sibling file or its published origin/main contents."""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().with_name("slice_ledger.py")
    if path.is_file():
        spec = importlib.util.spec_from_file_location("slice_ledger", str(path))
        if "slice_ledger" in sys.modules:
            return sys.modules["slice_ledger"]
        module = importlib.util.module_from_spec(spec)
        sys.modules["slice_ledger"] = module
        spec.loader.exec_module(module)
        return module
    import subprocess
    import types
    result = subprocess.run(["git", "show", "origin/main:scripts/slice_ledger.py"],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("cannot load v1; use a full checkout of main")
    module = types.ModuleType("slice_ledger")
    module.__file__ = "origin/main:scripts/slice_ledger.py"
    sys.modules["slice_ledger"] = module
    exec(compile(result.stdout, module.__file__, "exec"), module.__dict__)
    return module


ledger = _load_parent()
load = ledger.load_sibling
load("slice_bridge")
_store = load("slice_partition_store")
Store, PARTS, DISPOS = _store.Store, _store.PARTS, _store.DISPOS
LEGACY, V2, board = _store.LEGACY, _store.V2, _store.board
eligible, parent_unmet, part_unmet = _store.eligible, _store.parent_unmet, _store.part_unmet
scope_claim_metadata = _store.scope_claim_metadata
view = load("collaboration_view")
sessions = load("slice_sessions")
session_rules = load("slice_session_state")
check = load("slice_partition_replay").check

Refused = ledger.Refused
VERSION = "slice-ledger/v2"
ID = re.compile(r"^(SL|PT)-\d{4}$")


def valid_id(value):
    if not value or not ID.match(value):
        raise Refused(2, "invalid id %r (need SL-nnnn or PT-nnnn)" % value)
    return value


def line(parts, parts_st, parents, pt):
    state = parts_st[pt]
    text = "%s %s %s" % (pt, parts[pt]["title"], state["state"])
    if state["holder"]:
        text += " by %s job=%s" % (state["holder"], state["job"] or "-")
    return text


def handle_path(pt):
    directory = os.path.join(ledger.git("rev-parse", "--absolute-git-dir").stdout.strip(),
                             "slice-claims")
    os.makedirs(directory, exist_ok=True)
    return os.path.join(directory, valid_id(pt))


def my_claim(args, pt):
    if args.claim:
        return args.claim
    try:
        with open(handle_path(pt)) as f:
            return f.read().strip()
    except OSError:
        return None


def ev(args, pt, type_, **extra):
    event = {"type": type_, "slice": pt, "partition": pt,
             "agent": args.agent, "ts": ledger.now().strftime(ledger.FMT)}
    event.update({k: v for k, v in extra.items() if v})
    return event


def do_claim(store, args):
    pt = valid_id(args.partition)
    cid = uuid.uuid4().hex[:12]

    def build(reg, parts, disp, parents, parts_st):
        if pt not in parts:
            raise Refused(2, "no partition %s" % pt)
        if parts_st[pt]["state"] in ("claimed", "in_review", "blocked"):
            raise Refused(10, line(parts, parts_st, parents, pt))
        if not eligible(reg, parts, disp, parents, parts_st, pt):
            sid = parts[pt]["slice"]
            if sid in parents and parents[sid]["state"] != "proposed":
                raise Refused(10, "%s parent %s is %s" % (pt, sid, parents[sid]["state"]))
            raise Refused(11, "%s not claimable: %s" % (pt, ", ".join(
                part_unmet(parts, parts_st, pt)) or "parent/disposition/dependency"))
        return ev(args, pt, "claim", claim=cid, operator=args.operator, job=args.job,
                  **scope_claim_metadata(store, pt=pt))

    event = store.transact(pt, build)
    with open(handle_path(pt), "w") as f:
        f.write(event["claim"])
    _, parts, _ = store.meta()
    with open(handle_path(pt) + ".env", "w") as f:
        f.write("PARTITION_ID=%s\nSLICE_ID=%s\nSLICE_CLAIM=%s\n" % (
            pt, parts[pt]["slice"], event["claim"]))
    return pt, event["claim"]


def change(store, args, type_):
    pt = valid_id(args.partition)

    def build(reg, parts, disp, parents, parts_st):
        if pt not in parts:
            raise Refused(2, "no partition %s" % pt)
        st = parts_st[pt]
        sid = parts[pt]["slice"]
        scope = scope_claim_metadata(store, pt=pt)
        if st["scope_sha256"] and type_ != "release" and \
                st["scope_sha256"] != scope["scope_sha256"]:
            raise Refused(1, "%s scope changed; release and revalidate before working" % pt)
        # A parent legacy hold or completed integration cannot be bypassed by
        # submitting, accepting or reopening a partition underneath it.
        if parents.get(sid, {}).get("state") != "proposed" and type_ != "release":
            raise Refused(10, "%s parent %s is %s" % (pt, sid, parents[sid]["state"]))
        extra = {"claim": my_claim(args, pt)}
        if type_ in ("accept", "reject", "reopen"):
            extra.pop("claim")
        for field in ("commit", "evidence", "note", "reason"):
            if getattr(args, field, None):
                extra[field] = getattr(args, field)
        if type_ in ("submit", "accept"):
            if type_ == "accept":
                if st["state"] != "in_review" or not st.get("commit"):
                    raise Refused(1, "%s is not in review with a submitted commit" % pt)
                if extra.get("commit") and extra["commit"] != st["commit"]:
                    raise Refused(1, "accept must name the submitted commit %s" % st["commit"][:12])
                extra["commit"] = st["commit"]
            sha = ledger.git("rev-parse", "--verify", (extra.get("commit") or "HEAD") + "^{commit}").stdout.strip()
            extra["commit"] = sha
            where = "%s/%s" % (store.led.remote, reg[sid].get("integration", store.led.default))
            if type_ == "submit" and not ledger.git("branch", "-r", "--contains", sha).stdout.strip():
                raise Refused(1, "commit %s is not pushed" % sha[:8])
            if type_ == "accept":
                if ledger.git("merge-base", "--is-ancestor", sha, where, ok=False).returncode:
                    raise Refused(1, "commit %s is not on %s yet" % (sha[:8], where))
                for path in [extra.get("note")] + st["evidence"]:
                    if not path or ledger.git("cat-file", "-e", "%s:%s" % (sha, path), ok=False).returncode:
                        raise Refused(1, "%s does not exist at %s" % (path, sha[:8]))
            error = session_rules.completion_error(st, sha)
            if error:
                raise Refused(1, error)
        return ev(args, pt, type_, **extra)

    return store.transact(pt, build)


def integration(store, args):
    sid = valid_id(args.slice)
    if sid.startswith("PT-"):
        raise Refused(2, "integration needs a parent SL id")

    def build(reg, parts, disp, parents, parts_st):
        if sid not in reg:
            raise Refused(2, "no slice %s" % sid)
        if disp.get(reg[sid]["change"], {}).get("disposition") != "active":
            raise Refused(11, "%s is not an active package" % sid)
        if parents[sid]["state"] != "proposed":
            raise Refused(10, "%s is %s" % (sid, parents[sid]["state"]))
        if parent_unmet(reg, parents, sid):
            raise Refused(11, "%s waits on %s" % (sid, parent_unmet(reg, parents, sid)))
        mine = [pt for pt, p in parts.items() if p["slice"] == sid]
        if not mine:
            raise Refused(2, "%s has no partitions; claim it directly" % sid)
        unfinished = [pt for pt in mine if parts_st[pt]["state"] != "accepted"]
        if unfinished:
            raise Refused(11, "integration needs every partition accepted: %s" % ", ".join(unfinished))
        event = ev(args, sid, "claim", claim=uuid.uuid4().hex[:12],
                   operator=args.operator, job="integration", workflow="partitioned",
                   **scope_claim_metadata(store, sid=sid))
        event.pop("partition", None)
        return event

    event = store.transact(None, build)
    with open(ledger.handle_path(sid), "w") as f:
        f.write(event["claim"] + "\n")
    return sid, event["claim"]


def next_units(store):
    store.led.fetch()
    reg, parts, disp = store.meta()
    parents, states = store.all_states(store.led.tip(), reg, parts)
    return "\n".join(sorted(pt for pt in parts if eligible(
        reg, parts, disp, parents, states, pt))) or "nothing is claimable"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--default-branch", default="main")
    parser.add_argument("--registry-ref", help="metadata ref (CI: HEAD)")
    parser.add_argument("--registry", default=ledger.REGISTRY)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "check", "board"):
        sub.add_parser(name)
    p = sub.add_parser("next")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("status")
    p.add_argument("partition", nargs="?")
    p.add_argument("--json", action="store_true")
    for name in ("claim", "heartbeat", "submit", "accept", "reject", "block", "unblock", "release", "reopen"):
        p = sub.add_parser(name)
        p.add_argument("partition")
        p.add_argument("--agent", default=os.environ.get("SLICE_AGENT"))
        p.add_argument("--claim", default=os.environ.get("SLICE_CLAIM"))
        if name == "claim":
            p.add_argument("--operator")
            p.add_argument("--job")
        if name in ("submit", "accept"):
            p.add_argument("--commit")
        if name == "submit":
            p.add_argument("--evidence", nargs="+", required=True)
        if name == "accept":
            p.add_argument("--note", required=True)
        if name in ("reject", "block", "release", "reopen"):
            p.add_argument("--reason", required=True)
    p = sub.add_parser("integration")
    p.add_argument("slice")
    p.add_argument("--agent", default=os.environ.get("SLICE_AGENT"))
    p.add_argument("--operator")
    sessions.add_commands(sub, os.environ.get("SLICE_AGENT"))
    args = parser.parse_args(argv)
    store = Store(args)
    try:
        if args.command in sessions.ACTIONS:
            print(json.dumps(sessions.invoke(store, args), indent=2, sort_keys=True))
            return 0
        if args.command == "check":
            return check(store)
        if args.command == "init":
            print(store.initialize())
            return 0
        if args.command == "integration":
            if not args.agent:
                raise Refused(2, "need --agent")
            sid, cid = integration(store, args)
            print("integration claim %s on %s ok" % (cid, sid))
            return 0
        if args.command in ("next", "board", "status"):
            store.led.fetch()
            reg, parts, disp = store.meta()
            if not parts:
                raise Refused(3, "no partition scopes published; run setup and publish the metadata first")
            parents, states = store.all_states(store.led.tip(), reg, parts)
            if args.command == "board":
                print(board(reg, parts, parents, states), end="")
            elif args.command == "next":
                print(next_units(store) if not args.json else json.dumps(
                    view.candidates(reg, parts, disp, parents, states), indent=2))
            elif args.partition:
                pt = valid_id(args.partition)
                if pt not in parts:
                    raise Refused(2, "no partition %s" % pt)
                if args.json:
                    print(json.dumps(view.status(
                        reg, parts, disp, parents, states)["partitions"][pt], indent=2))
                else:
                    print(line(parts, states, parents, pt))
            else:
                print(json.dumps(view.status(reg, parts, disp, parents, states), indent=2))
            return 0
        if not args.agent:
            raise Refused(2, "need --agent")
        if args.command == "claim":
            pt, cid = do_claim(store, args)
            print("claimed %s (claim %s)" % (pt, cid))
        else:
            change(store, args, args.command)
            print("%s %s ok" % (args.command, args.partition))
        return 0
    except Refused as exc:
        print("refused: %s" % exc, file=sys.stderr)
        return exc.code
    except (KeyError, TypeError, ValueError) as exc:
        print("refused: invalid registry or protected-ledger data: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

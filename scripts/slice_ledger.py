#!/usr/bin/env python3
"""slice_ledger.py: the shared claim ledger state on one git ref (claim-ledger/v1).

Claim state lives on `refs/claims/ledger`, a ref that is not a branch. The lock
is git itself. Every write builds a commit on the fetched tip of that ref and
does a plain push. If someone else pushed first the push is rejected as
non-fast-forward; we refetch, re-validate and retry. This file never
force-pushes and never touches your working tree or index.

Slice (SL) claims are retired: the only claimable unit is a partition (PT),
and a partition id is not accepted here: use slice_partitions.py for a
partition claim, check-in, submission or acceptance. The slice lifecycle
commands exit 2 with a pointer to the partition tool.
What remains here is the read-only surface (status/board/next), the append-only
gate replay (`check`) and the helpers the partition tools import.

Exit codes: 0 ok | 1 refused or gate FAIL | 2 usage | 3 gate NOT_RUN
            10 already held | 11 dependency or blocker unmet
            12 remote unreachable or push refused (fail closed) | 13 lost race
"""
# spec: collab-ref-01, collab-release-01
import argparse, datetime, json, os, random, signal, subprocess, sys, tempfile, time, uuid

# Keep this executable and its imported form on one module/exception identity.
sys.modules.setdefault("slice_ledger", sys.modules[__name__])

VERSION = "claim-ledger/v1"
REF = "refs/claims/ledger"
REGISTRY = "openspec/slices/registry.jsonl"
STALE_HOURS = 24          # a claim is a lease, not ownership
RETRIES = 5
FMT = "%Y-%m-%dT%H:%M:%SZ"


class Refused(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def now():
    fake = os.environ.get("SLICE_LEDGER_TEST_NOW")  # tests only; `check` rejects future events
    if fake:
        return datetime.datetime.strptime(fake, FMT)
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)


def git(*args, data=None, env=None, ok=True):
    p = subprocess.run(["git"] + list(args), input=data, capture_output=True, text=True,
                       env=dict(os.environ, **(env or {})))
    if ok and p.returncode:
        raise Refused(12, "git %s failed: %s" % (args[0], p.stderr.strip()[:300]))
    return p


def verify_push(remote, commit, ref=REF):
    """Verify the authoritative claim ref immediately after every ledger write."""
    observed = git("ls-remote", remote, ref).stdout.split()
    if observed != [commit, ref]:
        raise Refused(13, "remote claim ref did not retain the pushed revision; re-read status")
    return commit


class Ledger:
    def __init__(self, a):
        self.remote, self.default = a.remote, a.default_branch
        self.registry_ref = a.registry_ref or "%s/%s" % (a.remote, a.default_branch)
        self.path = a.registry

    # ---------- reading ----------
    def fetch(self):
        # The branches are fetched on their own: a missing claim ref must not
        # leave them stale. A clone does not fetch the claim ref, and an absent
        # claim ref is normal before init, so that fetch may be a no-op.
        git("fetch", "--quiet", self.remote,
            "+refs/heads/*:refs/remotes/%s/*" % self.remote)
        git("fetch", "--quiet", self.remote, "+%s:%s" % (REF, REF), ok=False)

    def tip(self):
        out = git("ls-remote", self.remote, REF).stdout.split()
        if not out:
            return None
        git("fetch", "--quiet", self.remote, "+%s:%s" % (REF, REF))
        return git("rev-parse", REF).stdout.strip()

    def registry(self):
        p = git("show", "%s:%s" % (self.registry_ref, self.path), ok=False)
        if p.returncode:
            return None
        reg = {}
        for line in p.stdout.splitlines():
            if line.strip():
                r = json.loads(line)
                if r["id"] in reg:
                    raise Refused(1, "duplicate slice id %s in registry" % r["id"])
                reg[r["id"]] = r
        return reg

    def events(self, tip, sid):
        p = git("show", "%s:events/%s.jsonl" % (tip, sid), ok=False)
        return [json.loads(l) for l in p.stdout.splitlines() if l.strip()] if not p.returncode else []

    def states(self, tip, reg):
        out = {}
        for sid, r in reg.items():
            st = baseline(r)
            for e in self.events(tip, sid):
                apply_event(st, e)
            out[sid] = st
        return out

    # ---------- writing ----------
    def write(self, tip, reg, sid, event, message):
        states = self.states(tip, reg) if tip else {k: baseline(v) for k, v in reg.items()}
        files = {}
        if sid:
            apply_event(states[sid], event)
            old = git("show", "%s:events/%s.jsonl" % (tip, sid), ok=False)
            files["events/%s.jsonl" % sid] = (old.stdout if not old.returncode else "") + \
                json.dumps(event, sort_keys=True) + "\n"
        files["BOARD.md"] = board(reg, states)
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
            if tip:
                git("read-tree", tip, env=env)
            for path, text in files.items():
                blob = git("hash-object", "-w", "--stdin", data=text).stdout.strip()
                git("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, path), env=env)
            tree = git("write-tree", env=env).stdout.strip()
        parent = ["-p", tip] if tip else []
        return git("commit-tree", tree, *parent, "-m", message).stdout.strip()

    def transact(self, sid, build):
        """build(state, states, reg) -> event. Re-run from scratch after every rejected push."""
        self.fetch()
        moved = False
        for _ in range(RETRIES):
            reg = self.registry()
            if reg is None:
                raise Refused(3, "no registry at %s:%s" % (self.registry_ref, self.path))
            tip = self.tip()
            if tip is None:
                raise Refused(12, "claim ref missing on %s; run init once" % self.remote)
            key = resolve(reg, sid)
            states = self.states(tip, reg)
            event = build(states[key], states, reg, key)
            commit = self.write(tip, reg, key, event, "%s %s by %s" % (event["type"], key, event["agent"]))
            p = git("push", "--quiet", self.remote, "%s:%s" % (commit, REF), ok=False)
            if not p.returncode:
                verify_push(self.remote, commit)
                git("update-ref", REF, commit)
                return key, event
            moved = moved or self.tip() != tip
            time.sleep(random.uniform(0.2, 1.5))
        if moved:
            raise Refused(13, "claim ledger kept moving, %d pushes rejected; nothing was claimed" % RETRIES)
        raise Refused(12, "push refused: " + p.stderr.strip()[:300])


def baseline(r):
    b = r.get("baseline") or {}
    return {"state": b.get("state", "proposed"), "holder": None, "claim": None, "job": None,
            "since": None, "last": None, "commit": b.get("commit"), "prior": None,
            "evidence": b.get("evidence", []), "note": b.get("note"),
            "blocked_reason": b.get("blocked_reason")}


def age_hours(stamp, at):
    return (at - datetime.datetime.strptime(stamp, FMT)).total_seconds() / 3600.0


def apply_event(st, e, part=None):
    """The whole state machine. Raises on any illegal transition."""
    t, s = e["type"], st["state"]
    mine = e.get("claim") == st["claim"]

    def need(cond, why):
        if not cond:
            raise Refused(1, "%s %s: %s" % (e["slice"], t, why))

    if t == "claim":
        if s != "proposed":
            raise Refused(10, "%s is %s, held by %s (job %s)" % (e["slice"], s, st["holder"], st["job"]))
        st.update(state="claimed", holder=e["agent"], claim=e["claim"], job=e.get("job"),
                  since=e["ts"], blocked_reason=None)
    elif t == "heartbeat":
        need(s in ("claimed", "blocked") and mine, "not your live claim")
    elif t == "submit":
        need(s == "claimed" and mine, "not your live claim")
        need(e.get("commit") and e.get("evidence"), "needs commit and evidence")
        st.update(state="in_review", commit=e["commit"], evidence=e["evidence"])
    elif t == "accept":
        need(s == "in_review", "not in review")
        need(e["agent"] != st["holder"], "reviewer must differ from holder")
        need(e.get("note"), "needs reviewer note")
        need(not any(run["worker"] == e["agent"] and run["parent_claim"] == st["claim"]
                     for run in st.get("sessions", {}).values()), "reviewer participated in the claim")
        need(e.get("commit") == st["commit"], "accepted commit differs from submitted commit")
        st.update(state="accepted", note=e["note"], commit=e["commit"])
    elif t == "reject":
        need(s == "in_review", "not in review")
        need(e["agent"] != st["holder"] and e.get("reason"), "needs another reviewer and a reason")
        st.update(state="claimed")
    elif t == "block":
        need(s in ("claimed", "in_review") and mine, "not your live claim")
        need(e.get("reason"), "needs a named blocker, owner and expiry")
        st.update(state="blocked", prior=s, blocked_reason=e["reason"])
    elif t == "unblock":
        need(s == "blocked" and mine, "not your blocked claim")
        st.update(state=st["prior"], blocked_reason=None)
    elif t == "release":
        need(not any(run["state"] == "active" and run["parent_claim"] == st["claim"]
                     for run in st.get("sessions", {}).values()),
             "close active work sessions before release")
        need(s in ("claimed", "blocked"), "nothing to release")
        if not mine and not e.get("override"):
            need(age_hours(st["last"], datetime.datetime.strptime(e["ts"], FMT)) >= STALE_HOURS,
                 "not yours and not stale")
        need(e.get("reason"), "needs a reason")
        st.update(state="proposed", holder=None, claim=None, job=None, since=None, blocked_reason=None)
    elif t == "reopen":
        need(s == "accepted" and e.get("reason"), "needs an accepted slice and a reason")
        st.update(state="proposed", holder=None, claim=None, job=None, since=None, commit=None,
                  blocked_reason=None)
    elif t.startswith("session-"):
        load_sibling("slice_session_state").apply(st, e, part)
    else:
        raise Refused(1, "unknown event %s" % t)
    st["last"] = e["ts"]


def resolve(reg, sid):
    if sid in reg:
        return sid
    for k, r in reg.items():
        if r.get("alias") == sid:
            return k
    raise Refused(2, "no slice %s in registry" % sid)


def unmet(reg, states, key):
    r = reg[key]
    return [d for d in r.get("depends_on", []) if states[d]["state"] != "accepted"] + r.get("blocked_on", [])


def ready(reg, states):
    return [k for k in reg if states[k]["state"] == "proposed" and not unmet(reg, states, k)]


def board(reg, states):
    rows = ["# Slice board (generated by %s; do not edit)" % VERSION, "",
            "| Slice | Alias | State | Holder | Job | Since (UTC) | Waiting on |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for k, r in reg.items():
        st = states[k]
        wait = ", ".join(unmet(reg, states, k)) if st["state"] == "proposed" else ""
        if st["state"] == "blocked":
            wait = st.get("blocked_reason") or ""
        rows.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            k, r.get("alias", ""), st["state"], st["holder"] or "", st["job"] or "", st["since"] or "", wait))
    return "\n".join(rows) + "\n"


def line(reg, states, key):
    st, at = states[key], now()
    s = "%s %s %s" % (key, reg[key].get("alias", ""), st["state"])
    if st["holder"]:
        s += " by %s job=%s, last activity %.1fh ago" % (st["holder"], st["job"] or "-", age_hours(st["last"], at))
        if st["state"] in ("claimed", "blocked") and age_hours(st["last"], at) >= STALE_HOURS:
            s += " STALE"
    elif unmet(reg, states, key) and st["state"] == "proposed":
        s += " waiting on " + ", ".join(unmet(reg, states, key))
    return s


# ---------- claim handle kept inside .git, never committed ----------
def handle_path(key):
    d = os.path.join(git("rev-parse", "--absolute-git-dir").stdout.strip(), "slice-claims")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, key)


def my_claim(a, key):
    if a.claim:
        return a.claim
    try:
        with open(handle_path(key)) as f:
            return f.read().strip()
    except OSError:
        return None


def ev(a, key, type_, **extra):
    e = {"type": type_, "slice": key, "agent": a.agent, "ts": now().strftime(FMT)}
    e.update({k: v for k, v in extra.items() if v})
    return e


def load_sibling(name):
    """Load a named sibling without trusting the caller's Python import path."""
    if name in sys.modules:
        return sys.modules[name]
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().with_name(name + ".py")
    if path.is_file():
        spec = importlib.util.spec_from_file_location(name, str(path))
        module = importlib.util.module_from_spec(spec)
    else:
        import types
        text = git("show", "origin/main:scripts/%s.py" % name).stdout
        module = types.ModuleType(name)
        module.__file__ = "origin/main:scripts/%s.py" % name
    sys.modules[name] = module
    try:
        if path.is_file():
            spec.loader.exec_module(module)
        else:
            exec(compile(text, module.__file__, "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _route():
    # This bootstrap must also work when v1 itself was piped on stdin.
    return load_sibling("slice_bridge").load("slice_routing")


def do_claim(led, a):
    return _route().claim(led, a)


def change(led, a, type_, **extra):
    return _route().change(led, a, type_, **extra)


def do_run(led, a):
    return _route().run(led, a)


def check(led):
    """Gate. Replays the ledger; 0 OK, 1 FAIL, 3 NOT_RUN (only when there is no registry)."""
    def report(result, detail):
        print("gate-report: claim-ledger %s \u2014 %s" % (result, detail))

    try:
        led.fetch()
        reg = led.registry()
        if reg is None:
            report("NOT_RUN", "0 checked; no slice registry")
            return 3
        tip = led.tip()
        if tip is None:
            raise Refused(1, "registry exists but the claim ref is missing")
        if git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
            raise Refused(1, "shallow clone; check out with full history")
        findings = []
        for k, r in reg.items():
            findings += ["%s depends on unknown %s" % (k, d) for d in r.get("depends_on", []) if d not in reg]
        files = git("ls-tree", "-r", "--name-only", tip, "events").stdout.split()
        findings += ["%s: slice removed from registry" % f for f in files if f[7:-6] not in reg]
        events = []
        for k in reg:
            events += [(e["ts"], k, i, e) for i, e in enumerate(led.events(tip, k))]
        # replay in ledger commit order so dependency state is what it was at claim time
        order = git("log", "--reverse", "--format=%H", tip).stdout.split()
        states = {k: baseline(v) for k, v in reg.items()}
        seen = {}
        for c in order:
            if len(git("rev-list", "--parents", "-n1", c).stdout.split()) > 2:
                findings.append("ledger has a merge commit %s" % c[:8])
            changed = git("diff-tree", "--root", "--no-commit-id", "--name-only", "-r", c, "--", "events").stdout.split()
            for f in changed:
                k = f[7:-6]
                got = led.events(c, k)
                old = seen.get(k, [])
                if got[:len(old)] != old:
                    findings.append("%s: history rewritten in %s" % (k, c[:8]))
                seen[k] = got
                for e in got[len(old):]:
                    if k not in reg:
                        continue
                    if e["type"] == "claim" and unmet(reg, states, k):
                        findings.append("%s claimed with unmet %s" % (k, unmet(reg, states, k)))
                    if age_hours(e["ts"], now()) < -0.25:
                        findings.append("%s: event dated in the future" % k)
                    try:
                        apply_event(states[k], e)
                    except Refused as exc:
                        findings.append(str(exc))
        for k, st in states.items():
            if st["state"] == "accepted":
                where = "%s/%s" % (led.remote, reg[k].get("integration", led.default))
                if not st["commit"] or git("merge-base", "--is-ancestor", st["commit"], where, ok=False).returncode:
                    findings.append("%s: accepted commit not on %s" % (k, where))
                elif not st["note"] or git("cat-file", "-e", "%s:%s" % (st["commit"], st["note"]), ok=False).returncode:
                    findings.append("%s: reviewer note missing at accepted commit" % k)
        for f in findings:
            print("[claim-ledger] " + f, file=sys.stderr)
        report("FAIL" if findings else "OK", "%d checked; %d finding(s); tip %s" % (len(reg) + len(events), len(findings), tip[:12]))
        return 1 if findings else 0
    except (Refused, ValueError, KeyError) as exc:
        report("FAIL", "0 checked; %s" % exc)
        return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--default-branch", default="main")
    ap.add_argument("--registry-ref", help="read the registry from this ref (CI: HEAD)")
    ap.add_argument("--registry", default=REGISTRY, help="registry path inside the repo")
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("init", "next", "check"):
        sub.add_parser(name)
    for name in ("status", "board"):
        p = sub.add_parser(name)
        p.add_argument("slice", nargs="?")
        p.add_argument("--json", action="store_true")
    for name in ("claim", "heartbeat", "submit", "accept", "reject", "block", "unblock", "release", "reopen", "run"):
        p = sub.add_parser(name)
        p.add_argument("slice")
        p.add_argument("--agent", default=os.environ.get("SLICE_AGENT"))
        p.add_argument("--claim", default=os.environ.get("SLICE_CLAIM"))
        if name in ("claim", "run"):
            p.add_argument("--operator")
            p.add_argument("--job", required=name == "run")
        if name in ("submit", "accept"):
            p.add_argument("--commit")
        if name in ("submit", "run"):
            p.add_argument("--evidence", nargs="+", required=name == "submit")
        if name == "accept":
            p.add_argument("--note", required=True)
        if name in ("reject", "block", "release", "reopen"):
            p.add_argument("--reason", required=True)
        if name == "run":
            p.add_argument("--heartbeat-minutes", type=float, default=15)
            p.add_argument("--on-success", choices=("release", "submit"), default="release")
            p.add_argument("--log")
    argv = list(sys.argv[1:] if argv is None else argv)
    tail = []
    if "--" in argv:
        i = argv.index("--")
        argv, tail = argv[:i], argv[i + 1:]
    a = ap.parse_args(argv)
    a.cmd = tail
    led = Ledger(a)
    c = a.command
    try:
        if c == "check":
            return check(led)
        if hasattr(a, "agent") and not a.agent:
            raise Refused(2, "need --agent (or SLICE_AGENT)")
        if c == "init":
            led.fetch()
            reg = led.registry()
            if reg is None:
                raise Refused(3, "commit the registry to the default branch first")
            if led.tip():
                print("ledger already initialised")
                return 0
            commit = led.write(None, reg, None, None, "init claim ledger")
            git("push", "--quiet", led.remote, "%s:%s" % (commit, REF))
            verify_push(led.remote, commit)
            git("update-ref", REF, commit)
            print("claim ledger initialised")
        elif c in ("status", "board", "next"):
            led.fetch()
            reg, tip = led.registry(), led.tip()
            if reg is None or tip is None:
                raise Refused(3 if reg is None else 12, "no registry" if reg is None else "no claim ref")
            parts_path = os.path.join(os.path.dirname(led.path), "partitions.jsonl")
            if not git("show", "%s:%s" % (led.registry_ref, parts_path), ok=False).returncode:
                part_tool = load_sibling("slice_partitions")
                store = part_tool.Store(led)
                reg, parts, disp = store.meta()
                parents, states = store.all_states(tip, reg, parts)
                if c == "next":
                    print(_route().next_units(led, a))
                elif a.json:
                    keys = [resolve(reg, a.slice)] if a.slice else list(reg)
                    print(json.dumps({k: dict(parents[k], alias=reg[k].get("alias"))
                                      for k in keys}, indent=2))
                elif a.slice:
                    print(line(reg, parents, resolve(reg, a.slice)))
                elif c == "board":
                    print(board(reg, parents), end="")
                    print(part_tool.board(reg, parts, parents, states), end="")
                else:
                    print("\n".join("%s %s %s" % (pt, parts[pt]["title"], states[pt]["state"])
                                    for pt in parts if states[pt]["holder"]
                                    and states[pt]["state"] != "accepted") or "no live claims")
                return 0
            states = led.states(tip, reg)
            if c == "next":
                print(_route().next_units(led, a))
            elif a.json:
                keys = [resolve(reg, a.slice)] if a.slice else list(reg)
                print(json.dumps({k: dict(states[k], alias=reg[k].get("alias")) for k in keys}, indent=2))
            elif a.slice:
                print(line(reg, states, resolve(reg, a.slice)))
            elif c == "board":
                print(board(reg, states), end="")
            else:
                print("\n".join(line(reg, states, k) for k in reg if states[k]["holder"] and states[k]["state"] != "accepted") or "no live claims")
        else:
            raise Refused(2, "%s is a retired slice-level command; partition claims use "
                             "scripts/slice_partitions.py %s PT-nnnn" % (c, c))
        return 0
    except Refused as exc:
        print("refused: %s" % exc, file=sys.stderr)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())

"""Route the v1 command surface to v2 partition-aware lifecycle operations.

Unpartitioned registries retain the v1 behavior. On a partitioned registry,
whole-stage claims become integration claims and PT commands use v2 state.
"""
import datetime
import os
import subprocess
import sys
import tempfile
import time
import uuid

from slice_bridge import load

ledger = load("slice_ledger")


def _helper(args):
    led = ledger.Ledger(args)
    reg_path = "%s/partitions.jsonl" % os.path.dirname(led.path)
    if ledger.git("show", "%s:%s" % (led.registry_ref, reg_path), ok=False).returncode:
        return None
    return load("slice_partitions")


def next_units(led, args):
    partitions = _helper(args)
    if partitions:
        return partitions.next_units(partitions.Store(args))
    led.fetch()
    reg, tip = led.registry(), led.tip()
    if reg is None or tip is None:
        raise ledger.Refused(3, "no registry or ledger")
    states = led.states(tip, reg)
    return "\n".join(ledger.line(reg, states, k) for k in ledger.ready(reg, states)) or "nothing is claimable"


def claim(led, args):
    led.fetch()
    partitions = _helper(args)
    if partitions:
        store = partitions.Store(args)
        _, parts, _ = store.meta()
        if args.slice in parts:
            args.partition = args.slice
            return partitions.do_claim(store, args)
        sid = ledger.resolve(led.registry() or {}, args.slice)
        if any(p["slice"] == sid for p in parts.values()):
            args.slice = sid
            return partitions.integration(store, args)
    cid = uuid.uuid4().hex[:12]

    def build(st, states, reg, key):
        if st["state"] != "proposed":
            raise ledger.Refused(10, ledger.line(reg, states, key))
        missing = ledger.unmet(reg, states, key)
        if missing:
            raise ledger.Refused(11, "%s blocked, waiting on %s" % (key, ", ".join(missing)))
        return ledger.ev(args, key, "claim", claim=cid, operator=args.operator, job=args.job)

    key, _ = led.transact(args.slice, build)
    with open(ledger.handle_path(key), "w") as f:
        f.write(cid)
    return key, cid


def change(led, args, type_, **extra):
    led.fetch()
    partitions = _helper(args)
    if partitions:
        store = partitions.Store(args)
        _, parts, _ = store.meta()
        if args.slice in parts:
            args.partition = args.slice
            for field in ("commit", "evidence", "note", "reason"):
                setattr(args, field, extra.get(field))
            return args.slice, partitions.change(store, args, type_)

    def build(st, states, reg, key):
        fields = dict(extra, claim=ledger.my_claim(args, key))
        if type_ in ("accept", "reject", "reopen"):
            fields.pop("claim")
        if type_ in ("submit", "accept"):
            if type_ == "accept":
                if st["state"] != "in_review" or not st.get("commit"):
                    raise ledger.Refused(1, "%s is not in review with a submitted commit" % key)
                if fields.get("commit") and fields["commit"] != st["commit"]:
                    raise ledger.Refused(1, "accept must name the submitted commit %s" % st["commit"][:12])
                fields["commit"] = st["commit"]
            sha = ledger.git("rev-parse", "--verify", (fields.get("commit") or "HEAD") + "^{commit}").stdout.strip()
            fields["commit"] = sha
            where = "%s/%s" % (led.remote, reg[key].get("integration", led.default))
            if type_ == "submit" and not ledger.git("branch", "-r", "--contains", sha).stdout.strip():
                raise ledger.Refused(1, "commit %s is not pushed" % sha[:8])
            if type_ == "accept":
                if ledger.git("merge-base", "--is-ancestor", sha, where, ok=False).returncode:
                    raise ledger.Refused(1, "commit %s is not on %s yet" % (sha[:8], where))
                for path in [fields.get("note")] + st["evidence"]:
                    if not path or ledger.git("cat-file", "-e", "%s:%s" % (sha, path), ok=False).returncode:
                        raise ledger.Refused(1, "%s does not exist at %s" % (path, sha[:8]))
        if partitions and any(p["slice"] == key for p in parts.values()):
            parent = store.parent_state(led.tip(), reg)[key]
            store_module = load("slice_partition_store")
            store_module.guard_integration(
                store, key, parent, type_,
                commit=fields.get("commit") if type_ in ("submit", "accept") else None,
                reviewer=args.agent if type_ == "accept" else None)
        return ledger.ev(args, key, type_, **fields)

    return led.transact(args.slice, build)


def handed_in(led, args, key, cid):
    led.fetch()
    tip = led.tip()
    partitions = _helper(args)
    if key.startswith("PT-") and partitions:
        st = partitions.Store(args).part_state(tip, key)
    else:
        st = led.states(tip, led.registry())[key]
    return st["claim"] == cid and st["state"] in ("in_review", "accepted")


def run(led, args):
    """Claim, run one command, and release or submit. Used by cron-style jobs."""
    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if not cmd:
        raise ledger.Refused(2, "run needs: -- command ...")
    try:
        key, cid = claim(led, args)
    except ledger.Refused as exc:
        print("SLICE %s job=%s NOT STARTED (exit %d): %s" % (args.slice, args.job, exc.code, exc))
        return exc.code
    args.slice, args.claim = key, cid
    log = args.log or os.path.join(tempfile.gettempdir(), "slice-%s-%s.log" % (key, cid))
    environment = dict(os.environ, SLICE_ID=key, SLICE_CLAIM=cid, SLICE_AGENT=args.agent)
    if key.startswith("PT-"):
        _, parts, _ = load("slice_partitions").Store(args).meta()
        environment.update(SLICE_ID=parts[key]["slice"], PARTITION_ID=key)

    def stop(signum, frame):
        raise KeyboardInterrupt

    ledger.signal.signal(ledger.signal.SIGTERM, stop)
    rc, why, child = 1, "wrapper interrupted", None
    try:
        with open(log, "a") as out:
            child = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT,
                                     preexec_fn=os.setpgrp, env=environment)
        beat, submitted = time.time(), False
        while child.poll() is None:
            time.sleep(1)
            if not submitted and time.time() - beat >= args.heartbeat_minutes * 60:
                beat = time.time()
                try:
                    change(led, args, "heartbeat")
                except ledger.Refused as exc:
                    if exc.code == 1:
                        submitted = handed_in(led, args, key, cid)
                        if not submitted:
                            raise
                    print("heartbeat not sent: %s" % exc, file=sys.stderr)
        rc, why = child.returncode, "command exit %d" % child.returncode
    except KeyboardInterrupt:
        rc = 143
    except ledger.Refused as exc:
        rc, why = exc.code, "claim lost: %s" % exc
    finally:
        if child and child.poll() is None:
            os.killpg(child.pid, ledger.signal.SIGKILL)
    try:
        if handed_in(led, args, key, cid):
            pass
        elif rc == 0 and args.on_success == "submit":
            change(led, args, "submit", commit="HEAD", evidence=args.evidence)
        else:
            change(led, args, "release", reason="job %s: %s" % (args.job, why))
    except ledger.Refused as exc:
        print("SLICE %s job=%s: work ended (%s) but ledger update FAILED: %s. Log: %s" % (
            key, args.job, why, exc, log))
        return rc or exc.code
    print("NO_REPLY" if rc == 0 else "SLICE %s job=%s FAILED: %s. Claim released. Log: %s" % (
        key, args.job, why, log))
    return rc

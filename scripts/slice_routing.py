"""Route the slice_ledger command surface to the partition claim lifecycle.

Only a partition (PT-nnnn) is claimable. A slice-level id is refused with a
pointer to partition claims; a slice's own state is derived, never claimed.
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
        raise ledger.Refused(3, "no partition scopes published; run setup on main first")
    return load("slice_partitions")


def next_units(led, args):
    partitions = _helper(args)
    return partitions.next_units(partitions.Store(args))


def claim(led, args):
    led.fetch()
    partitions = _helper(args)
    store = partitions.Store(args)
    _, parts, _ = store.meta()
    if args.slice not in parts:
        raise ledger.Refused(2, "only a partition (PT-nnnn) is claimable; %s is not a partition" % args.slice)
    args.partition = args.slice
    return partitions.do_claim(store, args)


def change(led, args, type_, **extra):
    led.fetch()
    partitions = _helper(args)
    store = partitions.Store(args)
    _, parts, _ = store.meta()
    if args.slice not in parts:
        raise ledger.Refused(2, "only a partition (PT-nnnn) is claimable; %s is not a partition" % args.slice)
    args.partition = args.slice
    for field in ("commit", "evidence", "note", "reason"):
        setattr(args, field, extra.get(field))
    return args.slice, partitions.change(store, args, type_)


def handed_in(led, args, key, cid):
    led.fetch()
    tip = led.tip()
    st = load("slice_partitions").Store(args).part_state(tip, key)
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

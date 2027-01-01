#!/usr/bin/env python3
"""Human and agent interface for collaborative slice workflows.

Run from a consumer checkout after installing DevGate under .devgate. JSON is
printed to stdout by default; use --human before status/next for boards or IDs.
An agent name is an audit label, not an identity or authorization credential.
Checkout reserves a partition and opens work/<UTC date>-<claimed id>-<claim
handle>. Check-in pushes and submits; it never accepts. Finish-work lands and
retires the branch; retire-work closes a landed or abandoned one.
"""
# spec: collab-checkin-01, collab-status-01
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from collaboration_sessions import add_arguments as add_session_arguments, run_session

SOURCE = Path(__file__).resolve().parent
RESULT = "devgate.collaboration.result/v1"


class Usage(Exception):
    pass


class Failure(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Usage(message)


def emit(operation, code, data=None, message=None):
    row = {"schema": RESULT, "ok": code == 0, "operation": operation}
    if code:
        row["exit_code"] = code
    if message:
        row["message"] = message
    if data:
        row.update(data)
    print(json.dumps(row, indent=2, sort_keys=True))
    return code


def invoke(operation, command, cwd=None, data=None):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode:
        message = result.stderr.strip() or result.stdout.strip() or "operation failed"
        raise Failure(result.returncode, message)
    return emit(operation, 0, data=data, message=result.stdout.strip())


def git(cwd, *args):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode:
        raise Failure(1, result.stderr.strip() or "git %s failed" % args[0])
    return result.stdout.strip()


def protocol(operation, tool, *args, data=None):
    return invoke(operation, [sys.executable, "-B", str(SOURCE / tool), *args], data=data)


def json_protocol(operation, tool, *args):
    value = read_json(tool, *args)
    if not isinstance(value, dict):
        raise Failure(1, "protocol returned a non-object JSON result")
    if operation == "next":
        if not isinstance(value.get("claimable"), list):
            raise Failure(1, "protocol response lacks the candidate list")
        return emit(operation, 0, data={"claimable": value["claimable"]})
    if not (value.get("schema") == "devgate.collaboration.status/v1" or
            isinstance(value.get("id"), str) and isinstance(value.get("slice"), str)):
        raise Failure(1, "protocol returned an incompatible status schema")
    return emit(operation, 0, data={"status": value})


def claim_file(root, unit):
    path = Path(git(root, "rev-parse", "--git-path", "slice-claims/" + unit))
    return path if path.is_absolute() else root / path


def read_json(tool, *args):
    result = subprocess.run([sys.executable, "-B", str(SOURCE / tool), *args],
                            capture_output=True, text=True, check=False)
    if result.returncode:
        raise Failure(result.returncode, result.stderr.strip() or result.stdout.strip())
    try:
        return json.loads(result.stdout)
    except ValueError as exc:
        raise Failure(1, "protocol returned invalid JSON: %s" % exc)


def canonical_unit(root, unit):
    """Resolve a PT-nnnn or a partition alias to the canonical partition id."""
    if re.fullmatch(r"PT-[0-9]{4}", unit or ""):
        return unit
    rows = [json.loads(line) for line in git(
        root, "show", "origin/main:openspec/slices/partitions.jsonl").splitlines() if line]
    matches = [row["id"] for row in rows if unit in (row["id"], row.get("alias"))]
    if len(matches) != 1:
        raise Failure(2, "only a partition (PT-nnnn) is claimable; cannot resolve %s" % unit)
    return matches[0]


def checkin(args):
    unit = args.unit
    root = Path(git(".", "rev-parse", "--show-toplevel"))
    branch = git(root, "branch", "--show-current")
    if not re.fullmatch(r"PT-[0-9]{4}", unit or ""):
        raise Usage("check-in requires a partition (PT-nnnn) ID; slice claims are retired")
    if not branch.startswith("work/"):
        raise Failure(2, "check in from a work/ branch created by checkout, not the integration branch")
    if git(root, "status", "--porcelain"):
        raise Failure(2, "commit all intended work and remove untracked files before check-in")
    try:
        claim = claim_file(root, unit).read_text(encoding="utf-8").strip()
    except OSError:
        raise Failure(2, "no readable local claim handle; check out this partition in this checkout")
    if not re.fullmatch(r"[0-9a-f]{12}", claim):
        raise Failure(2, "no valid local claim handle; check out this partition in this checkout")
    revision = git(root, "rev-parse", "HEAD^{commit}")
    # spec: collab-paths-01
    expected = claim_file(root, unit).with_suffix('.branch')
    if not expected.is_file() or expected.read_text().strip() != branch:
        raise Failure(1, 'branch does not match the claim checkout; nothing pushed')
    ref = "refs/heads/" + branch
    git(root, "push", "origin", ref + ":" + ref)
    observed = git(root, "ls-remote", "--heads", "origin", ref).split()
    if len(observed) != 2 or observed[0] != revision or observed[1] != ref:
        raise Failure(1, "remote work branch verification failed; nothing was submitted")
    return protocol("check-in", "slice_partitions.py", "submit", unit, "--agent", args.agent,
                    "--commit", revision, "--evidence", *args.evidence,
                    data={"unit": unit, "branch": branch, "commit": revision,
                          "state": "in_review", "review": "independent",
                          "merged": False, "pushed_ref_verified": True})


def checkout(args):
    command = ["bash", str(SOURCE / "collaboration_claim.sh"),
               args.unit, "--agent", args.agent]
    for name in ("operator", "job"):
        value = getattr(args, name)
        if value:
            command += ["--" + name, value]
    root = Path(git(".", "rev-parse", "--show-toplevel"))
    result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    if result.returncode:
        raise Failure(result.returncode, result.stderr.strip() or result.stdout.strip() +
                      "\nInspect status before retrying: a claim may already exist.")
    branch = git(root, "branch", "--show-current")
    unit = canonical_unit(root, args.unit)
    data = {"unit": unit, "branch": branch, "state": "claimed",
            "claim_file": str(claim_file(root, unit))}
    if unit.startswith("PT-"):
        data["partition"] = read_json("slice_partitions.py", "status", unit, "--json")
    return emit("checkout", 0, data=data, message=result.stdout.strip())


def parser():
    top = Parser(description=__doc__)
    top.add_argument("--human", action="store_true", help="human output for status/next")
    sub = top.add_subparsers(dest="command", required=True)
    for name in ("next", "status", "check", "init"):
        p = sub.add_parser(name)
        if name == "status":
            p.add_argument("unit", nargs="?")
    p = sub.add_parser("checkout",
                       help="claim a partition and open its dated, unique work/ branch")
    p.add_argument("unit", help="PT-nnnn or a partition alias")
    for name in ("agent", "operator", "job"):
        p.add_argument("--" + name, default=os.environ.get("SLICE_AGENT") if name == "agent" else None,
                       required=name == "agent" and not os.environ.get("SLICE_AGENT"))
    p = sub.add_parser("check-in", help="push work/ and submit HEAD for independent review")
    p.add_argument("unit")
    p.add_argument("--agent", default=os.environ.get("SLICE_AGENT"), required=True)
    p.add_argument("--evidence", nargs="+", required=True)
    for name in ("accept", "reject"):
        p = sub.add_parser(name, help="independent reviewer operation")
        p.add_argument("unit")
        p.add_argument("--agent", required=True)
        p.add_argument("--commit") if name == "accept" else None
        p.add_argument("--note" if name == "accept" else "--reason", required=True)
    for name in ("heartbeat", "release", "block", "unblock"):
        p = sub.add_parser(name)
        p.add_argument("unit")
        p.add_argument("--agent", default=os.environ.get("SLICE_AGENT"),
                       required=not os.environ.get("SLICE_AGENT"))
        if name in ("release", "block"):
            p.add_argument("--reason", required=True)
        if name == "release":
            p.add_argument("--override", action="store_true",
                           help="lead override: release another holder's claim before the stale threshold")
    add_session_arguments(sub, os.environ.get("SLICE_AGENT"))
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    operation = args.command
    if operation.startswith("agent-"):
        operation = "session-" + operation[len("agent-"):]
    try:
        if operation.startswith("session-"):
            return run_session(args, operation, emit, read_json)
        if operation == "checkout":
            return checkout(args)
        if operation == "check-in":
            return checkin(args)
        if operation == "next":
            return (invoke(operation, [sys.executable, "-B", str(SOURCE / "slice_partitions.py"), "next"])
                    if args.human else json_protocol(operation, "slice_partitions.py", "next", "--json"))
        if operation == "status":
            if args.human:
                command = [sys.executable, "-B", str(SOURCE / (
                    "slice_partitions.py" if args.unit else "slice_status.py"))]
                command += ["status", args.unit] if args.unit else ["board"]
                return invoke(operation, command)
            arguments = ["status", args.unit, "--json"] if args.unit else ["status", "--json"]
            return json_protocol(operation, "slice_partitions.py", *arguments)
        if operation in ("check", "init"):
            return protocol(operation, "slice_partitions.py", operation)
        tool = "slice_partitions.py"
        extra = []
        for name in ("commit", "note", "reason"):
            value = getattr(args, name, None)
            if value:
                extra += ["--" + name, value]
        if getattr(args, "override", False):
            extra += ["--override"]
        return protocol(operation, tool, operation, args.unit, "--agent", args.agent, *extra)
    except Usage as exc:
        return emit(operation, 2, message=str(exc))
    except (KeyError, TypeError) as exc:
        return emit(operation, 1, message="protocol data error: %s" % exc)
    except (Failure, OSError, ValueError) as exc:
        return emit(operation, getattr(exc, "code", 1), message=str(exc))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Usage as exc:
        sys.exit(emit("parse", 2, message=str(exc)))

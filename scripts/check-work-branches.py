#!/usr/bin/env python3
# spec: collab-branch-01, collab-recover-01
"""check-work-branches.py — no work branch is left open without a live claim.

Gate id: work-branches. Emits the uniform gate-report line.

Checks, for every branch under refs/heads/work/* on origin:
  * the name is dated: work/YYYY-MM-DD-<label>
  * a claim branch is work/<date>-<claimed partition>-<claim handle>; the claim
    ledger must show that claim live (claimed, in_review or blocked) under it
  * a tip already contained in origin/main is landed and must be retired
  * an unlanded branch is stale ten days after the date in its name

Branches outside work/ are not this gate's business. It reads the remote and
the ledger; it deletes, pushes and rewrites nothing. The fix for every finding
is scripts/finish-work.sh (land it) or scripts/retire-work.sh (close it).

Exit: 0 OK, 1 findings, 3 NOT_RUN (origin unreachable). Findings name the
branch and its tip, never a secret.
Usage: check-work-branches.py [--repo DIR] [--stale-days N]
       check-work-branches.py [--repo DIR] --recover [FULL_COMMIT ...]
Recovery checks named body revisions, or discovers unreachable local commits
when none are supplied. Any branch or tag on origin can retain a revision.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

GATE = "work-branches"
CLAIM_REF = "refs/claims/ledger"
DATED = re.compile(r"^work/(\d{4}-\d{2}-\d{2})-([a-z0-9][a-z0-9-]*)$")
# Only a partition (PT) claim names a branch this way; other labels are plain
# dated work even when they end in digits. Slice claims are retired.
CLAIMED = re.compile(r"^(?:.*-)?(pt)-(\d{4})-([0-9a-f]{12})$")
LIVE = ("claimed", "in_review", "blocked")
DEFAULT_STALE_DAYS = 10


class Refused(Exception):
    pass


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if done.returncode:
        raise Refused(done.stderr.strip()[:200] or "git %s failed" % args[0])
    return done.stdout


def parse_date(stamp: str) -> datetime.date:
    try:
        return datetime.date.fromisoformat(stamp)
    except ValueError as exc:
        raise Refused("not a calendar date") from exc


def claim_name(label: str) -> tuple[str, str] | None:
    """The unit id and claim handle a label encodes, or None for other work."""
    found = CLAIMED.match(label)
    if not found:
        return None
    return "%s-%s" % (found.group(1).upper(), found.group(2)), found.group(3)


def claim_state(root: Path, unit: str) -> dict:
    done = subprocess.run([sys.executable, "-B", str(root / "scripts" / "collaboration.py"),
                           "status", unit], cwd=root, capture_output=True, text=True)
    if done.returncode:
        raise Refused("claim state unreadable")
    try:
        return json.loads(done.stdout)["status"]
    except (ValueError, KeyError, TypeError) as exc:
        raise Refused("claim state unreadable") from exc


def check(root: Path, stale_days: int = DEFAULT_STALE_DAYS) -> tuple[int, list[str], str]:
    root = root.resolve()
    try:
        heads = git(root, "ls-remote", "--heads", "origin").splitlines()
    except Refused as exc:
        return 3, [], "gate-report: %s NOT_RUN — 0 checked; origin unreachable (%s)" % (GATE, exc)
    tips = {}
    for row in heads:
        sha, _, ref = row.partition("\t")
        tips[ref] = sha
    if "refs/heads/main" not in tips:
        return 3, [], "gate-report: %s NOT_RUN — 0 checked; origin has no main" % GATE
    git(root, "fetch", "-q", "origin",
        "refs/heads/main:refs/remotes/origin/main",
        "+refs/heads/work/*:refs/remotes/origin/work/*")
    # The claim ref is fetched explicitly; an absent one is normal before init.
    subprocess.run(["git", "fetch", "-q", "origin", "+%s:%s" % (CLAIM_REF, CLAIM_REF)],
                   cwd=root, capture_output=True)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    findings: list[str] = []
    live = 0
    names = sorted(ref for ref in tips if ref.startswith("refs/heads/work/"))
    for ref in names:
        name = ref[len("refs/heads/"):]
        tip = tips[ref]
        close = "bash scripts/retire-work.sh %s %s" % (name, tip)
        landed = subprocess.run(["git", "merge-base", "--is-ancestor", tip, "origin/main"],
                               cwd=root, capture_output=True).returncode == 0
        dated = DATED.match(name)
        if not dated:
            findings.append("%s %s: undated name; a work branch is work/YYYY-MM-DD-<label>" % (name, tip))
        else:
            try:
                opened = parse_date(dated.group(1))
            except Refused:
                opened = None
                findings.append("%s %s: name carries no calendar date" % (name, tip))
            unit_handle = claim_name(dated.group(2))
            if unit_handle:
                unit, handle = unit_handle
                try:
                    state = claim_state(root, unit)
                    if state.get("state") in LIVE and state.get("claim") == handle:
                        live += 1
                    else:
                        findings.append(
                            "%s %s: claim %s on %s is %s, not live; land it or %s --abandon" % (
                                name, tip, handle, unit, state.get("state"), close))
                except Refused:
                    findings.append("%s %s: ledger state of %s unreadable" % (name, tip, unit))
        if landed:
            findings.append("%s %s: landed in origin/main and still open; %s" % (name, tip, close))
        elif dated and opened and (today - opened).days > stale_days:
            findings.append("%s %s: opened %s and unlanded for more than %d days; land it, "
                             "re-cut it from current main, or %s --abandon"
                             % (name, tip, opened, stale_days, close))
    checked = len(names)
    if findings:
        return 1, findings, "gate-report: %s FAIL — %d checked; %d finding(s), %d open with a live claim" % (
            GATE, checked, len(findings), live)
    return 0, [], "gate-report: %s OK — %d checked; %d open with a live claim, none landed or stale" % (
        GATE, checked, live)


def recover(root: Path, candidates: list[str]) -> tuple[int, list[str], str]:
    """Find body revisions absent from every published branch and tag."""
    if not candidates:
        inventory = git(root, "fsck", "--full", "--unreachable", "--no-reflogs", "--no-progress")
        candidates = [line.split()[2] for line in inventory.splitlines()
                      if line.startswith("unreachable commit ")]
    if not candidates:
        return 3, [], "gate-report: work-branches NOT_RUN — 0 checked; no recovery candidates"
    commits = set(candidates)
    for sha in commits:
        if not re.fullmatch(r"[0-9a-f]{40}", sha) or git(root, "cat-file", "-t", sha).strip() != "commit":
            raise Refused("recovery requires available full commit identities")
    if git(root, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise Refused("full history is required for recovery ancestry checks")
    # Read the advertised tips from origin, including branches outside work/.
    # Local tracking refs may be stale or the local checkout may be narrow.
    advertised = git(root, "ls-remote", "--refs", "--heads", "--tags", "origin")
    reachable_tips = set()
    for line in advertised.splitlines():
        sha, ref = line.split("\t")
        probe = subprocess.run(["git", "cat-file", "-e", sha], cwd=root, capture_output=True)
        if probe.returncode:
            git(root, "fetch", "--quiet", "--no-tags", "origin", ref)
            git(root, "cat-file", "-e", sha)
        # A Git tag may legitimately point to a tree or blob.
        peeled = subprocess.run(["git", "rev-parse", "--verify", sha + "^{commit}"],
                                cwd=root, capture_output=True, text=True)
        if peeled.returncode == 0:
            reachable_tips.add(peeled.stdout.strip())
    if reachable_tips:
        walk = subprocess.run(["git", "rev-list", "--stdin"], cwd=root,
                              input="\n".join(sorted(reachable_tips)) + "\n",
                              text=True, capture_output=True)
        if walk.returncode:
            raise Refused("could not traverse published revisions")
        commits.difference_update(walk.stdout.splitlines())
    findings = [sha + ": open defect; no published branch or tag contains this body"
                for sha in sorted(commits)]
    verdict = "FAIL" if findings else "OK"
    return int(bool(findings)), findings, (
        f"gate-report: work-branches {verdict} — {len(set(candidates))} recovery candidate(s) checked; "
        f"{len(findings)} without a published ref")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".", type=Path)
    parser.add_argument("--stale-days", type=int, default=DEFAULT_STALE_DAYS)
    parser.add_argument("--recover", nargs="*", metavar="FULL_COMMIT")
    args = parser.parse_args(argv)
    if args.stale_days < 1:
        print("check-work-branches: --stale-days must be positive", file=sys.stderr)
        return 2
    try:
        if args.recover is None:
            code, findings, report = check(args.repo, args.stale_days)
        else:
            code, findings, report = recover(args.repo.resolve(), args.recover)
    except Refused as exc:
        code, findings, report = 3, [], "gate-report: %s NOT_RUN — 0 checked; %s" % (GATE, exc)
    for finding in findings:
        print("  " + finding)
    print(report)
    return code


if __name__ == "__main__":
    sys.exit(main())

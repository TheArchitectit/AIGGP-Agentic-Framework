#!/usr/bin/env bash
# secret-scan.sh — the push-path secret gate.
#
#   scripts/secret-scan.sh --tree                 # working tree only
#   scripts/secret-scan.sh --range BEFORE..AFTER  # pushed commits + working tree
#   scripts/secret-scan.sh --all                  # every ref + working tree
#
#   [--repo DIR] [--report FILE]
#
# Exit: 0 clean (scanner ran over the named scope), 1 finding, 2 scanner
# unusable, 3 bad invocation or bad gate configuration.
#
# WHY THIS IS A SCRIPT AND NOT WORKFLOW STEPS
# A scanner that is absent, uninstalled, or invoked wrongly produces no
# findings, and no findings reads as clean. So 0 is reserved for "the scanner
# ran over the scope named in the output and found nothing"; everything else
# that could be mistaken for clean is non-zero. Same rule as run-tests.mjs
# refusing to report success after discovering zero tests.
#
# WHY THE SCOPE IS REQUIRED
# "Did this push add a credential" and "is there a credential anywhere in this
# repository" are different questions with different owners. The push gate
# takes a range and never widens it silently; the sweep is asked for by name.
# The one seam is a first push or a forced update, where the range's base
# commit does not exist — that falls back to the full history and says so,
# because scanning nothing and exiting 0 is the worst reading of it.
#
# WHY NOTHING HERE PRINTS A VALUE
# A scanner that echoes the matched secret into CI logs and uploaded artifacts
# has published it a second time, to a wider audience than the commit did. The
# scanner is always invoked with --redact, and this script never copies the
# report's Secret or Match fields into its own output or its own report — it
# prints rule, path, line, and commit, which is everything needed to find the
# value locally. The scanner's raw report is written into a temporary directory
# that is removed on exit, so no unredacted artifact survives the run.
#
# Dispositions live in .guardrails/secret-allowlist.json: a legacy entry names
# a rule AND a path and carries a reason. A rule alone is not a disposition —
# one entry for one false positive must not immunise a ruleset — and docs are
# not excluded from the scan, because docs are where people paste real
# credentials. A history-only entry may additionally set scope=history and
# must bind the rule, exact path, full 40-character commit_sha, and one or more
# exact lines. A reviewed working-tree artifact may instead set
# scope=working-tree and must bind the rule, canonical path, exact positive
# lines, and the full SHA-256 of the raw bytes currently on disk. History
# entries never cover the working tree; working-tree entries never cover
# history, another path/rule/line, missing or unreadable files, symlinks,
# outside paths, or changed bytes.
#
# WHY THE WORKING TREE IS SCOPED BY CONTRACT
# `gitleaks --no-git` walks the filesystem, so it reports build artifacts as
# repository secrets — measured here on `__pycache__/` bytecode of a test that
# assembles a credential-shaped value at run time, which the compiler constant-
# folds into one literal. Every other gate already skips those trees via
# `.guardrails/scope.json`; this one reads the same file (fw-scope-01) instead
# of importing `gate_common`, because enroll installs it as a single file beside
# the fleet sweep. Only working-tree findings are scoped away: a path in a
# committed tree is repository content even inside a skipped tree.
set -euo pipefail

REPO=""
REPORT=""
SCOPE=""
RANGE=""

die() { echo "[secret-scan] $*" >&2; exit 3; }

while [ $# -gt 0 ]; do
    case "$1" in
        --tree)  [ -z "$SCOPE" ] || die "only one scope may be given"; SCOPE=tree ;;
        --all)   [ -z "$SCOPE" ] || die "only one scope may be given"; SCOPE=all ;;
        --range) [ -z "$SCOPE" ] || die "only one scope may be given"
                 [ $# -ge 2 ] || die "--range needs BASE..HEAD"
                 SCOPE=range; RANGE="$2"; shift ;;
        --repo)  [ $# -ge 2 ] || die "--repo needs a directory"; REPO="$2"; shift ;;
        --report) [ $# -ge 2 ] || die "--report needs a file"; REPORT="$2"; shift ;;
        *) die "unrecognised argument: $1" ;;
    esac
    shift
done

[ -n "$SCOPE" ] || die "no scope given: pass --tree, --range BASE..HEAD, or --all"

# Which scope is a decision, not a default, so it is validated before anything
# expensive or anything that could be mistaken for a result happens.
case "$SCOPE" in
    range)
        case "$RANGE" in *..*) ;; *) die "--range needs BASE..HEAD, got: $RANGE" ;; esac
        BASE="${RANGE%%..*}"
        ;;
esac

if [ -z "$REPO" ]; then
    REPO="$(git rev-parse --show-toplevel 2>/dev/null || true)"
    [ -n "$REPO" ] || die "--repo not given and the working directory is not in a git repository"
fi
[ -d "$REPO" ] || die "--repo is not a directory: $REPO"

MISSING=""
command -v gitleaks >/dev/null 2>&1 || MISSING="gitleaks"
command -v python3  >/dev/null 2>&1 || MISSING="${MISSING:+$MISSING, }python3"
if [ -n "$MISSING" ]; then
    echo "[secret-scan] scanner unusable: not on PATH: $MISSING — install the pinned release; do not skip the scan" >&2
    exit 2
fi

ALLOWLIST="$REPO/.guardrails/secret-allowlist.json"

# spec: scan-history-02
# The allowlist is validated before the scan runs: a gate configured wrongly
# must not spend a scan and then report a finding as if the scan had settled
# anything.
python3 - "$ALLOWLIST" <<'PY'
import hashlib, json, os, posixpath, sys

path = sys.argv[1]
if not os.path.exists(path):
    sys.exit(0)
try:
    doc = json.load(open(path))
except Exception as exc:
    print(f"[secret-scan] allowlist is not valid JSON: {path}: {exc}", file=sys.stderr)
    sys.exit(3)

entries = doc.get("entries") if isinstance(doc, dict) else None
if not isinstance(entries, list):
    print(f"[secret-scan] allowlist must be an object with an 'entries' list: {path}", file=sys.stderr)
    sys.exit(3)

for i, e in enumerate(entries):
    if not isinstance(e, dict):
        print(f"[secret-scan] allowlist entry {i} is not an object", file=sys.stderr)
        sys.exit(3)
    for field in ("rule", "path", "reason"):
        v = e.get(field)
        if not isinstance(v, str) or not v.strip():
            print(f"[secret-scan] allowlist entry {i} is missing {field!r} — "
                  f"a tolerated finding needs a rule, a path, and a reason", file=sys.stderr)
            sys.exit(3)
    if "scope" in e:
        if e.get("scope") not in ("history", "working-tree"):
            print(f"[secret-scan] allowlist entry {i} has an unsupported scope — "
                  "only 'history' or 'working-tree' is allowed", file=sys.stderr)
            sys.exit(3)
        lines = e.get("lines")
        path_value = e.get("path")
        if (not isinstance(path_value, str) or not path_value or
                "\\" in path_value or path_value.startswith("/") or
                path_value.startswith("./") or path_value == "." or
                (len(path_value) > 1 and path_value[1] == ":") or
                posixpath.normpath(path_value) != path_value or
                any(part == ".." for part in path_value.split("/"))):
            print(f"[secret-scan] allowlist {e['scope']} entry {i} needs a canonical repo-relative POSIX path", file=sys.stderr)
            sys.exit(3)
        if not isinstance(lines, list) or not lines or any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in lines):
            print(f"[secret-scan] allowlist {e['scope']} entry {i} needs a non-empty positive lines list", file=sys.stderr)
            sys.exit(3)
        if len(set(lines)) != len(lines):
            print(f"[secret-scan] allowlist {e['scope']} entry {i} has duplicate lines", file=sys.stderr)
            sys.exit(3)
        if e["scope"] == "history":
            sha = e.get("commit_sha")
            if not isinstance(sha, str) or len(sha) != 40 or sha != sha.lower() or any(c not in "0123456789abcdef" for c in sha):
                print(f"[secret-scan] allowlist history entry {i} needs a full lowercase commit_sha", file=sys.stderr)
                sys.exit(3)
            if e.get("commit") is not None:
                print(f"[secret-scan] allowlist history entry {i} must use commit_sha, not legacy commit", file=sys.stderr)
                sys.exit(3)
            if "bytes_sha256" in e:
                print(f"[secret-scan] allowlist history entry {i} cannot carry bytes_sha256", file=sys.stderr)
                sys.exit(3)
        else:
            digest = e.get("bytes_sha256")
            if (not isinstance(digest, str) or len(digest) != 64 or
                    digest != digest.lower() or
                    any(c not in "0123456789abcdef" for c in digest)):
                print(f"[secret-scan] allowlist working-tree entry {i} needs a full lowercase bytes_sha256", file=sys.stderr)
                sys.exit(3)
            if e.get("commit") is not None or e.get("commit_sha") is not None:
                print(f"[secret-scan] allowlist working-tree entry {i} cannot carry commit fields", file=sys.stderr)
                sys.exit(3)
            repo_root = os.path.abspath(os.path.join(os.path.dirname(path), ".."))
            candidate = os.path.abspath(os.path.join(repo_root, *path_value.split("/")))
            real_root = os.path.realpath(repo_root)
            real_candidate = os.path.realpath(candidate)
            expected = os.path.abspath(os.path.join(real_root, *path_value.split("/")))
            try:
                inside = os.path.commonpath((os.path.normcase(real_root), os.path.normcase(real_candidate))) == os.path.normcase(real_root)
            except ValueError:
                inside = False
            if not inside or os.path.normcase(real_candidate) != os.path.normcase(expected):
                print(f"[secret-scan] allowlist working-tree entry {i} needs a regular, non-symlink path inside the repository", file=sys.stderr)
                sys.exit(3)
            if not os.path.isfile(candidate) or os.path.islink(candidate):
                print(f"[secret-scan] allowlist working-tree entry {i} names a missing, unreadable, or symlinked file: {path_value}", file=sys.stderr)
                sys.exit(3)
            try:
                with open(candidate, "rb") as fh:
                    actual = hashlib.sha256(fh.read()).hexdigest()
            except OSError as exc:
                print(f"[secret-scan] allowlist working-tree entry {i} cannot read {path_value}: {exc}", file=sys.stderr)
                sys.exit(3)
            if actual != digest:
                print(f"[secret-scan] allowlist working-tree entry {i} bytes_sha256 does not match observed raw bytes: {path_value}", file=sys.stderr)
                sys.exit(3)
    elif any(k in e for k in ("commit_sha", "lines", "bytes_sha256")):
        print(f"[secret-scan] allowlist entry {i} has partial scoped disposition fields", file=sys.stderr)
        sys.exit(3)

history_keys = []
working_tree_keys = []
for i, e in enumerate(entries):
    if e.get("scope") == "history":
        history_keys.extend((e["rule"], e["path"], e["commit_sha"], line)
                            for line in e["lines"])
    elif e.get("scope") == "working-tree":
        working_tree_keys.extend((e["rule"], e["path"], e["bytes_sha256"], line)
                                  for line in e["lines"])
if len(history_keys) != len(set(history_keys)):
    print("[secret-scan] allowlist contains duplicate history dispositions", file=sys.stderr)
    sys.exit(3)
if len(working_tree_keys) != len(set(working_tree_keys)):
    print("[secret-scan] allowlist contains duplicate working-tree artifact dispositions", file=sys.stderr)
    sys.exit(3)
PY

TMPD="$(mktemp -d)"
# One spelling for every consumer of the report path. On MINGW/MSYS/CYGWIN a
# POSIX temp path is translated for native executables (gitleaks) but not
# inside the "rc:path" argument the summarizer receives, so the scanner wrote
# its report to the translated spelling while the summarizer checked the
# original and counted 0 over real findings - the false green this gate's exit
# contract forbids. cygpath -m hands both consumers one string; POSIX hosts
# keep their native temp dir.
case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
        if command -v cygpath >/dev/null 2>&1; then
            TMPD="$(cygpath -m "$TMPD")"
        fi
        ;;
esac
trap 'rm -rf "$TMPD"' EXIT

# Base-commit fall-back. The range's base may be absent on a first push or a
# forced update; the push payload still carries a `before` of all zeroes there.
HISTORY_MODE="$SCOPE"
if [ "$SCOPE" = range ]; then
    if git -C "$REPO" rev-parse --verify --quiet "${BASE}^{commit}" >/dev/null 2>&1; then
        echo "[secret-scan] scope: commits in $RANGE, plus the working tree"
    else
        echo "[secret-scan] no usable base commit for range '$RANGE' (first push or forced update) — falling back to the full history sweep (--all), plus the working tree"
        HISTORY_MODE=all
    fi
elif [ "$SCOPE" = all ]; then
    echo "[secret-scan] scope: full history (all refs), plus the working tree"
else
    echo "[secret-scan] scope: working tree only"
fi

scan() {  # scan <report-file> <extra args...>
    local out="$1"; shift
    local rc=0
    gitleaks detect --source "$REPO" --redact --report-format json --report-path "$out" "$@" >/dev/null 2>&1 || rc=$?
    printf '%s' "$rc"
}

TREE_RC="$(scan "$TMPD/tree.json" --no-git)"
HIST_RC=0
HIST_JSON=""
if [ "$HISTORY_MODE" != tree ]; then
    if [ "$HISTORY_MODE" = all ]; then
        HIST_JSON="$TMPD/history.json"
        HIST_RC="$(scan "$HIST_JSON" --log-opts=--all)"
    else
        HIST_JSON="$TMPD/history.json"
        HIST_RC="$(scan "$HIST_JSON" --log-opts="$RANGE")"
    fi
fi

# A scanner that crashed is not a repository with nothing in it.
for rc in "$TREE_RC" "$HIST_RC"; do
    case "$rc" in
        0|1) ;;
        *) echo "[secret-scan] scanner unusable: gitleaks exited $rc — not reporting this run as clean" >&2; exit 2 ;;
    esac
done
# A run that reported findings but wrote no readable report fails closed too:
# the findings are real, and the gate cannot say where they are.
for pair in "$TREE_RC:$TMPD/tree.json" "$HIST_RC:$HIST_JSON"; do
    rc="${pair%%:*}"
    [ "$rc" = 1 ] || continue
    f="${pair#*:}"
    [ -s "$f" ] || { echo "[secret-scan] scanner unusable: gitleaks reported findings but wrote no report" >&2; exit 2; }
done

# The gate's own directory is where gate_common lives; `$REPO` is the tree
# being scanned and may be a fixture with no scripts/ at all.
GATE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
export GATE_DIR

python3 - "$ALLOWLIST" "$REPORT" "$TREE_RC:$TMPD/tree.json" "$HIST_RC:$HIST_JSON" "$SCOPE" "$HISTORY_MODE" <<'PY'
import hashlib, json, os, sys

allow_path, report_path, *rest = sys.argv[1:]
scope, history_mode = rest[-2], rest[-1]
scans = rest[:-2]

# gitleaks --source $REPO --no-git reports File as an absolute path on a CI
# checkout (GITHUB_WORKSPACE/...), while the allowlist is repo-relative.
# Cover compares the relative form of both: a disposition that matches only
# one spelling of a path disappears on the push that needs it (run 36511483019).
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(allow_path), "..")).replace("\\", "/")

def repo_rel(p):
    p = (p or "").replace("\\", "/")
    if p.startswith(REPO_ROOT + "/"):
        p = p[len(REPO_ROOT) + 1:]
    if p.startswith("./"):
        p = p[2:]
    return p

entries = []
if os.path.exists(allow_path):
    entries = json.load(open(allow_path)).get("entries", [])
for e in entries:
    if isinstance(e, dict):
        e["path"] = repo_rel(e.get("path", ""))

findings = []
for spec in scans:
    rc, path = spec.split(":", 1)
    if not path or not os.path.exists(path):
        continue
    try:
        loaded = json.load(open(path))
    except Exception:
        loaded = []
    for f in loaded or []:
        # Deliberately not carried through: Secret, Match, Author, Email. A
        # finding is a location, not a value.
        commit = f.get("Commit") or ""
        findings.append({
            "rule": f.get("RuleID") or f.get("Rule") or "unknown",
            "path": repo_rel(f.get("File") or "unknown"),
            "line": f.get("StartLine") or 0,
            "commit": commit[:12] or "working tree",
            "commit_sha": commit,
        })

# A working-tree finding inside a directory every other gate already skips
# (`.guardrails/scope.json`, fw-scope-01) is a build artifact or a vendored
# cache, not repository content. The case that made this consumption necessary:
# `__pycache__/` bytecode of a test that assembles a credential-shaped value at
# run time, which the compiler constant-folds into one literal — the source is
# the assembly the gate's own guidance asks for, and the artifact is never
# committed. Only working-tree findings are scoped this way: a path in a
# committed tree is repository content even when the tree is normally skipped.
# Scope is the contract, not a walk (fw-scope-01): one list, in
# `.guardrails/scope.json`. This gate reads it directly rather than importing
# `gate_common`, because the enroll path installs it as a single file beside the
# fleet sweep and there is no `scripts/lib` there. Preference order is the
# scanned tree's contract (a project may extend the list), then this checkout's
# baseline, then nothing at all — and the source is always named. Skipping more
# than the contract is the one direction this gate may not drift in silently: an
# unlisted skip is a muted gate. Skipping nothing, and saying so, is the safe
# reading for a secret scan of a repository this checkout does not own.
def read_skip_dirs(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    dirs = data.get("skip_dirs")
    if not isinstance(dirs, list):
        raise ValueError(f"{path}: skip_dirs must be a list")
    return frozenset(str(d) for d in dirs)

candidates = (
    (os.path.join(REPO_ROOT, ".guardrails", "scope.json"), "the scanned tree's contract"),
    (os.path.join(os.path.dirname(os.environ["GATE_DIR"]), ".guardrails", "scope.json"),
     "this checkout's baseline (the scanned tree has none)"),
    (os.path.join(os.environ["GATE_DIR"], ".guardrails", "scope.json"),
     "the contract beside the installed gate"),
)
skip_dirs = frozenset()
scope_source = "no scope contract found — scanning every path"
for path, source in candidates:
    if not os.path.exists(path):
        continue
    try:
        skip_dirs = read_skip_dirs(path)
    except Exception as exc:
        print(f"[secret-scan] scope contract unusable: {path}: {exc}", file=sys.stderr)
        sys.exit(3)
    scope_source = source
    break
print(f"[secret-scan] scope contract: {len(skip_dirs)} skipped director(ies) from {scope_source}")

def skipped(rel):
    return any(part in skip_dirs for part in rel.split("/"))

dropped = [f for f in findings
           if f["commit"] == "working tree" and skipped(f["path"])]
findings = [f for f in findings if f not in dropped]
if dropped:
    print(f"[secret-scan] out of scope: {len(dropped)} finding(s) in directory trees "
          f"the scope contract skips (build/vendored artifacts — not repository content)")

# spec: scan-history-01, scan-history-02
def matches(e, f):
    if e["rule"] != f["rule"] or e["path"] != f["path"]:
        return False
    if e.get("scope") == "working-tree":
        if f["commit_sha"] != "" or f["line"] not in e["lines"]:
            return False
        # spec: scan-history-03, scan-history-04
        # Re-read the observed raw bytes at match time. A working-tree
        # disposition is not a path exclusion: a missing, unreadable,
        # symlinked, outside, or changed file never earns coverage.
        candidate = os.path.abspath(os.path.join(REPO_ROOT, *e["path"].split("/")))
        real_root = os.path.realpath(REPO_ROOT)
        real_candidate = os.path.realpath(candidate)
        expected = os.path.abspath(os.path.join(real_root, *e["path"].split("/")))
        try:
            inside = os.path.commonpath((os.path.normcase(real_root), os.path.normcase(real_candidate))) == os.path.normcase(real_root)
        except ValueError:
            inside = False
        if (not inside or os.path.normcase(real_candidate) != os.path.normcase(expected)
                or not os.path.isfile(candidate) or os.path.islink(candidate)):
            return False
        try:
            with open(candidate, "rb") as fh:
                return hashlib.sha256(fh.read()).hexdigest() == e["bytes_sha256"]
        except OSError:
            return False
    if e.get("scope") != "history":
        return True
    return (f["commit_sha"] != "" and f["commit_sha"] == e["commit_sha"]
            and f["line"] in e["lines"])

def covered(f):
    return any(matches(e, f) for e in entries)

uncovered = [f for f in findings if not covered(f)]
covered_findings = [f for f in findings if covered(f)]
matched = {i for i, e in enumerate(entries)
           if any(matches(e, f) for f in findings)}

for f in findings:
    verdict = "allowlisted" if covered(f) else "FINDING"
    print(f"[secret-scan] {verdict}: {f['rule']} {f['path']}:{f['line']} ({f['commit']})")

for i, e in enumerate(entries):
    if i in matched:
        continue
    # Only a full-history sweep can claim an entry is stale outright; in a
    # narrower scope the subject may simply be outside it. The reason is quoted
    # only when the claim is definite, so this line stays a signal instead of
    # four lines of noise on every push that readers learn to skip.
    if history_mode == "all":
        if e.get("scope") == "history":
            print(f"[secret-scan] history disposition stale: no finding matches "
                  f"{e['rule']} {e['path']} at {e['commit_sha'][:12]} on lines "
                  f"{','.join(str(n) for n in e['lines'])} — remove the entry or re-check it. "
                  f"Reason on file: {e['reason']}")
        else:
            print(f"[secret-scan] allowlist stale: no finding matches "
                  f"{e['rule']} {e['path']} anywhere in the history — remove the entry "
                  f"or re-check it. Reason on file: {e['reason']}")
    else:
        print(f"[secret-scan] allowlist: {e['rule']} {e['path']} not matched in this "
              f"scope (may be stale — run with --all to settle it)")

print(f"[secret-scan] scanned {len(findings)} finding(s): "
      f"{len(covered_findings)} allowlisted, {len(uncovered)} to fix")
print(f"[secret-scan] allowlist: {len(entries)} entry/entries, {len(matched)} matched")

if report_path:
    public_findings = [{k: v for k, v in f.items() if k != "commit_sha"}
                       for f in findings]
    with open(report_path, "w") as fh:
        json.dump({
            "scope": scope,
            "history_mode": history_mode,
            "allowlist_entries": len(entries),
            "allowlist_matched": len(matched),
            "findings": public_findings,   # locations only; no Secret, no Match
            "uncovered": len(uncovered),
        }, fh, indent=2, sort_keys=True)

if uncovered:
    print(f"[secret-scan] FAIL: {len(uncovered)} finding(s) not covered by a disposition", file=sys.stderr)
    sys.exit(1)

print("[secret-scan] OK: nothing to fix in the scanned scope")
PY

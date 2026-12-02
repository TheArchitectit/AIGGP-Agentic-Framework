#!/usr/bin/env bash
# secret-scan-fleet.sh — sweep every declared repository, and say what could
# not be swept.
#
#   scripts/secret-scan-fleet.sh --declared FILE [--report FILE] [--work DIR]
#
# The declaration file is one URL per line; blank lines and `#` comments are
# ignored. URLs rather than local paths on purpose: what the hub holds is a
# URL, and a declaration that only works on the host where the sweep runs is a
# declaration that cannot be handed to anyone else.
#
# Exit: 0 every declared repository scanned clean, 1 at least one uncovered
# finding, 2 the scanner is unusable, 3 bad invocation, 4 at least one declared
# repository could not be scanned.
#
# WHY THIS IS SEPARATE FROM THE PUSH GATE
# `secret-scan.sh` answers "did this push add a credential" about one
# repository, at the moment of the push. This answers "is there a credential
# sitting in a repository we own that nobody has pushed to in months" about the
# whole declared fleet. secret-scan-04 keeps the two apart: the push gate never
# widens its scope to the history, and the sweep is never run on the per-push
# path.
#
# WHY THE DECLARATION IS REQUIRED AND MAY NOT BE EMPTY
# "Every repository we own" is a claim this script cannot verify — it can only
# sweep the list it was handed. An empty or absent declaration is therefore not
# a clean fleet, it is a sweep that measured nothing, and it exits 3 rather
# than 0. Same rule as run-tests.mjs refusing to report success after
# discovering zero tests, and as the gate reserving exit 0 for "the scanner ran
# over the named scope and found nothing".
#
# WHY AN UNFETCHABLE REPOSITORY IS REPORTED, NOT SKIPPED (secret-scan-07)
# The failure mode is a shorter list. A repository that cannot be cloned
# disappears from the output, and the fleet reads as entirely clean — the
# same shape as a scanner that did not run. So every declared repository
# appears in the report exactly once, with a state and, when it could not be
# scanned, the reason. The state vocabulary is: clean, findings, unfetchable,
# unscannable. Exit 4 is how the summary carries "at least one unknown"; the
# report carries which one and why.
#
# WHY THIS NEVER PRINTS A VALUE
# The gate already refuses to copy a matched value into its output or its
# report, and this aggregates the gate — a second place a value can be written
# to a file that gets attached to a ticket. Only the state, the counts, and the
# locations (rule, path, line, commit) cross from the gate's report into this
# one. The gate's report is written into the sweep's temporary directory and
# removed on exit.
set -euo pipefail
# spec: sweep-03, sweep-04, ci-06

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GATE="$SCRIPT_DIR/secret-scan.sh"

DECLARED=""
REPORT=""
WORK=""
REACH=""
REACH_ERROR=""

die() { echo "[secret-scan-fleet] $*" >&2; exit 3; }

while [ $# -gt 0 ]; do
    case "$1" in
        --declared) [ $# -ge 2 ] || die "--declared needs a file"; DECLARED="$2"; shift ;;
        --report)   [ $# -ge 2 ] || die "--report needs a file"; REPORT="$2"; shift ;;
        --work)     [ $# -ge 2 ] || die "--work needs a directory"; WORK="$2"; shift ;;
        --reach)    [ $# -ge 2 ] || die "--reach needs a snapshot"; REACH="$2"; shift ;;
        --reach-error) [ $# -ge 2 ] || die "--reach-error needs a JSON file"; REACH_ERROR="$2"; shift ;;
        *) die "unrecognised argument: $1" ;;
    esac
    shift
done

[ -n "$DECLARED" ] || die "no --declared file given: a sweep without a
declaration would scan nothing and exit 0, which reads as a clean fleet"
[ -f "$DECLARED" ] || die "--declared is not a file: $DECLARED"
[ -x "$GATE" ] || [ -f "$GATE" ] || die "the gate script is not beside this one: $GATE"
[ -z "$REACH" ] || [ -f "$REACH" ] || die "--reach is not a file: $REACH"
[ -z "$REACH_ERROR" ] || [ -f "$REACH_ERROR" ] || die "--reach-error is not a file: $REACH_ERROR"
[ -z "$REACH" ] || [ -z "$REACH_ERROR" ] || die "--reach and --reach-error are mutually exclusive"

command -v git >/dev/null 2>&1 || die "git is not on PATH: nothing can be fetched"
command -v python3 >/dev/null 2>&1 || die "python3 is not on PATH: the report cannot be built"

# The declaration is read into an array before anything is cloned, so an empty
# declaration fails before the first fetch rather than after a sweep that
# scanned nothing and exited 0.
URLS=()
while IFS= read -r line || [ -n "$line" ]; do
    line="${line%%#*}"
    line="$(printf '%s' "$line" | tr -d '[:space:]')"
    [ -n "$line" ] || continue
    # A line starting with `-` reaches `git clone` as an OPTION, not a URL
    # (--upload-pack=… selects an arbitrary transport command). Declarations
    # are operator-authored, but the transport must not be steerable by text.
    case "$line" in
        -*) echo "[secret-scan-fleet] declared URL may not start with '-': $line" >&2
            exit 1 ;;
    esac
    URLS+=("$line")
done < "$DECLARED"

if [ "${#URLS[@]}" -eq 0 ]; then
    die "the declaration names no repository ($DECLARED) — zero repositories
scanned is not a clean fleet"
fi

OWN_WORK=0
if [ -z "$WORK" ]; then
    WORK="$(mktemp -d)"
    OWN_WORK=1
fi
[ -d "$WORK" ] || die "--work is not a directory: $WORK"

TMPD="$(mktemp -d)"
# An `if`, not `[ ... ] && rm`: as a bare AND-list, a false test makes the list
# return non-zero, and `set -e` is still in force inside an EXIT trap — so the
# cleanup for the common case (a caller-supplied --work) would abort the trap.
cleanup() {
    rm -rf "$TMPD"
    if [ "$OWN_WORK" -eq 1 ]; then rm -rf "$WORK"; fi
    return 0
}
trap cleanup EXIT

RECORDS="$TMPD/records.jsonl"
: > "$RECORDS"
REACHED_KEYS="$TMPD/reached-keys"
: > "$REACHED_KEYS"
REACH_MODE="direct-transport"
RATE_LIMIT_CLASS=""
REACH_ERROR_STATE="rate_limited"
if [ -n "$REACH" ]; then
    REACH_MODE="installation"
    if ! python3 - "$REACH" "$REACHED_KEYS" <<'PY'
import json, sys
doc = json.load(open(sys.argv[1], encoding="utf-8"))
if doc.get("schema_version") != 1 or doc.get("token_mode") != "app" or doc.get("tier") != "T1":
    raise SystemExit("installation reach snapshot has invalid schema, mode, or tier")
repos = doc.get("repositories")
if not isinstance(repos, list) or not all(isinstance(r, str) for r in repos):
    raise SystemExit("installation reach snapshot has no valid repositories list")
if len(set(r.casefold() for r in repos)) != len(repos):
    raise SystemExit("installation reach snapshot contains duplicate repositories")
if doc.get("repository_count") != len(repos):
    raise SystemExit("installation reach snapshot repository_count does not match repositories")
with open(sys.argv[2], "w", encoding="utf-8") as fh:
    for repo in repos:
        fh.write(repo.casefold() + "\n")
PY
    then
        die "invalid --reach snapshot"
    fi
elif [ -n "$REACH_ERROR" ]; then
    REACH_MODE="unavailable"
    if ! REACH_ERROR_FIELDS="$(python3 - "$REACH_ERROR" <<'PY'
import json, sys
doc = json.load(open(sys.argv[1], encoding="utf-8"))
if not isinstance(doc, dict) or doc.get("state") not in {"reach_unknown", "rate_limited"}:
    raise SystemExit("reach-error must name reach_unknown or rate_limited")
print(doc.get("limit_class", "UNKNOWN"))
print(doc["state"])
PY
    )"; then
        die "invalid --reach-error document"
    fi
    RATE_LIMIT_CLASS="$(printf '%s\n' "$REACH_ERROR_FIELDS" | sed -n '1p')"
    REACH_ERROR_STATE="$(printf '%s\n' "$REACH_ERROR_FIELDS" | sed -n '2p')"
fi

name_of() {  # <url> -> the last path segment, minus a .git suffix
    local base="${1%%\?*}"
    base="${base%/}"
    base="${base##*/}"
    base="${base%.git}"
    printf '%s' "$base"
}

display_name() {
    local value="$1"
    case "$value" in
        https://github.com/*/*)
            repo_key "$value" ;;
        *)
            name_of "$value" ;;
    esac
}

repo_key() {
    local base="${1%%\?*}"; base="${base%/}"; base="${base%.git}"
    base="${base#*://}"; base="${base#*/}"
    printf '%s' "${base,,}"
}

# Record one repository in the report. Written by python3 rather than by hand
# so a URL containing a quote or a backslash cannot produce a report that will
# not parse.
record() {  # <name> <url> <state> <reason> <scope> <uncovered> <report-file>
    python3 - "$RECORDS" "$1" "$2" "$3" "$4" "$5" "$6" "${7:-}" <<'PY'
import json, os, sys

records, name, url, state, reason, scope, uncovered, gate_report = sys.argv[1:9]

locations = []
findings = 0
if gate_report and os.path.exists(gate_report):
    try:
        doc = json.load(open(gate_report))
    except Exception:
        doc = {}
    # Locations only. The gate's report deliberately carries no Secret and no
    # Match field; this copies the location fields by name so that a future
    # field cannot arrive here by aggregation.
    locations = [{"rule": f.get("rule"), "path": f.get("path"),
                  "line": f.get("line"), "commit": f.get("commit")}
                 for f in doc.get("findings", [])]
    findings = len(locations)

with open(records, "a") as fh:
    identifier = name
    if url.startswith(("https://github.com/", "https://gitlab.com/")):
        identifier = url.split("?", 1)[0].rstrip("/").removesuffix(".git").split("://", 1)[1].split("/", 1)[1]
    fh.write(json.dumps({
        "name": name,
        "identifier": identifier,
        "url": url,
        "state": state,
        "reason": reason or None,
        "scope": scope or None,
        "scanned_at": os.environ.get("SCAN_NOW") if scope else None,
        "findings": findings,
        "uncovered": int(uncovered or 0),
        "locations": locations,
    }) + "\n")
PY
}

SCAN_NOW="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
export SCAN_NOW

HAD_FINDINGS=0
HAD_UNSCANNED=0
ABORTED=0
SCANNED=0
REACHED_N=0
IDX=0

for url in "${URLS[@]}"; do
    IDX=$((IDX + 1))
    name="$(display_name "$url")"
    [ -n "$name" ] || name="repo-$IDX"

    if [ "$REACH_MODE" = "unavailable" ]; then
        record "$name" "$url" "$REACH_ERROR_STATE" "installation reach unavailable; class=${RATE_LIMIT_CLASS:-UNKNOWN}" "" 0 ""
        HAD_UNSCANNED=1
        continue
    fi
    if [ "$REACH_MODE" = "installation" ] && [[ "$url" == https://github.com/*/* ]] && ! grep -Fxiq -- "$(repo_key "$url")" "$REACHED_KEYS"; then
        record "$name" "$url" unreachable_by_construction "declared repository is absent from the selected installation reach" "" 0 ""
        echo "[secret-scan-fleet] UNREACHABLE BY CONSTRUCTION $url"
        continue
    fi
    if [ "$ABORTED" -eq 1 ]; then
        # The scanner is unusable, so every remaining repository would fail the
        # same way. They are still recorded, because secret-scan-07 is about the
        # report rather than the loop: a repository dropped here disappears from
        # the fleet view and reads as one nobody declared.
        record "$name" "$url" unscannable \
            "sweep aborted: the scanner is unusable" "" 0 ""
        HAD_UNSCANNED=1
        continue
    fi

    dir="$WORK/$IDX-$name"
    # Which line of a failed command is the reason is not the same for both
    # tools here, and both choices are measured rather than stylistic. git puts
    # its diagnosis FIRST and follows it with advice ("Please make sure you have
    # the correct access rights / and the repository exists"), so the first line
    # is the reason. The gate prints its scope before it configures anything, so
    # its failures are at the END — the last line is the reason, and the first
    # would be a scope statement that reads as a successful scan.
    if ! git clone --quiet --no-single-branch "$url" "$dir" >"$TMPD/clone.log" 2>&1; then
        why="$(head -n 1 "$TMPD/clone.log" 2>/dev/null || true)"
        record "$name" "$url" unfetchable \
            "could not fetch: ${why:-git clone failed}" "" 0 "" >/dev/null
        echo "[secret-scan-fleet] UNFETCHABLE $name: ${why:-git clone failed}"
        HAD_UNSCANNED=1
        continue
    fi
    REACHED_N=$((REACHED_N + 1))

    gate_report="$TMPD/$IDX-report.json"
    rm -f "$gate_report"
    rc=0
    bash "$GATE" --all --repo "$dir" --report "$gate_report" \
        >"$TMPD/$IDX-gate.log" 2>&1 || rc=$?

    case "$rc" in
        0|1) ;;
        2)  # A scanner that did not run is not a repository with nothing in it.
            # Nothing about this sweep is trustworthy, including the clean
            # verdicts already collected, so the exit code says so even though
            # those records stay in the report as what was observed.
            why="$(tail -n 1 "$TMPD/$IDX-gate.log" 2>/dev/null || true)"
            record "$name" "$url" unscannable \
                "scanner unusable: ${why:-gitleaks could not run}" "" 0 ""
            echo "[secret-scan-fleet] SCANNER UNUSABLE at $name: ${why:-gitleaks could not run}" >&2
            HAD_UNSCANNED=1
            ABORTED=1
            continue ;;
        *)  # Bad gate configuration in the fetched repository: the gate refused
            # before scanning, so there is no verdict for it — and "no verdict"
            # is not "clean".
            why="$(tail -n 1 "$TMPD/$IDX-gate.log" 2>/dev/null || true)"
            record "$name" "$url" unscannable \
                "the gate refused this repository: ${why:-exit $rc}" "" 0 ""
            echo "[secret-scan-fleet] UNSCANNABLE $name: ${why:-exit $rc}"
            HAD_UNSCANNED=1
            continue ;;
    esac

    if [ "$rc" -eq 1 ]; then
        state=findings
        HAD_FINDINGS=1
    else
        state=clean
    fi
    SCANNED=$((SCANNED + 1))
    uncovered="$(python3 -c 'import json,sys
try: print(json.load(open(sys.argv[1])).get("uncovered", 0))
except Exception: print(0)' "$gate_report")"
    record "$name" "$url" "$state" "" all "$uncovered" "$gate_report"
    echo "[secret-scan-fleet] ${state^^} $name ($uncovered uncovered)"
done

DECLARED_N="${#URLS[@]}"
COVERAGE_COMPLETE="$(python3 - "$RECORDS" "$DECLARED_N" <<'PY'
import json, sys
repos = [json.loads(line) for line in open(sys.argv[1]) if line.strip()]
finished = {"clean", "findings", "unreachable_by_construction"}
reached = sum(1 for r in repos if r.get("state") != "unreachable_by_construction")
print("true" if int(sys.argv[2]) > 0 and reached > 0 and len(repos) == int(sys.argv[2]) and all(r.get("state") in finished for r in repos) else "false")
PY
)"
if [ -n "$REPORT" ]; then
    # Written to a sibling and RENAMED into place, never opened for writing at
    # its final path. The report has a second reader now — the heartbeat, on its
    # own timer, in another process — and `open(path, "w")` leaves the file
    # zero-length and half-written for as long as the write takes, which is a
    # window a reader on a one-minute tick can land in. `os.replace` is atomic
    # within a filesystem, so the heartbeat sees either the previous report or
    # this one, and never a partial one.
    #
    # The reader's half of this is in runner-heartbeat.sh: a report it cannot
    # parse is reported as `unreadable`, never as an empty fleet.
    #
    # mkstemp creates 0600. Left there rather than widened: the file sits in the
    # runner's own runtime directory (/run/user/$UID, itself 0700) and nothing
    # but this runner's user and its units reads it.
    python3 - "$RECORDS" "$REPORT" "$DECLARED_N" "$SCANNED" "$REACHED_N" "$REACH_MODE" "${REACH_ERROR:-$REACH}" "$COVERAGE_COMPLETE" <<'PY'
import json, os, sys, tempfile

records_path, report_path, declared, scanned, reached, reach_mode, reach_details, complete = sys.argv[1:9]
repos = [json.loads(l) for l in open(records_path) if l.strip()]
states = {"clean": 0, "findings": 0, "unfetchable": 0, "unscannable": 0}
for r in repos:
    states[r["state"]] = states.get(r["state"], 0) + 1
details = {}
if reach_details:
    try: details = json.load(open(reach_details, encoding="utf-8"))
    except (OSError, json.JSONDecodeError): details = {}
classes = details.get("rate_limit_classifications") or []
if details.get("limit_class"): classes = sorted(set(classes) | {details["limit_class"]})
unfinished = [r.get("identifier", r["name"]) for r in repos if r["state"] not in {"clean", "findings", "unreachable_by_construction"}]
unreachable = [r.get("identifier", r["name"]) for r in repos if r["state"] == "unreachable_by_construction"]
# The temp goes in the report own directory, which is what makes the rename
# below atomic: `os.replace` is atomic within a filesystem and a directory is
# the unit of "same filesystem" we can name. No abspath() here, and the absence
# is deliberate rather than an oversight: mkstemp(dir="") already resolves
# against the process directory, so a relative `--report report.json` and an
# absolute one both put the temp beside the report, and adding abspath() would
# be a line that changes no behaviour on any input.
directory = os.path.dirname(report_path)
fd, tmp = tempfile.mkstemp(dir=directory, prefix=".devgate-secretscan-",
                           suffix=".json.tmp")
try:
    with os.fdopen(fd, "w") as fh:
        json.dump({
            "declared": int(declared),
            "reached": int(reached),
            "scanned": int(scanned),
            "coverage_complete": complete == "true",
            "reach_mode": reach_mode,
            "reach_identity": details.get("reach_identity"),
            "rate_limit_classifications": classes,
            "unfinished": unfinished,
            "unreachable": unreachable,
            "states": states,
            "repos": repos,
        }, fh, indent=2, sort_keys=True)
    os.replace(tmp, report_path)
except BaseException:
    os.unlink(tmp)
    raise
PY
fi

echo "[secret-scan-fleet] declared=$DECLARED_N, reached=$REACHED_N, scanned=$SCANNED, coverage_complete=$COVERAGE_COMPLETE, states: $(python3 -c 'import json,sys
repos=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]
seen={}
for r in repos: seen[r["state"]]=seen.get(r["state"],0)+1
print(", ".join(f"{k}={v}" for k,v in sorted(seen.items())))' "$RECORDS")"

# Precedence: a scanner fault means no verdict is trustworthy, a real leak
# outranks an unknown, and an unknown outranks clean. Every branch is non-zero
# except the last, which is only reached when every declared repository was
# scanned and none had anything to fix.
if [ "$ABORTED" -eq 1 ]; then
    echo "[secret-scan-fleet] FAIL: the scanner is unusable — no verdict from this sweep is trustworthy" >&2
    exit 2
fi
if [ "$REACH_MODE" != "direct-transport" ] && [ "$COVERAGE_COMPLETE" != "true" ]; then
    echo "[secret-scan-fleet] FAIL: scoped reach is incomplete; findings are retained in the report" >&2
    exit 4
fi
if [ "$HAD_FINDINGS" -eq 1 ]; then
    echo "[secret-scan-fleet] FAIL: at least one repository has an uncovered finding" >&2
    exit 1
fi
if [ "$HAD_UNSCANNED" -eq 1 ]; then
    echo "[secret-scan-fleet] UNKNOWN: at least one declared repository could not be scanned — see the report" >&2
    exit 4
fi
if [ "$COVERAGE_COMPLETE" != "true" ]; then
    echo "[secret-scan-fleet] FAIL: no reachable declared repository established complete coverage" >&2
    exit 4
fi
echo "[secret-scan-fleet] OK: every reachable declared repository scanned clean; outside-reach entries are named"

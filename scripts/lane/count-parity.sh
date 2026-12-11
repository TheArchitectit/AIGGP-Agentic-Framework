#!/usr/bin/env bash
# spec: gate-script-01
# Count parity (the declaration cannot silently shrink) — extracted from secret-fleet.yml (the inline gate promoted to a script:
# every gate is a scripts/ entry reporting through gate_report). The gate's
# logic is byte-for-byte the CI step it came from; only its location and its
# reporting changed.
set +e
(
set -eu
# T-11. The check is intentionally independent of the generator's
# merge so a silent drop in either is visible. It computes:
#   expected = (live non-archived in $OWNER)
#              - (any of those that match an exclude entry)
#              + (include URLs not already covered and not excluded)
# and fails naming the delta if the declaration count differs.
python3 - "$DECLARED" <<'PY'
import json, os, subprocess, sys, tempfile
from urllib.parse import urlparse

decl_path, = sys.argv[1:2]
ROOT = "."
def _read(p):
    try:
        return open(p, encoding="utf-8").read()
    except OSError:
        return ""

def _tokens(path):
    toks = []
    for raw in _read(path).splitlines():
        line = raw.strip()
        if not line: continue
        code, _, _comment = line.partition("#")
        code = code.strip()
        if not code or code.startswith("-"): continue
        toks.append(code)
    return toks

def _norm(u):
    u = (u or "").strip()
    if u.endswith(".git"): u = u[:-4]
    return u.rstrip("/")

def _owner_name(u):
    if "://" not in u: u = "https://github.com/" + u
    parts = [p for p in urlparse(u).path.strip("/").split("/") if p]
    if len(parts) >= 2: return f"{parts[-2]}/{parts[-1]}"
    return parts[-1] if parts else u

def _name_only(u): return _owner_name(u).split("/")[-1]

def _excluded(url, toks):
    u_key, o_key, n_key = _norm(url).lower(), _owner_name(url).lower(), _name_only(url).lower()
    for tok in toks:
        t = _norm(tok).lower()
        if t == u_key: return True
        if "/" in t:
            if t == o_key: return True
        elif t == n_key: return True
    return False

include = _tokens("fleet-sweep-include.txt")
exclude = _tokens("fleet-sweep-exclude.txt")

gh_env = dict(os.environ)
if not gh_env.get("GH_TOKEN") and gh_env.get("GITHUB_TOKEN"):
    gh_env["GH_TOKEN"] = gh_env["GITHUB_TOKEN"]
# Owner-scope listing is the ONLY way this check is meaningful. A
# repo-scoped token returns a single item and the right answer is to
# fail naming the delta, not to widen the default.
listing = subprocess.run(
    ["gh", "repo", "list", "TheArchitectit", "--limit", "1000",
     "--json", "nameWithOwner,isPrivate,isArchived,url"],
    capture_output=True, text=True, env=gh_env,
)
if listing.returncode != 0:
    print("[count-parity] gh repo list failed:", listing.stderr, file=sys.stderr)
    print("[count-parity] this is red: without a listing there is no live count to compare",
          file=sys.stderr)
    sys.exit(1)

live = json.loads(listing.stdout)
if not isinstance(live, list):
    print("[count-parity] gh repo list is not a JSON array", file=sys.stderr); sys.exit(1)

live_urls = []
for r in live:
    if not isinstance(r, dict) or r.get("isArchived"): continue
    u = _norm(r.get("url", ""))
    if u: live_urls.append(u)

from_live_not_excluded = [u for u in live_urls if not _excluded(u, exclude)]

from_include_not_already = []
seen_lower = {u.lower() for u in from_live_not_excluded}
for t in include:
    u = _norm(t)
    if not u or _excluded(u, exclude): continue
    if u.lower() in seen_lower: continue
    from_include_not_already.append(u)
    seen_lower.add(u.lower())

expected = len(from_live_not_excluded) + len(from_include_not_already)
actual = 0
with open(decl_path, encoding="utf-8") as fh:
    actual = sum(1 for line in fh if line.strip())

print(f"[count-parity] live={len(live_urls)} "
      f"live_not_excluded={len(from_live_not_excluded)} "
      f"include_added={len(from_include_not_already)} "
      f"expected={expected} declared={actual}")
if actual != expected:
    print(f"[count-parity] DECLARATION COUNT MISMATCH: declared={actual} expected={expected} "
          f"delta={actual - expected:+d}", file=sys.stderr)
    print("[count-parity] the declaration has silently shrunk (or grown). "
          "Either the generator, the owner token, or an include/exclude file "
          "has changed. Do not push until the delta is explained.", file=sys.stderr)
    sys.exit(1)
print("[count-parity] OK")
PY
)
rc=$?
# The uniform gate report (gate-report-01..03): the verdict becomes the
# digest-bound report line every gate prints. The report is the record,
# never the verdict (procedure Sec. 7): the reporter's exit code must
# never replace the lane's. A missing reporter degrades to a note and
# the lane's own verdict stands — the Node gates' guard (gate-script-01's
# fixture fix), the lane tail's same class (the 2026-12-11 census, G4).
if [ "$rc" = "0" ]; then RESULT=OK; elif [ "$rc" = "3" ]; then RESULT=NOT_RUN; else RESULT=FAIL; fi
REPORTER="$(dirname "$0")/../gate_report.py"
if [ ! -f "$REPORTER" ]; then
  echo "gate-report: unavailable (no $REPORTER) — the verdict stands without the report" >&2
  exit "$rc"
fi
python3 "$REPORTER" --name "count-parity" --result "$RESULT" \
  --subject-tree --standard "scripts/lane/count-parity.sh"
exit $?

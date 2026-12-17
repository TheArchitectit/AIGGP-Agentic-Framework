#!/usr/bin/env python3
# // spec: fw-gate-suite-01, fw-gate-suite-02
"""gate_coverage_check.py — does every repo's CI runner carry the full suite?

The fleet's openspec claims are only as good as the gates that check them.
The 2026-12-12 census found the hub ran all 29 gates of the AIGGP openspec
gate suite and the other six repos ran 4-8 each: a repo could close
requirements without a proof gate, a spec-state gate, or a completion audit
ever looking.

This gate makes that visible and refuses to pass it:

* every gate in `.guardrails/openspec-gate-suite.json` must be NAMED in the
  repo's CI workflow text (a script invocation, or a lane that runs it);
* the gate's script must EXIST in the repo (vendored) or be explicitly
  fetched — a workflow that names a script the repo does not ship is a claim
  about nothing;
* zero gates or zero repos checked is NOT_RUN (exit 3), never a green.

Usage:
  python3 scripts/gate_coverage_check.py --repo <path>            # one repo
  python3 scripts/gate_coverage_check.py --fleet <root>           # every sibling
  python3 scripts/gate_coverage_check.py --repo . --write         # emit the
      suite runner for this repo (scripts/run-openspec-gates.sh)

Exit: 0 covered, 1 gaps, 2 usage, 3 nothing checked.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
DEVGATE_ROOT = SCRIPTS.parent
if str(DEVGATE_ROOT) not in sys.path:
    sys.path.insert(0, str(DEVGATE_ROOT))

MANIFEST = DEVGATE_ROOT / ".guardrails" / "openspec-gate-suite.json"
EXIT_OK, EXIT_FAIL, EXIT_USAGE, EXIT_NOTHING = 0, 1, 2, 3


def load_suite(root: Path) -> list[dict]:
    path = root / ".guardrails" / "openspec-gate-suite.json"
    if not path.is_file():
        path = MANIFEST
    if not path.is_file():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("gates", [])
    except (OSError, ValueError):
        return []


def workflow_text(repo: Path) -> str:
    wf = repo / ".github" / "workflows"
    if not wf.is_dir():
        return ""
    return "\n".join(p.read_text(encoding="utf-8", errors="replace")
                     for p in sorted(wf.glob("*.yml")) + sorted(wf.glob("*.yaml")))


def shipped_scripts(repo: Path) -> set[str]:
    """Every script basename the repo tracks — git's index, not a glob.

    A glob walks node_modules and target/ and takes minutes on a real repo;
    git ls-files is the tracked set and is what CI actually sees.
    """
    import subprocess
    try:
        out = subprocess.run(["git", "-C", str(repo), "ls-files"],
                             capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return set()
    names = {Path(p).name for p in out.splitlines()
             if p.startswith(("scripts/", ".devgate/scripts/"))}
    if names:
        # Provisioned tooling is untracked by contract (NEW_REPO_ONBOARDING:
        # the .devgate checkout MUST NOT be committed), so the index alone can
        # never see the framework scripts a consumer actually runs. Count the
        # bounded provisioned scripts directory when it exists; the
        # provisioning step verifies it against the reviewed pin.
        devgate_scripts = repo / ".devgate" / "scripts"
        if devgate_scripts.is_dir():
            names.update(p.name for p in devgate_scripts.rglob("*") if p.is_file())
        return names
    # Not a git checkout (a fixture tree): fall back to the directory.
    for sub in ("scripts", ".devgate/scripts"):
        d = repo / sub
        if d.is_dir():
            names.update(p.name for p in d.rglob("*") if p.is_file())
    return names


def load_fleet(root: Path) -> list[str]:
    path = root / ".guardrails" / "openspec-gate-suite.json"
    if not path.is_file():
        path = MANIFEST
    if not path.is_file():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("fleet", [])
    except (OSError, ValueError):
        return []


def check(repo: Path, suite: list[dict]) -> list[str]:
    text = workflow_text(repo)
    shipped = shipped_scripts(repo)
    gaps = []
    if not text:
        return [f"{repo.name}: no .github/workflows — nothing runs the suite at all"]
    for gate in suite:
        script = gate["script"]
        named = script in text or any(
            lane.name in text and lane.read_text(errors="replace").find(script) >= 0
            for lane in (repo / "scripts" / "lane").glob("*.sh")
        )
        if not named:
            gaps.append(f"{repo.name}: gate {gate['id']} ({script}) is not named in any CI workflow")
            continue
        if script not in shipped:
            gaps.append(f"{repo.name}: gate {gate['id']} names {script} but the repo does not ship it")
    return gaps


def runner_for(suite: list[dict]) -> str:
    """A repo-local runner that executes the suite in manifest order.

    The runner honors its ROOT argument (F7): a gate's "." argument (the
    manifest's `--repo .`, `--root .`) is substituted with `$root`, so a run
    from another cwd evaluates the tree it was pointed at instead of the
    caller's. A failing gate marks the run failed and the runner CONTINUES —
    the earlier version emitted `break` outside any loop (a bash error, not a
    stop) and the suite is worth more when one red line names every gate that
    still evaluated.
    """
    lines = [
        "#!/usr/bin/env bash",
        "# // spec: fw-gate-suite-01",
        "# The AIGGP openspec gate suite, in manifest order. Every gate must",
        "# terminate with its uniform gate-report line; a failing gate marks the",
        "# run failed and the runner keeps going, so one red never hides the rest.",
        'set -uo pipefail',
        'root="${1:-.}"',
        'rc=0',
        'fail() { echo "gate-suite: $1 FAILED" >&2; rc=1; }',
        "",
    ]
    for gate in suite:
        args = " ".join('"$root"' if a == "." else a for a in gate["args"])
        cmd = f'{gate["runner"]} "$root/scripts/{gate["script"]}"'
        if args:
            cmd += f" {args}"
        lines += [f"# {gate['id']}",
                  f"{cmd} || fail {gate['id']}",
                  ""]
    lines += ["exit $rc", ""]
    return "\n".join(lines)


def _fleet_heads(repos: list[Path]) -> str:
    """One digest over the repos' committed heads (cheap, and it is the thing
    whose drift would change a coverage verdict). Never hash tree bytes:
    that walks node_modules and takes minutes per repo."""
    import hashlib
    import subprocess
    h = hashlib.sha256()
    for repo in repos:
        try:
            head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                  capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            head = "unknown"
        h.update(f"{repo.name}:{head}\n".encode())
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, default=None)
    ap.add_argument("--fleet", type=Path, default=None)
    ap.add_argument("--write", action="store_true",
                    help="write scripts/run-openspec-gates.sh into --repo")
    args = ap.parse_args()
    root = (args.repo or args.fleet).resolve() if (args.repo or args.fleet) else None
    if root is None:
        return EXIT_USAGE
    suite = load_suite(root if args.repo else DEVGATE_ROOT)
    if not suite:
        print("gate-coverage: no gate suite manifest — cannot evaluate a suite", file=sys.stderr)
        return EXIT_NOTHING

    if args.write:
        target = root / "scripts" / "run-openspec-gates.sh"
        target.write_text(runner_for(suite), encoding="utf-8")
        target.chmod(0o755)
        print(f"gate-coverage: wrote {target} ({len(suite)} gates)")
        return EXIT_OK

    # --fleet walks siblings that carry an OpenSpec tree (a spec-bearing repo),
    # never every directory under the root.
    # --fleet uses the manifest's fleet list: walking the root tries stale
    # mirrors and mounts and hangs. A listed repo that is absent is a gap,
    # not a skip — the suite is supposed to cover it.
    gaps: list[str] = []
    if args.repo:
        repos = [root]
    else:
        import subprocess
        # Each repo is checked in its own bounded process. Scanning the whole
        # fleet in one process let a single slow tree stall the run.
        names = load_fleet(root)
        suites = load_suite(root)
        checked = 0
        for name in names:
            p = root / name
            if not p.is_dir():
                gaps.append(f"{name}: listed in the fleet but missing under {root}")
                continue
            try:
                r = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve()),
                     "--repo", str(p)],
                    capture_output=True, text=True, timeout=180)
            except subprocess.TimeoutExpired:
                gaps.append(f"{name}: could not be checked within 180s")
                continue
            # Only a repo that actually evaluated its suite counts as an
            # evaluated input. A listed repo that is absent or whose check
            # crashed evaluated nothing, and claiming its 29 gates as
            # "checked" is the vacuous green this gate exists to refuse.
            if r.returncode not in (EXIT_OK, EXIT_FAIL):
                gaps.append(f"{name}: the coverage check did not run "
                            f"(exit {r.returncode})")
                continue
            checked += len(suites)
            for line in ((r.stdout or "") + (r.stderr or "")).splitlines():
                if line.strip().startswith("GAP "):
                    gaps.append(line.strip()[4:])
        try:
            import gate_report
        except ImportError:
            gate_report = None
        result = "OK" if not gaps else "FAIL"
        for g in gaps[:40]:
            print(f"  GAP {g}")
        if gate_report is not None:
            return gate_report.report(
                "gate-coverage", result, checked,
                f"{len(names)} repo(s) x {len(suites)} gates; {len(gaps)} gap(s)",
                "sha256:" + _fleet_heads([root / n for n in names if (root / n).is_dir()]),
                gate_report.standard_digest(root, [str(MANIFEST), __file__]),
                details="; ".join(gaps[:5]))
        print(f"gate-coverage: {result} — {checked} checked, {len(gaps)} gap(s)")
        return EXIT_OK if not gaps else EXIT_FAIL

    for repo in repos:
        gaps.extend(check(repo, suite))
    # A repo with no CI workflow evaluates none of the suite; counting its 29
    # gates as "checked" would report a green-looking count over nothing.
    checked = sum(len(suite) for repo in repos if workflow_text(repo))
    for g in gaps[:40]:
        print(f"  GAP {g}")
    if len(gaps) > 40:
        print(f"  ... and {len(gaps) - 40} more")
    try:
        import gate_report
    except ImportError:
        gate_report = None
    result = "OK" if not gaps else "FAIL"
    if gate_report is not None:
        return gate_report.report(
            "gate-coverage", result, checked,
            f"{len(repos)} repo(s) x {len(suite)} gates; {len(gaps)} gap(s)",
            "sha256:" + _fleet_heads(repos),
            gate_report.standard_digest(root, [str(MANIFEST), __file__]),
            details="; ".join(gaps[:5]))
    print(f"gate-coverage: {result} — {checked} checked, {len(gaps)} gap(s)")
    return EXIT_OK if not gaps else EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())

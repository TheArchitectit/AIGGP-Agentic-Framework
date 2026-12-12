#!/usr/bin/env python3
# // spec: base-specs-01, rule-marker-01, spec-fmt-01, spec-fmt-02, spec-fmt-03, trace-01, trace-02, trace-03
"""Spec traceability gate: every openspec requirement ID needs a spec marker
(`// spec: <id>` or `# spec: <id>` — both comment styles count) in a source
file. Modes: advisory (exit 0, report) / blocking (exit 1).
Per-spec override via openspec/gate-config.json: {"specs": {"<capability>": "blocking"}}.
Exit codes: 0 pass, 1 uncovered in blocking mode, 2 usage/config error.

A requirement with no marker may instead carry an explicit disposition in
.guardrails/spec-dispositions.json:
  {"schema": 1, "dispositions": {"<id>": {"state": "WIRED|ABSENT|NOT_RUN|DIFFERS",
                                           "owner": "...", "reason": "...",
                                           "evidence": "..."}}}
--require-dispositions fails on any id that is neither marker-covered nor
dispositioned, on a WIRED/DIFFERS row with no marker, on an ABSENT/NOT_RUN row
whose id has a marker, on a malformed row, and on a stale id. The marker
ratchet counts markers only; dispositions never raise the proof floor.

Spec discovery covers BOTH standard OpenSpec layouts:
  openspec/specs/<capability>/spec.md          (published specs)
  openspec/changes/<change>/specs/**/*.md      (change packages, archive/ skipped)
Requirement IDs use the <!-- id: ... --> marker; heading-only specs are
reported as "0 requirement IDs in the supported format", never as "no specs
found" - a gate that misdescribes what it looked at cannot be trusted.

Coverage discovery is shared with the gap scanner via scripts/lib/
spec_discovery.py (SGA-05) — this script holds no regex of its own."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from spec_discovery import (  # noqa: E402
    collect_markers,
    collect_requirements,
    find_spec_files,
)


def load_config(root: Path) -> dict:
    cfg_path = root / "openspec" / "gate-config.json"
    if not cfg_path.exists():
        return {"default_mode": "advisory", "specs": {}}
    return json.loads(cfg_path.read_text(encoding="utf-8"))


DISPOSITION_STATES = {"WIRED", "ABSENT", "NOT_RUN", "DIFFERS"}


def load_dispositions(root: Path) -> dict:
    """Load and validate the disposition ledger; raise on malformed input."""
    path = root / ".guardrails" / "spec-dispositions.json"
    if not path.exists():
        raise FileNotFoundError(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != 1 \
            or not isinstance(data.get("dispositions"), dict):
        raise ValueError(
            f'{path}: expected {{"schema": 1, "dispositions": {{...}}}}')
    for rid, row in data["dispositions"].items():
        if not isinstance(row, dict):
            raise ValueError(f"{path}: disposition {rid!r} is not an object")
        state = row.get("state")
        if not isinstance(state, str) or state not in DISPOSITION_STATES:
            raise ValueError(
                f"{path}: {rid} has unknown state {state!r} "
                f"(expected one of {sorted(DISPOSITION_STATES)})")
        errors = []
        if not str(row.get("owner") or "").strip():
            errors.append(f"{rid} needs a non-empty owner")
        if state in {"ABSENT", "NOT_RUN"} and not str(row.get("reason") or "").strip():
            errors.append(f"{rid} ({state}) needs a non-empty reason")
        if state == "DIFFERS" and not str(row.get("evidence") or "").strip():
            errors.append(f"{rid} (DIFFERS) needs evidence")
        if errors:
            raise ValueError(f"{path}: " + "; ".join(errors))
    return data["dispositions"]


def disposition_problems(rid: str, row: dict, covered: bool) -> list[str]:
    """The contradictions between a disposition row and the marker truth."""
    problems = []
    state = row["state"]
    if state in {"WIRED", "DIFFERS"} and not covered:
        problems.append(f"{rid}: {state} but no source marker covers it")
    if state in {"ABSENT", "NOT_RUN"} and covered:
        problems.append(f"{rid}: {state} but a source marker claims it is built")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--report", action="store_true",
                        help="print per-requirement coverage detail")
    parser.add_argument("--ratchet", action="store_true",
                        help="fail when covered requirements drop below the "
                             "recorded floor (.guardrails/"
                             "traceability-ratchet.json, {\"min_covered\": "
                             "N}). Advisory-only coverage can silently "
                             "shrink; the floor makes regression visible "
                             "while unbuilt capabilities stay advisory.")
    parser.add_argument("--update-ratchet", action="store_true",
                        help="with --ratchet: raise the recorded floor to "
                             "the current covered count")
    parser.add_argument("--require-dispositions", action="store_true",
                        help="fail when any requirement is neither marker-"
                             "covered nor recorded in .guardrails/"
                             "spec-dispositions.json; validates every row")
    args = parser.parse_args()
    root = args.root.resolve()

    try:
        config = load_config(root)
        requirements = collect_requirements(root)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"spec-traceability: config/parse error: {exc}", file=sys.stderr)
        return 2

    total_ids = sum(len(r) for r in requirements.values())
    if total_ids == 0:
        spec_files = find_spec_files(root)
        if spec_files:
            print(f"spec-traceability: found {len(spec_files)} spec file(s) under "
                  "openspec/specs/ and openspec/changes/*/specs/ but 0 requirement IDs "
                  "in the supported <!-- id: name --> format. Add id markers to the "
                  "requirements this gate should track, or it stays a config error (exit 2).")
        else:
            print("spec-traceability: no spec files found under openspec/specs/ or "
                  "openspec/changes/*/specs/ (searched both OpenSpec layouts)")
        return 2

    markers = collect_markers(root)
    default_mode = config.get("default_mode", "advisory")
    per_spec = config.get("specs", {})
    instances = [rid for reqs in requirements.values() for rid in reqs]

    dispositions = {}
    if args.require_dispositions:
        try:
            dispositions = load_dispositions(root)
        except (OSError, ValueError) as exc:
            print(f"spec-traceability: dispositions: {exc}", file=sys.stderr)
            return 2

    blocking_failures = []
    unhandled = []
    disposition_failures = []
    for capability, reqs in requirements.items():
        mode = per_spec.get(capability, default_mode)
        for rid in reqs:
            covered = rid in markers
            row = dispositions.get(rid)
            if args.report:
                if covered:
                    state = "covered"
                elif row:
                    state = f"dispositioned ({row['state']})"
                else:
                    state = "UNCOVERED"
                print(f"{rid}: {state} (mode={mode})")
            if not covered and mode == "blocking":
                blocking_failures.append(rid)
            if args.require_dispositions:
                if row is None:
                    if not covered:
                        unhandled.append(rid)
                else:
                    disposition_failures.extend(
                        disposition_problems(rid, row, covered))
    known = set(instances)
    disposition_failures.extend(
        f"{rid}: disposition for an id not in the spec tree"
        for rid in sorted(set(dispositions) - known))
    dispositioned = sum(1 for rid in instances
                        if rid not in markers and rid in dispositions)
    unhandled_unique = list(dict.fromkeys(unhandled))

    # spec: rule-denominator-01
    # Both sides of this fraction count the SAME thing: requirement statements.
    # The denominator was always per-file (a delta package that reuses a sealed
    # id legitimately states it twice), while the numerator intersected a DEDUPED
    # set — so NeonDash reported "49/51 covered" with nothing uncovered: the two
    # reused ids were counted twice below and once above. Reuse is stated in the
    # summary line so the number is never a mystery again.
    total = total_ids
    covered_count = sum(1 for rid in instances if rid in markers)
    uncovered = total - covered_count
    unique_ids = len(set(instances))
    reused = total - unique_ids
    summary = f"spec-traceability: {covered_count}/{total} requirements covered"
    if reused:
        summary += (f" ({unique_ids} unique id(s), {reused} stated by more than "
                    "one spec — a delta reusing a sealed id)")
    print(summary)

    # D3 (audit 2026-12-12): both verdicts print before either returns. The
    # blocking failure keeps precedence for exit, but a broken ledger must not
    # be withheld until the next run — the reader fixes both in one pass.
    blocking_red = bool(blocking_failures)
    disposition_red = args.require_dispositions and bool(
        disposition_failures or unhandled_unique)
    if blocking_red:
        # Statements, evaluated per statement; the LIST is deduped, because
        # naming one id twice tells the reader nothing new about a red gate.
        unique_failures = list(dict.fromkeys(blocking_failures))
        print(f"spec-traceability: BLOCKING failures: {', '.join(unique_failures)}")
    if args.require_dispositions:
        print(f"spec-traceability: {dispositioned} dispositioned, "
              f"{len(unhandled_unique)} unhandled")
        for problem in list(dict.fromkeys(disposition_failures)):
            print(f"spec-traceability: {problem}")
        if unhandled_unique:
            print("spec-traceability: UNHANDLED requirement id(s): "
                  f"{', '.join(unhandled_unique)}")
    if blocking_red or disposition_red:
        return 1
    if uncovered:
        print(f"spec-traceability: advisory — {uncovered} uncovered requirement(s)")

    if args.ratchet:
        # fw-tr-01: the covered-count floor. A drop below the floor means
        # markers were deleted (or specs added without implementation) — a
        # regression the advisory mode alone would wave through.
        ratchet_path = root / ".guardrails" / "traceability-ratchet.json"
        try:
            recorded = json.loads(ratchet_path.read_text(encoding="utf-8")) \
                if ratchet_path.exists() else {}
        except (OSError, json.JSONDecodeError) as exc:
            print(f"spec-traceability: cannot read ratchet floor "
                  f"{ratchet_path}: {exc}", file=sys.stderr)
            return 2
        floor = recorded.get("min_covered")
        if floor is None:
            ratchet_path.parent.mkdir(parents=True, exist_ok=True)
            ratchet_path.write_text(json.dumps(
                {"min_covered": covered_count}, indent=1) + "\n", encoding="utf-8")
            print(f"spec-traceability: ratchet floor initialized at "
                  f"{covered_count} ({ratchet_path})")
        elif covered_count < floor:
            print(f"spec-traceability: RATCHET REGRESSION — {covered_count} "
                  f"covered is below the floor of {floor}. Markers were "
                  f"removed or specs outgrew the implementation.")
            return 1
        elif covered_count > floor:
            if args.update_ratchet:
                ratchet_path.write_text(json.dumps(
                    {"min_covered": covered_count}, indent=1) + "\n", encoding="utf-8")
                print(f"spec-traceability: ratchet floor raised to "
                      f"{covered_count}")
            else:
                print(f"spec-traceability: coverage grew above the floor "
                      f"({floor}) — raise it with --update-ratchet")
    return 0


if __name__ == "__main__":
    import gate_report
    sys.exit(gate_report.finish("spec-traceability", main(), standard=[__file__]))

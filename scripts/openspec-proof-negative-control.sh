#!/usr/bin/env bash
# // spec: rule-proof-01, rule-proof-02, rule-proof-03
# OpenSpec sha256 proof gate negative control.
#
# The proof gate reading green on a tree proves the tree is currently
# well-bound. It does NOT prove the gate would REFUSE missing or stale proof:
# a silently downgraded gate (a no-op, an always-succeeding exit) keeps every
# tree green and nobody knows the binding stopped being checked. So this
# control feeds the gate known-broken proof material and requires a rejection
# that NAMES the actual defect — a nonzero exit alone is not sufficient (a
# mis-staged probe also exits 1), so the gate's own words are required.
#
# Three probes against a throwaway tree (one capability, two requirements):
#   1. CANARY       — both requirements marked: build + check read OK.
#   2. UNPROVEN     — drop one marker: the gate refuses, naming "unproven"
#                     and the requirement id.
#   3. DRIFT        — rebuild, then change the source: the recorded sha256 no
#                     longer matches; the gate refuses, naming "hash-drift".
#
# ROOT BY LAYOUT, NOT ANCESTOR SEARCH (root-anchor-01): the framework lives in
# DevGate ($devgate_root); the probe tree is throwaway.
#
# Exit: 0 = the gate refused unproven + drift and named the defect, and the
# canary passed; 1 = anything else.

set -uo pipefail

script_dir="$(cd "$(dirname "$0")" && pwd)"
devgate_root="$(cd "$script_dir/.." && pwd)"
GATE="$devgate_root/scripts/openspec_proof_gate.py"
[ -f "$GATE" ] || { echo "NEGATIVE CONTROL FAIL: gate missing at $GATE" >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
probe="$tmp/probe"
mkdir -p "$probe/openspec/specs/control-cap" "$probe/src"

cat > "$probe/openspec/specs/control-cap/spec.md" <<'SPEC'
# control-cap Specification

## Purpose

Control fixture for the proof-gate negative control — two requirements, one
marker, so the canary proves and the probes prove refusal.

## Requirements

### Requirement: First control requirement

<!-- id: ctrl-req-01 -->

The control SHALL carry a source marker proving its coded work.

#### Scenario: marker present

- **WHEN** the source carries the marker
- **THEN** the requirement is proven with a sha256

### Requirement: Second control requirement

<!-- id: ctrl-req-02 -->

The control SHALL prove the gate refuses an unproven requirement.

#### Scenario: marker absent

- **WHEN** the source lacks the marker
- **THEN** the gate refuses, naming the requirement
SPEC

fail() { echo "openspec-proof NEGATIVE CONTROL FAIL: $1" >&2; exit 1; }

# 1. CANARY: both requirements marked -> build + check read OK.
printf '# spec: ctrl-req-01, ctrl-req-02\nprint("control")\n' > "$probe/src/control.py"
python3 "$GATE" --root "$probe" --build >/dev/null 2>&1 || fail "canary build"
out="$(python3 "$GATE" --root "$probe" --check 2>&1)"; rc=$?
[ $rc -eq 0 ] || fail "canary check exited $rc: $out"
printf '%s' "$out" | grep -q "OK" || fail "canary did not read OK: $out"

# 2. UNPROVEN refusal: drop the ctrl-req-02 marker -> the gate names it.
printf '# spec: ctrl-req-01\nprint("control")\n' > "$probe/src/control.py"
out="$(python3 "$GATE" --root "$probe" --check 2>&1)"; rc=$?
[ $rc -ne 0 ] || fail "unproven accepted (the gate read green)"
printf '%s' "$out" | grep -q "unproven" || fail "unproven not named: $out"
printf '%s' "$out" | grep -q "ctrl-req-02" || fail "ctrl-req-02 not named: $out"

# 3. DRIFT refusal: rebuild clean, then change the source -> the hash drifts.
printf '# spec: ctrl-req-01, ctrl-req-02\nprint("control")\n' > "$probe/src/control.py"
python3 "$GATE" --root "$probe" --build >/dev/null 2>&1 || fail "drift build"
printf '# spec: ctrl-req-01, ctrl-req-02\nprint("control CHANGED")\n' > "$probe/src/control.py"
out="$(python3 "$GATE" --root "$probe" --check 2>&1)"; rc=$?
[ $rc -ne 0 ] || fail "drift accepted (the gate read green)"
printf '%s' "$out" | grep -q "hash-drift" || fail "hash-drift not named: $out"

echo "openspec-proof negative control: the canary passed; the gate refused unproven "
echo "  (naming ctrl-req-02) and hash-drift (naming the drifted file) — the binding "
echo "  is enforced, not decorative."
# The uniform report: three probes evaluated (canary, unproven, drift).
python3 "$(dirname "$0")/gate_report.py" --name "proof negative control" --result OK \
  --checked 3 --surfaces "canary, unproven refusal, hash-drift refusal" \
  --subject-tree --root "$devgate_root" --standard "$0" --standard "$GATE" || exit $?
exit 0
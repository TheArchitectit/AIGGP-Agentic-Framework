# // spec: game-reg-01, game-reg-04, game-reg-05, game-reg-06
"""DG02-U-062..064 row-bound behavioral controls for the game-regression
family (batch-006 gaps).

Real calls only: every control drives the REAL `scripts/log_failure.py`
registry writer and the REAL `scripts/game_regression.py` scanner CLI.
Row-bound to the sealed conjuncts (batch-006):

  game-reg-04 (DG02-U-062) "The duplicate-append scenario requires the
    scanner to treat this as one pattern. The observed default path reported
    it twice." — RED-FIRST: the duplicate-report defect is reproduced against
    HEAD's reporting path and fixed there (see tasks.md / evidence.md).
  game-reg-05 (DG02-U-063) "The exercised registry entry used a synthetic
    literal. No accepted historical receipt associates the requirement's
    named NULL_DEREF case with its original Git window." — the current-tree
    behavior is proven here against the SHIPPED NULL_DEREF pattern table (not
    an inline copy) in a real staged git change; the historical conjunct is
    preserved verbatim and stays UNPROVEN.
  game-reg-01 (DG02-U-065) "The tests and CLI controls demonstrate behavior at
    the reviewed revision. The cited historical claim lacks an accepted
    closure bundle." — the ORPHAN_SIGNAL detection + pre-commit blocking pair
    is bound to a named node here; the historical conjunct stays UNPROVEN.
  game-reg-06 (DG02-U-064) "The logger checks the supplied metadata. No
    replay of the recorded inputs or comparison of a later divergence was
    established." — the recorded inputs are REPLAYED from the registry entry's
    own fields and a later divergence is adjudicated against that seed-logged
    replay by the real gate.

Determinism-harness limit (named honestly): this repository contains no game
engine, so the replay in the game-reg-06 control consumes the registry entry's
recorded `seed` + `input_trace` through a minimal deterministic driver defined
below. It demonstrates the RECORD's replay sufficiency and the gate's
adjudication contract — not any engine's determinism. Engine-side replay is
NOT_RUN here.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from game_regression import GAME_PATTERNS  # noqa: E402  (shipped table)

REPO = Path(__file__).resolve().parent.parent
SCRIPT_SCANNER = REPO / "scripts" / "game_regression.py"
SCRIPT_LOGGER = REPO / "scripts" / "log_failure.py"


def _scanner_env(tmp: Path) -> dict:
    # Minimal env so ambient DevGate configuration cannot leak into the run;
    # the interpreter's own loader vars are runtime, not gate input.
    env = {"DEVGATE_PROJECT_ROOT": str(tmp), "PATH": "/usr/bin:/bin",
           "HOME": str(tmp)}
    for loader_var in ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH",
                       "DYLD_FALLBACK_LIBRARY_PATH"):
        if os.environ.get(loader_var):
            env[loader_var] = os.environ[loader_var]
    return env


def _run_scanner(tmp: Path, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT_SCANNER), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=_scanner_env(tmp))


def _run_logger(*args, env_extra=None):
    env = dict(os.environ)
    env.pop("FAILURE_REGISTRY_PATH", None)
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(SCRIPT_LOGGER), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env=env)


def _append_failure(registry: Path, pattern: str, message: str) -> dict:
    """One REAL append through scripts/log_failure.py."""
    r = _run_logger("--error-message", message,
                    "--category", "runtime", "--severity", "high",
                    "--regression-pattern", pattern,
                    "--file-glob", "*.gd",
                    "--affected-files", "player.gd",
                    "--registry", str(registry))
    assert r.returncode == 0, r.stderr
    return json.loads(registry.read_text(encoding="utf-8").strip().splitlines()[-1])


# --- DG02-U-062 / game-reg-04: duplicate append is honest ------------------


def test_duplicate_append_is_honest_and_the_scanner_reports_one_pattern():
    """The scenario's "duplicate append is honest" (batch-006: "Logging the
    same failure twice preserved the first entry and appended the second.
    With default IDs, the scanner reported two hits on one line. The scenario
    calls for one."): a failure logged twice through the REAL logger leaves
    TWO untouched entries in the append-only registry, and the REAL scanner's
    default path treats them as ONE pattern — one report for the matching
    line, citing the registered entry."""
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        registry = tmp / ".guardrails" / "failure-registry.jsonl"
        registry.parent.mkdir(parents=True)
        pattern = r"get_node\(\"Player\"\)\s*\.\s*\w+"

        first = _append_failure(registry, pattern, "null deref on reload")
        second = _append_failure(registry, pattern, "null deref on reload")

        # Append-only honesty: the file holds BOTH entries, unedited, under
        # distinct ids (the audit trail is never rewritten).
        lines = [json.loads(l) for l in
                 registry.read_text(encoding="utf-8").splitlines() if l]
        assert [e["failure_id"] for e in lines] == \
            [first["failure_id"], second["failure_id"]]
        assert lines[0]["error_message"] == lines[1]["error_message"]
        assert lines[0]["regression_pattern"] == lines[1]["regression_pattern"]

        # The scanned source matches the pattern once.
        (tmp / "player.gd").write_text(
            'func _process(delta):\n'
            '    var p = node.get_node("Player").position\n', encoding="utf-8")

        r = _run_scanner(tmp, "--all", "--pre-commit")
        assert r.returncode == 1, (r.stdout, r.stderr)
        hits = [l for l in r.stdout.splitlines()
                if l.strip().startswith("REGISTRY:")]
        assert len(hits) == 1, \
            "one duplicated pattern must be reported once, not once per " \
            f"entry:\n{r.stdout}"
        assert first["failure_id"] in hits[0], \
            "the report cites the registered entry"
        assert "player.gd:2" in hits[0], "with file and line"


# --- DG02-U-063 / game-reg-05: registered pattern blocks changes -----------


def test_a_staged_change_matching_a_registered_null_deref_pattern_blocks_and_cites_the_entry():
    """The scenario's "reintroduced null-deref pattern" against the SHIPPED
    NULL_DEREF table (batch-006 note: the prior exercise used a synthetic
    literal): a real staged change matching a registered NULL_DEREF pattern
    makes the real scanner exit nonzero citing the registry entry, and the
    unstaged path evaluates the same way.

    The row's historical conjunct — the requirement's named NULL_DEREF case
    with its original Git window — is preserved verbatim in evidence.md and
    stays UNPROVEN: no test creates history."""
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        env = _scanner_env(tmp)

        def git(*args):
            return subprocess.run(
                ["git", "-c", "user.email=q@example.com", "-c",
                 "user.name=qualification", *args],
                cwd=str(tmp), check=True, capture_output=True, env=env)

        git("init", "-q", ".")
        registry = tmp / ".guardrails" / "failure-registry.jsonl"
        registry.parent.mkdir(parents=True)
        # The registered pattern is the SHIPPED NULL_DEREF rule text — the
        # game-class family the requirement names — not a made-up literal.
        shipped = GAME_PATTERNS["NULL_DEREF"][0]
        entry = _append_failure(registry, shipped,
                                "null deref on scene reload (registered)")
        (tmp / "player.gd").write_text(
            'func _process(delta):\n'
            '    var n = node.get_node("Player")\n'
            '    var p = n.position\n', encoding="utf-8")
        git("add", "player.gd", ".guardrails/failure-registry.jsonl")
        git("commit", "-q", "-m", "baseline")

        # Reintroduce the registered NULL_DEREF shape as a change.
        (tmp / "player.gd").write_text(
            'func _process(delta):\n'
            '    var p = node.get_node("Player").position\n', encoding="utf-8")

        # Unstaged: the change is evaluated and blocks.
        r = _run_scanner(tmp, "--unstaged", "--pre-commit")
        assert r.returncode == 1, (r.stdout, r.stderr)
        assert entry["failure_id"] in r.stdout
        assert "player.gd:2" in r.stdout

        # Staged: the same change blocks the same way, entry cited.
        git("add", "player.gd")
        r = _run_scanner(tmp, "--staged", "--pre-commit")
        assert r.returncode == 1, (r.stdout, r.stderr)
        assert entry["failure_id"] in r.stdout
        assert "player.gd:2" in r.stdout


# --- DG02-U-064 / game-reg-06: seeded replay and divergence adjudication ----


def _simulate_crash(seed: str, inputs: list) -> str:
    """Deterministic crash driver.

    Synthetic (R9) and named as such: no game engine exists in this
    repository, so the replay contract is driven over a minimal deterministic
    fold of (seed, input trace) -> crash signature. It demonstrates that the
    REGISTRY ENTRY'S recorded fields are sufficient to replay the run that
    produced the crash and to compare a later run against it — not any
    engine's determinism."""
    import hashlib
    material = json.dumps([str(seed), list(inputs)], sort_keys=True)
    return "crash:" + hashlib.sha256(material.encode()).hexdigest()[:16]


def test_a_gameplay_crash_replays_from_its_recorded_inputs_and_a_divergence_demands_the_seeded_replay():
    """The scenario's "unseeded crash is not comparable" plus the row's named
    gap (batch-006: "Replay and adjudication of a later divergence remain
    unverified"): the REAL logger records the seed and input trace of the run
    that produced the crash; that recorded pair REPLAYS to the same crash; and
    the REAL gate refuses to treat a later divergence as a regression until a
    seed-logged replay is supplied — the divergence is adjudicated by
    comparison against the seed-logged replay, not taken on trust."""
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        registry = tmp / "crash-registry.jsonl"

        # The run that produced the crash: recorded inputs + seed.
        trace = tmp / "inputs.jsonl"
        inputs = ["tap:0", "tap:1", "jump:42"]
        trace.write_text(json.dumps(inputs), encoding="utf-8")
        crash_signature = _simulate_crash("4242", inputs)

        r = _run_logger("--error-message", "null deref on scene reload",
                        "--gameplay-crash",
                        "--seed", "4242", "--input-trace", str(trace),
                        "--registry", str(registry))
        assert r.returncode == 0, r.stderr
        entry = json.loads(registry.read_text(encoding="utf-8").strip())
        assert entry["kind"] == "gameplay-crash"
        assert entry["seed"] == "4242"
        assert entry["input_trace"] == str(trace)

        # REPLAY of the recorded inputs: consuming ONLY the registry entry's
        # recorded fields reproduces the recorded crash.
        replay_inputs = json.loads(
            Path(entry["input_trace"]).read_text(encoding="utf-8"))
        assert _simulate_crash(entry["seed"], replay_inputs) == crash_signature

        # A later divergence: the same seed, mutated inputs — a different
        # outcome than the seed-logged replay produced.
        divergent_inputs = ["tap:0", "tap:1", "jump:43"]
        divergence = _simulate_crash("4242", divergent_inputs)
        assert divergence != crash_signature

        # The gate refuses to mark the divergence a regression WITHOUT the
        # seed-logged replay and demands one by name.
        r = _run_logger("--error-message", "divergence on frame 42",
                        "--gameplay-crash",
                        "--registry", str(registry))
        assert r.returncode == 1, (r.stdout, r.stderr)
        assert "refusing to register it as a regression" in r.stderr
        assert "rerun seeded and log the replay" in r.stderr
        assert registry.read_text(encoding="utf-8").strip().count("\n") == 0, \
            "a refused divergence must not be registered"

        # With the seed-logged replay's own (seed, trace) the divergence is
        # registered as comparable evidence...
        div_trace = tmp / "divergent-inputs.jsonl"
        div_trace.write_text(json.dumps(divergent_inputs), encoding="utf-8")
        r = _run_logger("--error-message", "divergence on frame 42",
                        "--gameplay-crash",
                        "--seed", "4242", "--input-trace", str(div_trace),
                        "--registry", str(registry))
        assert r.returncode == 0, r.stderr
        entries = [json.loads(l) for l in
                   registry.read_text(encoding="utf-8").splitlines() if l]
        assert len(entries) == 2

        # ... and the adjudication is a COMPARISON against the seed-logged
        # replay: the replay reproduces the original crash, the later run
        # diverges from it, and both claims rest on the recorded inputs.
        original_replay = _simulate_crash(
            entries[0]["seed"],
            json.loads(Path(entries[0]["input_trace"]).read_text(encoding="utf-8")))
        later_replay = _simulate_crash(
            entries[1]["seed"],
            json.loads(Path(entries[1]["input_trace"]).read_text(encoding="utf-8")))
        assert original_replay == crash_signature
        assert later_replay == divergence != original_replay


# --- DG02-U-065 / game-reg-01: ORPHAN_SIGNAL detection blocks pre-commit ----


def test_a_pressed_signal_connection_reports_orphan_signal_and_pre_commit_blocks():
    """game-reg-01's "orphaned signal detected" + "pre-commit blocking"
    scenarios as one row-bound receipt (the prior selection covered the guard
    window, preload and comment cases only; the pressed-signal hit was
    observed ad hoc): the REAL scanner reports the ORPHAN_SIGNAL hit with
    pattern class, file and line, and `--pre-commit` exits nonzero after the
    summary."""
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "sample.gd").write_text(
            'func _ready():\n'
            '    btn.connect("pressed", on_click)\n', encoding="utf-8")
        r = _run_scanner(tmp, "--all", "--pre-commit")
        assert r.returncode == 1, (r.stdout, r.stderr)
        hits = [l for l in r.stdout.splitlines()
                if l.strip().startswith("ORPHAN_SIGNAL:")]
        assert len(hits) == 1, r.stdout
        assert "sample.gd:2" in hits[0]
        assert "=== Game Regression Summary ===" in r.stdout

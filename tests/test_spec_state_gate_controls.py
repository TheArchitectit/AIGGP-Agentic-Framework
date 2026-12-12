# // spec: spec-state-01, spec-state-02, spec-state-03, spec-state-04, spec-state-05,
# // spec: spec-state-06, spec-state-07
"""The spec-state gate's behavioral controls (spec-state-01, spec-state-02,
spec-state-03, spec-state-05, spec-state-06, spec-state-07) — the real gate
(scripts/spec_state_gate.py) driven against synthetic git trees in tmp.

The gate is the implementation; these controls build the trees it must judge:
a hand-edited `Status:` line that tries to establish a transition without
authority, a terminal row whose sealed bundle is missing (and the positive
control whose bundle validates), and a spec reported terminal while a
requirement is still WIRED. The negative-control shell battery
(scripts/spec-state-validate-negative-control.sh) is the same gate's
shell-level companion; these are its pytest controls.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GATE = REPO / "scripts" / "spec_state_gate.py"
sys.path.insert(0, str(REPO))

from hub.coherence import canon  # noqa: E402

GIT_ENV = {**os.environ,
           "GIT_AUTHOR_NAME": "control", "GIT_AUTHOR_EMAIL": "c@c",
           "GIT_COMMITTER_NAME": "control", "GIT_COMMITTER_EMAIL": "c@c"}

SPEC = """# demo Specification

## Purpose
The demo capability.

## Requirements

### Requirement: First requirement
<!-- id: demo-req-01 -->
The demo requirement SHALL do the demo thing.

#### Scenario: the demo runs
- **WHEN** the demo runs
- **THEN** the demo result is recorded
"""

CLOSURE = """
## Requirement Closure

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `demo-req-01` (First requirement) | **{state}** | `scripts/demo.py` | `scripts/demo.py` |
"""

DEMO_SOURCE = "# // spec: demo-req-01\n\"\"\"The demo implementation.\"\"\"\n"


def _git(tmp: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(tmp), env=GIT_ENV,
                       capture_output=True, text=True)
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout.strip()


def _write(tmp: Path, rel: str, text: str) -> None:
    p = tmp / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _repo(tmp: Path, spec: str, *, closure: str = "",
          extra_files: dict | None = None) -> str:
    """Init the synthetic repo, write the tree, commit; return the SHA."""
    tmp.mkdir(parents=True, exist_ok=True)
    for d in (".git", "openspec", "scripts"):
        q = tmp / d
        if q.exists():
            subprocess.run(["rm", "-rf", str(q)], check=False)
    _git(tmp, "init", "-q")
    _write(tmp, "openspec/specs/demo/spec.md", spec + closure)
    _write(tmp, "scripts/demo.py", DEMO_SOURCE)
    for rel, text in (extra_files or {}).items():
        _write(tmp, rel, text)
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "base")
    return _git(tmp, "rev-parse", "HEAD")


def _gate(tmp: Path, base: str, head: str = "HEAD") -> tuple[int, str]:
    r = subprocess.run(
        [sys.executable, str(GATE), "--repo", str(tmp),
         "--base", base, "--head", head],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _row(tmp: Path, *, base: str, landed: str, to: str, tests: list,
         evidence: str, digest: str) -> None:
    _write(tmp, "openspec/state-ledger.jsonl", json.dumps({
        "schema": "v1", "spec": "demo", "req": "demo-req-01",
        "from": "WIRED", "to": to, "opened_commit": base,
        "landed_commit": landed, "tests": tests, "evidence": evidence,
        "evidence_digest": digest, "at": "2026-12-11T00:00:00Z",
    }, sort_keys=True) + "\n")


def _commit(tmp: Path, msg: str) -> str:
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", msg)
    return _git(tmp, "rev-parse", "HEAD")


def _seal_bundle(tmp: Path, rel: str, tests: dict, *,
                 base: str | None = None) -> str:
    """Seal a real bundle (the evidence contract) and return its digest.

    `base`: the run's base — when given, the bundle seals the run citation
    (run.json: the command + the base, the G7 contract: the records cite
    the run, never a bare assertion); without it, the pre-citation shape
    (the gate names the missing citation).
    """
    bdir = tmp / rel
    bdir.mkdir(parents=True, exist_ok=True)
    tests_raw = canon.canon({"tests": tests})
    closure_raw = canon.canon({
        "assertion_id": "demo-req-01-rebinding-closure",
        "expected": "demo-req-01 has an independently accepted evidence "
                    "bundle: its scenarios are bound to named tests.",
        "finding_key": "spec-state-control",
        "observed": "The control's terminal row carries this sealed bundle.",
        "verdict": "ACCEPTED"})
    docs: list[tuple[str, bytes]] = [("tests.json", tests_raw),
                                     ("closure.json", closure_raw)]
    if base is not None:
        run_raw = canon.canon({
            "command": "python3 -m pytest -q " + next(iter(tests)),
            "head": base,
            "ran_at": "2026-12-11T00:00:00Z",
            "result": "passed"})
        (bdir / "run.json").write_bytes(run_raw)
        docs.append(("run.json", run_raw))
    (bdir / "tests.json").write_bytes(tests_raw)
    (bdir / "closure.json").write_bytes(closure_raw)
    manifest = {
        "api_version": "devgate.spec-coherence.evidence/v1",
        "objects": [
            {"path": name,
             "digest": canon.digest_bytes("evidence-manifest/v1", raw),
             "media_type": "application/json",
             "assertion_id": "demo-req-01-rebinding-closure",
             "retention_class": "standard", "redacted": False}
            for name, raw in docs],
    }
    digest = canon.digest_obj("evidence-manifest/v1", manifest)
    (bdir / "evidence-manifest.json").write_bytes(canon.canon(manifest))
    return digest


# --- spec-state-02: prose is not state ----------------------------------------

def test_spec_state_02_hand_edited_status_is_not_a_transition(tmp_path):
    """spec-state-02 scenario: status line edited by hand.

    A spec's `Status:` line edited to CLOSED with no closure table, no ledger
    row, and no bounding commits: the gate derives the changed set from the
    diff and reconciles it against the rows — the prose edit changed a
    requirement's state with no authority, and the gate FAILS rather than
    accepting the prose as state.
    """
    tmp = tmp_path / "repo"
    base = _repo(tmp, SPEC)
    # The hand edit: a Status line in the preamble, nothing else.
    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC.replace("## Purpose", "Status: CLOSED\n\n## Purpose"))
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "the hand edit")

    rc, out = _gate(tmp, base)
    assert rc == 1, out
    # Since 2026-12-12 the status line is its own ledger subject, so the
    # violation names the spec, not a requirement whose cell never moved.
    assert "demo/spec-status" in out, out
    assert "state changed" in out and "no ledger row" in out, out
    assert "a transition without authority" in out, out


# --- spec-state-05: the sealed bundle is the evidence -------------------------

def test_spec_state_05_terminal_row_without_a_sealed_bundle(tmp_path):
    """spec-state-05 scenario: asserted but unexercised.

    A terminal row whose bundle does not exist: the gate fails closed (the
    bundle is checked with the existing evidence validator, never a parallel
    mechanism) and does not downgrade the failure to a warning. The positive
    control: the same row over a real sealed bundle whose tests.json records
    the named test as passed — the gate accepts.
    """
    tmp = tmp_path / "repo"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))

    # The head tree: the cell re-promotes, the row lands, and the marker
    # file is touched so the row's window carries the implementation.
    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC + CLOSURE.format(state="EXERCISED"))
    _write(tmp, "scripts/demo.py", DEMO_SOURCE + "# sealed\n")
    sha2 = _commit(tmp, "the terminal row")
    _row(tmp, base=base, landed=sha2, to="EXERCISED",
         tests=["scripts/demo.py"],
         evidence="openspec/evidence/demo-missing",
         digest="sha256:" + "0" * 64)
    head = _commit(tmp, "the row's window")

    rc, out = _gate(tmp, base, head)
    assert rc == 1, out
    assert "evidence bundle" in out and "does not exist" in out, out

    # The positive control: a real sealed bundle, the named test passed,
    # the run cited (G7).
    digest = _seal_bundle(tmp, "openspec/evidence/demo-bundle",
                          {"scripts/demo.py": "passed"}, base=sha2)
    _row(tmp, base=base, landed=sha2, to="EXERCISED",
         tests=["scripts/demo.py"],
         evidence="openspec/evidence/demo-bundle", digest=digest)
    _commit(tmp, "the sealed bundle")

    rc, out = _gate(tmp, base)
    assert rc == 0, out
    assert "reconciled" in out, out


# --- spec-state-05 (G7): the records cite the run -------------------------------

def test_spec_state_05_terminal_row_whose_bundle_cites_no_run(tmp_path):
    """G7: the records cite the run — command + base.

    A terminal row over a sealed bundle with NO run citation — the
    pre-citation shape: the bare `passed` records assert green without
    citing the run. The bundle validates and every record is passed, and
    the gate still names the missing citation rather than accepting the
    bare assertion (the negative control for the citation check).
    """
    tmp = tmp_path / "repo"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))

    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC + CLOSURE.format(state="EXERCISED"))
    _write(tmp, "scripts/demo.py", DEMO_SOURCE + "# sealed\n")
    sha2 = _commit(tmp, "the terminal row")
    digest = _seal_bundle(tmp, "openspec/evidence/demo-uncited",
                          {"scripts/demo.py": "passed"})
    _row(tmp, base=base, landed=sha2, to="EXERCISED",
         tests=["scripts/demo.py"],
         evidence="openspec/evidence/demo-uncited", digest=digest)
    _commit(tmp, "the row's window")

    rc, out = _gate(tmp, base)
    assert rc == 1, out
    assert "run citation" in out, out
    assert "never a bare assertion" in out, out


# --- spec-state-06: terminal only when every requirement is exercised ---------

def test_spec_state_06_terminal_spec_with_a_wired_requirement(tmp_path):
    """spec-state-06: a spec is terminal only when every requirement is
    exercised.

    The spec reports itself terminal (Status: CLOSED) while its one
    requirement's cell is still WIRED: the ledger's authority and the prose
    disagree, and the gate names the non-terminal requirement rather than
    letting the terminal status stand.
    """
    tmp = tmp_path / "repo"
    lying = SPEC.replace("## Purpose", "Status: CLOSED\n\n## Purpose")
    _repo(tmp, lying, closure=CLOSURE.format(state="WIRED"))
    # A second commit so the range is non-empty; the spec is untouched.
    _write(tmp, "scripts/demo.py", DEMO_SOURCE + "# touched\n")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "an unrelated touch")

    rc, out = _gate(tmp, "HEAD~1")
    assert rc == 1, out
    assert "Status line says terminal" in out, out
    assert "demo-req-01" in out, out
    assert "not EXERCISED" in out, out

# --- spec-state-01: the two records are ONE diff ------------------------------

def test_spec_state_01_cell_edit_without_a_row(tmp_path):
    """spec-state-01 scenario: closure cell edited without a ledger row.

    The cell moves WIRED -> EXERCISED between base and HEAD with no ledger
    row in the range: the gate fails naming the requirement — a transition
    without recorded authority. The reverse pair: a row added while the
    state stays put fails the same way (the two records disagree and
    neither can be trusted alone).
    """
    tmp = tmp_path / "cell-only"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))
    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC + CLOSURE.format(state="EXERCISED"))
    head = _commit(tmp, "the cell promotes itself")
    rc, out = _gate(tmp, base, head)
    assert rc == 1, out
    assert "demo-req-01: state changed" in out and "no ledger row" in out, out

    # The reverse: the row lands, the cell never moves.
    tmp = tmp_path / "row-only"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))
    _write(tmp, "openspec/state-ledger.jsonl", json.dumps({
        "schema": "v1", "spec": "demo", "req": "demo-req-01",
        "from": "EXERCISED", "to": "WIRED", "opened_commit": base,
        "landed_commit": "", "tests": ["scripts/demo.py"],
        "at": "2026-12-11T00:00:00Z",
    }, sort_keys=True) + "\n")
    # The landed commit must differ from the opened one and touch the
    # marker-carrying source: the row commit rewrites the demo source.
    (tmp / "scripts" / "demo.py").write_text(
        DEMO_SOURCE + "# the marker stays resident\n", encoding="utf-8")
    head = _commit(tmp, "a row with nothing to show for")
    # Rewrite the row now that both commits exist (landed = head).
    row = json.loads((tmp / "openspec" / "state-ledger.jsonl")
                     .read_text(encoding="utf-8"))
    row["landed_commit"] = head
    _write(tmp, "openspec/state-ledger.jsonl", json.dumps(row, sort_keys=True) + "\n")
    head = _commit(tmp, "the row names its landing")
    rc, out = _gate(tmp, base, head)
    assert rc == 1, out
    assert "did not change" in out and "a row with no state edit" in out, out


# --- spec-state-03: the citation resolves, orders, and is distinct ------------

def test_spec_state_03_unresolvable_citation_fails_closed(tmp_path):
    """spec-state-03 scenario: unresolvable citation.

    A row citing a commit that does not resolve in reachable history: the
    gate fails closed and the requirement cannot be terminal. And a row
    whose opened and landed commits are the SAME commit is rejected too —
    declared-at-write cannot masquerade as planned-then-delivered.
    """
    tmp = tmp_path / "unresolvable"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))
    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC + CLOSURE.format(state="EXERCISED"))
    head = _commit(tmp, "promote")
    dead = "f" * 40
    _row(tmp, base=dead, landed=head, to="EXERCISED",
         tests=["scripts/demo.py"], evidence="openspec/evidence/demo",
         digest="sha256:" + "0" * 64)
    _commit(tmp, "the row")
    rc, out = _gate(tmp, base, "HEAD")
    assert rc == 1, out
    assert "opened_commit" in out and "does not resolve" in out, out

    # The single-commit declaration: opened == landed.
    tmp = tmp_path / "same-commit"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))
    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC + CLOSURE.format(state="EXERCISED"))
    head = _commit(tmp, "promote")
    _row(tmp, base=head, landed=head, to="EXERCISED",
         tests=["scripts/demo.py"], evidence="openspec/evidence/demo",
         digest="sha256:" + "0" * 64)
    _commit(tmp, "the row")
    rc, out = _gate(tmp, base, "HEAD")
    assert rc == 1, out
    assert "equals landed_commit" in out, out


# --- spec-state-04: the window must touch a marked file -----------------------

def test_spec_state_04_window_without_a_marked_file_fails(tmp_path):
    """spec-state-04 scenario: unrelated commit cited.

    The cell promotes and the row lands, but the opened..landed window
    touches only files that carry no `spec: demo-req-01` marker (here, the
    spec's own closure table): the gate fails naming the requirement and the
    empty marker intersection, so a state edit cannot stand in for work at
    the declared location. The positive control is the spec-state-05 sealed
    bundle case, whose landing commit rewrites scripts/demo.py, which does
    carry the marker.
    """
    tmp = tmp_path / "no-marker"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))
    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC + CLOSURE.format(state="EXERCISED"))
    landed = _commit(tmp, "the cell promotes with no work at the location")
    _row(tmp, base=base, landed=landed, to="EXERCISED",
         tests=["scripts/demo.py"], evidence="openspec/evidence/demo",
         digest="sha256:" + "0" * 64)
    _commit(tmp, "the row")
    rc, out = _gate(tmp, base, "HEAD")
    assert rc == 1, out
    assert "carries 'spec: demo-req-01'" in out, out
    assert "no file changed" in out, out

    # The control: the same row over a window that DOES touch the marked
    # source reaches the evidence check instead (a different verdict).
    tmp = tmp_path / "marked-window"
    base = _repo(tmp, SPEC, closure=CLOSURE.format(state="WIRED"))
    _write(tmp, "openspec/specs/demo/spec.md",
           SPEC + CLOSURE.format(state="EXERCISED"))
    _write(tmp, "scripts/demo.py", DEMO_SOURCE + "# the work lands here\n")
    landed = _commit(tmp, "the work lands at the declared location")
    digest = _seal_bundle(tmp, "openspec/evidence/demo-bundle",
                          {"scripts/demo.py": "passed"}, base=landed)
    _row(tmp, base=base, landed=landed, to="EXERCISED",
         tests=["scripts/demo.py"], evidence="openspec/evidence/demo-bundle",
         digest=digest)
    _commit(tmp, "the row and its bundle")
    rc, out = _gate(tmp, base, "HEAD")
    assert rc == 0, out
    assert "reconciled" in out, out


# --- spec-state-07: the index is generated, and drift fails -------------------

def test_spec_state_07_hand_edited_index_fails_the_check(tmp_path):
    """spec-state-07 scenario: hand-edited index.

    The generator writes openspec/INDEX.md; a status changed by hand in the
    committed file without a corresponding spec or ledger change makes the
    check mode regenerate to a temporary path, find the divergence, and
    fail — the file's claim about being generated must match how it is
    actually produced.
    """
    tmp = tmp_path / "index"
    _repo(tmp, SPEC, closure=CLOSURE.format(state="EXERCISED"))
    index = REPO / "scripts" / "spec_index.py"

    def check() -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(index), "--repo", str(tmp), "--check"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=120)

    # The generated state: the index file must exist for the generator to
    # address (its contract rewrites the committed file), so the placeholder
    # is replaced by --write.
    (tmp / "openspec" / "INDEX.md").write_text("# placeholder\n",
                                               encoding="utf-8")
    written = subprocess.run(
        [sys.executable, str(index), "--repo", str(tmp), "--write"],
        capture_output=True, text=True, timeout=120)
    assert written.returncode == 0, written.stderr
    assert check().returncode == 0, "the generated index checks clean"

    # The hand edit: one status changed, no spec or ledger change behind it.
    path = tmp / "openspec" / "INDEX.md"
    text = path.read_text(encoding="utf-8")
    tampered = text.replace("EXERCISED", "CLOSED", 1)
    assert tampered != text
    path.write_text(tampered, encoding="utf-8")
    r = check()
    assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
    combined = (r.stdout or "") + (r.stderr or "")
    assert "INDEX" in combined or "index" in combined, combined


def test_spec_files_at_reads_the_docs_tree_layout(tmp_path):
    """A docs-tree repo must not evaluate zero specs (2026-12-12).

    radicalopenmcp keeps its packages flat in `docs/openspec/specs/*.md`; the
    gate's own discovery globbed `openspec/specs/<cap>/spec.md` only, so it
    read zero specs there and reported NOT_RUN — honest zero-input, but the
    ledger went unvalidated. The discovery now matches spec_discovery.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location("spec_state_gate_under_test", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    tmp = tmp_path / "docs-tree"
    tmp.mkdir()
    _git(tmp, "init", "-q")
    _write(tmp, "docs/openspec/specs/flat-cap.md",
           "# flat-cap\n\n### Requirement: flat\n<!-- id: flat-01 -->\n")
    _write(tmp, "docs/openspec/specs/nested/spec.md",
           "# nested\n\n### Requirement: nest\n<!-- id: nest-01 -->\n")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "base")

    found = mod.spec_files_at(tmp, "HEAD")
    assert "docs/openspec/specs/flat-cap.md" in found
    assert "docs/openspec/specs/nested/spec.md" in found


def test_status_line_correction_has_a_legal_row(tmp_path):
    """A spec-scoped status correction reconciles (2026-12-12).

    Before the fix the status line was folded into EVERY requirement's
    signature: editing it marked all requirements changed, each needing a row
    whose from == to, which validate_row rejects — so a status correction could
    never be recorded honestly. The status is now its own ledger subject
    (`spec-status`), and the ratchet no longer demands rows for requirements
    that never moved.
    """
    tmp = tmp_path / "status-repo"
    tmp.mkdir()
    _git(tmp, "init", "-q")
    _write(tmp, "openspec/specs/demo/spec.md",
           "> **Status: CLOSED**\n\n" + SPEC +
           "\n## Requirement Closure\n\n| Requirement | Status | Implementation | Verification |\n"
           "| --- | --- | --- | --- |\n"
           "| `demo-req-01` (First requirement) | **EXERCISED** | `scripts/demo.py` | `scripts/demo.py` |\n")
    _write(tmp, "scripts/demo.py", DEMO_SOURCE)
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "base")
    base = _git(tmp, "rev-parse", "HEAD")

    # a landing commit inside the window
    _write(tmp, "docs/note.md", "landing\n")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "landing")
    landed = _git(tmp, "rev-parse", "HEAD")

    # the status correction + its spec-scoped row, one diff
    spec = (tmp / "openspec/specs/demo/spec.md").read_text().replace(
        "**Status: CLOSED**", "**Status: PARTIAL**")
    (tmp / "openspec/specs/demo/spec.md").write_text(spec, encoding="utf-8")
    _write(tmp, "openspec/state-ledger.jsonl", json.dumps({
        "schema": "v1", "spec": "demo", "req": "spec-status",
        "from": "CLOSED", "to": "PARTIAL",
        "opened_commit": base, "landed_commit": landed,
        "tests": [], "at": "2026-12-12T00:00:00Z",
    }) + "\n")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "status correction")

    rc, out = _gate(tmp, base)
    assert rc == 0, out
    assert "spec-state: OK" in out

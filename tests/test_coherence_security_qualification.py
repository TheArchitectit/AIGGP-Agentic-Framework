# // spec: coh-sec-01
"""Qualification controls for repository-supplied path containment — through
the COMPLETE service.

DG02-U-105 (batch 009) recorded the gap: "Establish named-path and
invalid-input exit-class behavior through the complete service and accepted
historical evidence." The existing controls (tests/test_gate_containment.py,
tests/test_hub_coherence_containment.py) pin the primitive and the resolvers
at unit level; these controls run `python3 -m hub.coherence --request` end to
end and bind the sealed clauses:

  * traversal, absolute, NUL-bearing and escaping-symlink inventory paths are
    rejected as INVALID INPUT (exit 30 class) with the offending path NAMED
    in the rejection reason;
  * an assertion selector that resolves outside the subject tree is UNRESOLVED
    with a stable containment reason;
  * no content from outside the root appears in stdout, stderr, the result
    document, findings, or any sealed-evidence output — the observable form
    of "rejected before any read".

Everything is real: real fixture trees on disk, real digests, the real CLI
subprocess. The planted HOST SECRET is the only synthetic input.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from tests.fixtures.coherence import fixtures as fx  # noqa: E402
from hub.coherence import result as result_mod  # noqa: E402

SECRET = "LEAKED-HOST-SECRET-SENTINEL"


def _run(req_path: Path, out_dir: Path):
    """Invoke the real coherence service CLI; return (exit, result doc)."""
    r = subprocess.run(
        [sys.executable, "-m", "hub.coherence", "--request", str(req_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env={**os.environ, **fx.cli_env()})
    rp = out_dir / "result.json"
    doc = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    return r.returncode, doc, (r.stdout + r.stderr)


def _assert_no_leak(base: Path, output: str, doc, planted):
    """The sentinel's only home is the file we planted."""
    assert SECRET not in output, f"host content reached the log stream: {output[:400]}"
    if doc is not None:
        assert SECRET not in json.dumps(doc), \
            f"host content reached the result document: {doc}"
    holders = []
    for path in base.rglob("*"):
        if not path.is_file() or path.is_symlink() or path in planted:
            continue
        try:
            if SECRET.encode() in path.read_bytes():
                holders.append(path)
        except OSError:
            continue
    assert holders == [], f"host content leaked into outputs: {holders}"


def _inventory_case(tmp: Path, entry_path, plant):
    """Build a fixture world whose package inventory names `entry_path`,
    planted with the host secret outside the package root."""
    base = tmp / "case"
    req, out = fx.build_root(base)
    secret = base / "secret.txt"
    secret.write_text(f"# product: {SECRET}\n", encoding="utf-8")
    pkg = base / "openspec"
    planted = {secret}
    if plant == "symlink":
        link = pkg / "link.json"
        link.symlink_to(secret)
        planted.add(link)
    doc = json.loads((pkg / "package.json").read_text(encoding="utf-8"))
    doc["normative_inventory"].append(
        {"path": entry_path, "kind": "normative", "digest": "sha256:" + "0" * 64})
    (pkg / "package.json").write_text(json.dumps(doc), encoding="utf-8")
    code, res, output = _run(req, out)
    return code, res, output, base, planted, out


def test_an_inventory_traversal_is_invalid_input_naming_the_escaping_path(tmp_path):
    """Scenario 'inventory traversal': resolution fails as invalid input and
    no bytes outside the root are read."""
    code, res, output, base, planted, _ = _inventory_case(tmp_path, "../secret.txt", None)
    assert code == result_mod.EXIT_INVALID_INPUT, (code, res)
    error = res["error"]
    assert error["class"] == "invalid-input", error
    assert error["stage"] == "package-resolution", error
    assert "../secret.txt" in error["reason"], f"the offending path must be named: {error}"
    _assert_no_leak(base, output, res, planted)


def test_an_absolute_inventory_path_is_invalid_input_naming_the_path(tmp_path):
    base = tmp_path / "case"
    req, out = fx.build_root(base)
    secret = base / "secret.txt"
    secret.write_text(f"# product: {SECRET}\n", encoding="utf-8")
    pkg = base / "openspec"
    doc = json.loads((pkg / "package.json").read_text(encoding="utf-8"))
    doc["normative_inventory"].append(
        {"path": str(secret), "kind": "normative", "digest": "sha256:" + "0" * 64})
    (pkg / "package.json").write_text(json.dumps(doc), encoding="utf-8")
    code, res, output = _run(req, out)
    assert code == result_mod.EXIT_INVALID_INPUT, (code, res)
    assert res["error"]["class"] == "invalid-input", res
    assert str(secret) in res["error"]["reason"], \
        f"the offending path must be named: {res['error']}"
    _assert_no_leak(base, output, res, {secret})


def test_a_nul_bearing_inventory_path_is_invalid_input_naming_the_path(tmp_path):
    code, res, output, base, planted, _ = _inventory_case(
        tmp_path, "specs/a\u0000.json", None)
    assert code == result_mod.EXIT_INVALID_INPUT, (code, res)
    assert res["error"]["class"] == "invalid-input", res
    assert "specs/a" in res["error"]["reason"], \
        f"the offending path must be named (NUL escaped): {res['error']}"
    _assert_no_leak(base, output, res, planted)


def test_a_symlinked_inventory_escape_is_rejected_before_its_target_is_read(tmp_path):
    """Escaping symlink: the entry lives INSIDE the package root but resolves
    outside it. The rejection names the entry and the secret's content is
    never observed."""
    code, res, output, base, planted, _ = _inventory_case(
        tmp_path, "link.json", "symlink")
    assert code == result_mod.EXIT_INVALID_INPUT, (code, res)
    assert res["error"]["class"] == "invalid-input", res
    assert "link.json" in res["error"]["reason"], \
        f"the offending path must be named: {res['error']}"
    _assert_no_leak(base, output, res, planted)


def test_a_selector_that_escapes_the_subject_tree_is_unresolved_and_leaks_nothing(tmp_path):
    """Scenario 'selector exfiltration': the assertion is UNRESOLVED with a
    stable containment reason, and no content from outside the subject tree
    appears in findings or sealed evidence."""
    base = tmp_path / "case"
    req, out = fx.build_root(base, assertions=[fx.assertion(
        subjects=[{"kind": "file", "path": "../secret.txt"}])])
    secret = base / "secret.txt"
    secret.write_text(f"# product: {SECRET}\n", encoding="utf-8")
    code, res, output = _run(req, out)
    results = res["assertion_results"]
    assert len(results) == 1, results
    outcome = results[0]
    assert outcome["outcome"] == "UNRESOLVED", outcome
    assert outcome["reason"].startswith("selector-escapes-subject:"), \
        f"a stable containment reason is required: {outcome}"
    assert "../secret.txt" in outcome["reason"], outcome
    assert res.get("findings") == [], f"no finding may carry outside content: {res.get('findings')}"
    _assert_no_leak(base, output, res, {secret})


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

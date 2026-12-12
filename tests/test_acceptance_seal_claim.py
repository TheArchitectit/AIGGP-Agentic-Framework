"""The acceptance seal's claim (rule-proof-07, 2026-12-12).

`seal-gap-acceptance.py` is run BY the regeneration, so in the common case the
claim is sealed inside the WRITER's own session under the audit label. The
old claim said "the gap manifest's implementation entries are each realized
by their cited artifact" — a behavior word for a binding check — and the role
boundary was only a label. Two honest repairs, both asserted here:

  * the claim's requirement names the BINDINGS the seal actually re-resolved
    (artifact exists, sha256 matches, the artifact names the id, no circular
    citation) — never "realized", never "the proof gate ran green";
  * the claim records its proximate invoker (`sealed_by`) and the scope of its
    independence (`independence_scope: process-label`), and the observation
    says so, so a writer-sealed claim cannot be mistaken for the independent
    audit.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
SEAL = REPO / "scripts" / "seal-gap-acceptance.py"

from hub.coherence import verification  # noqa: E402

# spec: rule-proof-07


def fixture(tmp_path: Path) -> Path:
    doc = tmp_path / "docs" / "proof.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("demo-01: the requirement's evidence record\n", encoding="utf-8")
    sha = hashlib.sha256(doc.read_bytes()).hexdigest()
    (tmp_path / ".guardrails").mkdir()
    (tmp_path / ".guardrails" / "gap-features.json").write_text(json.dumps({
        "note": "control fixture",
        "features": [{"id": "demo-01",
                      "implementation": {"path": "docs/proof.md", "sha256": sha}}],
    }, indent=1), encoding="utf-8")
    return tmp_path


def seal(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SEAL), "--root", str(root), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=str(REPO))


def claim_of(root: Path) -> dict:
    return json.loads((root / ".guardrails" / "gap-acceptance.claim.json")
                      .read_text(encoding="utf-8"))


def test_the_claim_states_the_bindings_not_a_behavior(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    r = seal(root)
    assert r.returncode == 0, r.stdout + r.stderr
    claim = claim_of(root)
    req = claim["requirement"].lower()
    assert "sha256" in req and "names the requirement id" in req, req
    assert "realized" not in req, req
    assert "proof gate" not in req, req


def test_the_claim_records_its_invoker_and_scope(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    r = seal(root, "--invoked-by", "regenerate_openspec.py")
    assert r.returncode == 0, r.stdout + r.stderr
    claim = claim_of(root)
    assert claim["sealed_by"] == "regenerate_openspec.py"
    assert claim["independence_scope"] == "process-label"
    observation = claim["independent_verification"]["observation"]["observation"]
    assert "sealed_by=regenerate_openspec.py" in observation, observation
    assert "bindings only" in observation, observation
    assert "process-enforced" in observation, observation


def test_the_default_invoker_is_the_seal_itself(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    assert seal(root).returncode == 0
    assert claim_of(root)["sealed_by"] == "seal-gap-acceptance.py"


def test_the_sealed_claim_is_accepted_by_the_proof_gate(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    assert seal(root).returncode == 0
    from openspec_proof_gate import check_acceptance  # noqa: E402
    problem, claim = check_acceptance(root, json.loads(
        (root / ".guardrails" / "gap-features.json").read_text(encoding="utf-8")))
    assert problem is None, problem
    assert claim["state"] == verification.VERIFIED


def test_a_writer_verifier_is_refused(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    r = seal(root, "--verifier", "writer-agent")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "REFUSED" in r.stderr + r.stdout
    assert not (root / ".guardrails" / "gap-acceptance.claim.json").exists()

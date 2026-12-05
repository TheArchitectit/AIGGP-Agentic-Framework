# // spec: coh-assert-03
"""Release-claim binding order (coh-assert-03).

The release manifest binds the INNER build-payload digest first — checked
against the payload bytes the subject actually carries — and the outer
subject (which may contain the manifest) is a SEPARATE digest. A manifest
must never claim the digest of a bundle that contains the manifest itself:
the circular claim is invalid input for the assertion and never reads
SATISFIED.

Split out of evaluators.py by the DG02-U-011 row-bound qualification (that
module is held under the 500-line hard limit). The evaluator seam
(assertion, package, subject_root, facts) and the finding shape are
unchanged; the finding constructors are the shared evaluators seam, not a
copy.
"""
from . import canon, evaluators


def release_claim_consistency(assertion: dict, package: dict,
                              subject_root: str, facts: dict = None) -> list:
    findings = []
    manifest = package.get("release_manifest")
    if manifest is None:
        return [evaluators._mk(assertion, "selector-empty",
                               expected="release manifest",
                               observed="none in package")]
    inner = manifest.get("payload_digest")
    outer = manifest.get("subject_digest")
    # One digest cannot be both the inner build payload and the outer subject
    # that carries the manifest — the degenerate circular claim.
    if outer and outer == inner:
        findings.append(evaluators._mk(
            assertion, "self-referential-release",
            expected="inner payload digest distinct from subject",
            observed="manifest claims digest of bundle containing it"))
    # Binding order: the inner binding first, against real payload bytes.
    for sel in assertion.get("subjects", []):
        if not isinstance(sel, dict) or sel.get("kind") != "file":
            continue
        payload = evaluators._read_contained_bytes(subject_root, sel.get("path"))
        observed = canon.digest_bytes("file/v1", payload)
        if inner and observed != inner:
            findings.append(evaluators._mk(
                assertion, "release-payload-mismatch",
                expected=str(inner), observed=observed,
                locations=[evaluators._loc(sel)]))
    return findings

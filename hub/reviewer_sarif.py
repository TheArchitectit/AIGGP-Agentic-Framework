"""hub.reviewer_sarif — the reviewer surfaces (reviewer-surfaces spec).

Review output a human and a CI system can both trust:

- **reviewer-01 (SARIF validity)** — findings emittable as schema-valid
  SARIF 2.1.0 with rule, severity, location, and evidence reference. The
  round-trip: emitted SARIF loads in a standard viewer and every finding
  renders with its location and evidence link.
- **reviewer-02 (local-CI parity)** — pre-commit execution uses the same
  images and scripts as CI and produces identical verdicts for the same
  change. A divergent local verdict is classified as a DEFECT (the parity
  fixture fails until fixed) — never absorbed as "local differences".
- **reviewer-03 (evidence-linked review comments)** — forge review comments
  reference the finding's evidence record; a comment WITHOUT an evidence
  link is not posted.
"""
from __future__ import annotations

from dataclasses import dataclass

# spec: reviewer-01, reviewer-02, reviewer-03

SARIF_VERSION = "2.1.0"
SARIF_SCHEMA = ("https://raw.githubusercontent.com/oasis-tcs/sarif-spec/"
                "main/sarif-2.1/schema/sarif-schema-2.1.0.json")
TOOL_NAME = "devgate-gates"


@dataclass(frozen=True)
class Finding:
    """One gate finding with its evidence record."""
    rule_id: str
    severity: str            # error | warning | note | none
    message: str
    artifact_uri: str
    line: int = 1
    evidence_ref: str = ""   # the evidence record the finding points at


def to_sarif(findings: list[Finding], tool: str = TOOL_NAME) -> dict:
    """Emit the findings as SARIF 2.1.0 (reviewer-01): rule, severity,
    location, and evidence reference per result."""
    rules: dict[str, dict] = {}
    results: list[dict] = []
    for f in findings:
        rules[f.rule_id] = {
            "id": f.rule_id,
            "name": f.rule_id.replace("-", "_"),
            "shortDescription": {"text": f.message},
            "fullDescription": {"text": f.message},
            "defaultConfiguration": {"level": f.severity},
            "properties": {"severity": f.severity},
        }
        result: dict = {
            "ruleId": f.rule_id,
            "level": f.severity,
            "message": {"text": f.message},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.artifact_uri},
                    "region": {"startLine": f.line},
                },
            }],
        }
        if f.evidence_ref:
            result["properties"] = {"evidence_ref": f.evidence_ref}
        results.append(result)
    return {
        "$schema": SARIF_SCHEMA,
        "version": SARIF_VERSION,
        "runs": [{
            "tool": {"driver": {"name": tool, "rules": list(rules.values())}},
            "results": results,
        }],
    }


def sarif_self_check(sarif: dict) -> list[str]:
    """The viewer-shape contract (the round-trip's other half): every
    finding renders with rule, severity, location, and evidence link.
    Returns the list of defects (empty = valid)."""
    problems: list[str] = []
    if sarif.get("version") != SARIF_VERSION:
        problems.append(f"version: {sarif.get('version')!r}, want {SARIF_VERSION}")
    if not sarif.get("$schema"):
        problems.append("missing $schema")
    runs = sarif.get("runs")
    if not isinstance(runs, list) or not runs:
        problems.append("runs: missing or empty")
        return problems
    for run in runs:
        driver = (run.get("tool") or {}).get("driver") or {}
        if not driver.get("name"):
            problems.append("run: tool.driver.name missing")
        rule_ids = {r.get("id") for r in driver.get("rules", [])}
        for i, result in enumerate(run.get("results", [])):
            rid = result.get("ruleId")
            if rid not in rule_ids:
                problems.append(f"result[{i}]: ruleId {rid!r} not in rules")
            if result.get("level") not in ("error", "warning", "note", "none"):
                problems.append(f"result[{i}]: level {result.get('level')!r}")
            locs = result.get("locations") or []
            if not locs:
                problems.append(f"result[{i}]: no location")
            else:
                phys = locs[0].get("physicalLocation") or {}
                if not (phys.get("artifactLocation") or {}).get("uri"):
                    problems.append(f"result[{i}]: no artifact uri")
            props = result.get("properties") or {}
            if not props.get("evidence_ref"):
                problems.append(f"result[{i}]: no evidence_ref")
    return problems


# -- reviewer-02: the local-CI parity contract ---------------------------------

def classify_divergence(local_verdict: str, ci_verdict: str, *,
                        same_images: bool, same_scripts: bool) -> dict:
    """The parity classification (reviewer-02).

    Pre-commit runs the same images and scripts as CI; for the same change
    the verdicts are identical. A divergence is a DEFECT (the parity fixture
    fails until fixed) — the classification names the cause shape:
    image drift, script drift, or a verdict defect.
    """
    if not same_images or not same_scripts:
        cause = "image-drift" if not same_images else "script-drift"
        return {"parity": False, "classification": "defect", "cause": cause,
                "local": local_verdict, "ci": ci_verdict}
    if local_verdict == ci_verdict:
        return {"parity": True, "classification": "parity",
                "cause": None, "local": local_verdict, "ci": ci_verdict}
    return {"parity": False, "classification": "defect",
            "cause": "verdict-defect", "local": local_verdict, "ci": ci_verdict}


# -- reviewer-03: evidence-linked review comments -------------------------------

class MissingEvidenceLink(Exception):
    """A forge comment without an evidence link is not posted."""


def forge_comment(finding: Finding, evidence_link: str) -> dict:
    """The forge review comment (reviewer-03): rule, severity, and the link
    to the finding's evidence record. No evidence link — not posted."""
    if not evidence_link or not evidence_link.strip():
        raise MissingEvidenceLink(
            f"finding {finding.rule_id!r}: a comment without an evidence "
            f"link SHALL NOT be posted")
    return {
        "rule": finding.rule_id,
        "severity": finding.severity,
        "message": finding.message,
        "artifact_uri": finding.artifact_uri,
        "line": finding.line,
        "evidence_link": evidence_link.strip(),
    }

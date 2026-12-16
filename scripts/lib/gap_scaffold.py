"""gap_scaffold.py — the gap scanner's evidence-stub and report writers.

Extracted from `scripts/spec_gap_scan.py` (2026-12-16) so the scanner stays
under the 500-line hard limit. The bodies moved, not changed: the scanner
imports these names back, so `spec_gap_scan.scaffold_stub`,
`spec_gap_scan.write_report` and `spec_gap_scan.DEFAULT_REPORT_REL` keep their
names for callers and tests.

The SGA rails the stub honours (evidence anchors only, no authored prose, an
unreviewed draft marker) are documented at their enforcement points below and
in the scanner module docstring.
"""
from __future__ import annotations

import json
from pathlib import Path


def scaffold_stub(cap: dict, root: Path, draft: bool) -> Path:
    """Evidence stub at openspec/specs/<capability>/spec.md — never prose.

    --scaffold alone leaves the requirement slot EMPTY: no `<!-- id: -->`
    marker, because a generated stub cannot claim coverage it has not
    earned (SGA-01: the scanner does not author requirement prose).
    --draft additionally fills one slot with a generated ID born
    `<!-- draft: unreviewed -->` — spec_discovery excludes those from
    every coverage count until a human deletes the marker (SGA-02).
    Either way the stub keeps evidence anchors, and scaffold output can
    never include CLAIMED-BUT-ABSENT rows (rail 3).

    The placeholder guidance says "(unreviewed) write ..." rather than
    opening with marker vocabulary: the evidence-claim gate (evc-04) reads
    this module line by line, so a bare runtime marker in the emitted
    template is an unevidenced marker at the source position (2026-12-16,
    found on the split that moved these bodies here). The draft marker is
    the stub's own classification; the guidance does not need a second one.
    """
    path = root / "openspec" / "specs" / cap["capability"] / "spec.md"
    if path.exists():
        return path  # idempotent: re-running proposes nothing over existing specs
    evidence = "\n".join(f"- `{a['path']}:{a['line']}-{a['end_line']}` "
                         f"({a['lines']} lines)" for a in cap["anchors"])
    body = [f"# {cap['capability']}",
            "",
            "<!-- scaffolded by spec_gap_scan.py — evidence pointers only. -->",
            "",
            "## Purpose",
            "",
            "Capability anchors observed in source; this stub records where,",
            "not what. Fill the requirement slot(s) after reading the code.",
            "",
            "## Requirements",
            ""]
    if draft:
        rid = f"{cap['capability']}-gap-01"
        body += [f"### Requirement: {cap['capability']} SHALL implement "
                 "its evidenced behavior",
                 f"<!-- id: {rid} -->",
                 "<!-- draft: unreviewed -->",
                 "",
                 "(unreviewed) write the requirement prose here; it counts "
                 "only after the draft marker above is deleted.",
                 "",
                 "#### Scenario: evidence",
                 "(unreviewed) write the scenario.",
                 ""]
    else:
        body += ["### Requirement: TODO — unreviewed scaffold, no ID issued",
                 "(no requirement is claimed until a human authors it and "
                 "adds an id marker; the text of this stub must never contain "
                 "one, even as an example — discovery would parse it)",
                 ""]
    body += ["", "## Evidence", "", evidence, ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(body), encoding="utf-8")
    return path


DEFAULT_REPORT_REL = Path(".guardrails") / "spec-gap-report.json"


def write_report(report: dict, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    tmp.replace(dest)
    return dest
